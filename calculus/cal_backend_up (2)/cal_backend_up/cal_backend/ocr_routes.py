from flask import Blueprint, request, jsonify
from pix2tex.cli import LatexOCR
from PIL import Image, ImageFile
import io
from calculus_solver import solve_from_ocr
from calculus_solver.parser.problem_parser import CalculusProblem, ProblemType
from calculus_solver.solver.integrals import solve_integral
from calculus_solver.solver.derivatives import solve_derivative
from calculus_solver.solver.limits import solve_limit
from calculus_solver.cleaner.clean_equation import clean_equation, normalize_equation
from calculus_solver.utils.latex_to_readable import latex_to_readable
import traceback
import re
import jwt
import config

ocr_bp = Blueprint("ocr", __name__)

# Allow loading truncated images
ImageFile.LOAD_TRUNCATED_IMAGES = True

# Initialize model globally to avoid reloading on every request
# The weights are already downloaded, so this should be fast now.
try:
    model = LatexOCR()
    print("OCR Model loaded successfully.")
except Exception as e:
    print(f"Error initializing LatexOCR: {e}")
    model = None

@ocr_bp.route("/predict", methods=["POST"])
def predict():
    if not model:
        return jsonify({
            "latex": None,
            "cleaned_question": None,
            "question_readable": None,
            "question_type": None,
            "solution": None,
            "steps": "",
            "steps_list": [],
            "pipeline": [{"stage": "model_not_initialized", "value": "LatexOCR() failed to load"}],
            "error": "OCR model not initialized properly"
        }), 503

    if 'image' not in request.files:
        return jsonify({"message": "No image file provided"}), 400
    
    file = request.files['image']
    
    if file.filename == '':
        return jsonify({"message": "No selected file"}), 400

    try:
        debug = request.args.get("debug", "false").lower() == "true"

        # Read image using PIL
        try:
            # Reset stream and open image robustly
            try:
                file.stream.seek(0)
            except Exception:
                pass
            image = Image.open(file.stream).convert("RGB")
        except Exception as e:
            print("[OCR] open_image error:", e)
            traceback.print_exc()
            return jsonify({
                "latex": None,
                "cleaned_question": None,
                "question_readable": None,
                "question_type": None,
                "solution": None,
                "steps": "",
                "steps_list": [],
                "pipeline": [{"stage": "open_image_failed", "value": str(e)}],
                "error": f"Failed to read image: {str(e)}",
                "where": "open_image"
            })
        
        # Predict (OCR -> LaTeX)
        try:
            latex_raw = model(image)
            latex = str(latex_raw) if latex_raw is not None else ""
        except Exception as e:
            print("[OCR] ocr_predict error:", e)
            traceback.print_exc()
            return jsonify({
                "latex": None,
                "cleaned_question": None,
                "question_readable": None,
                "question_type": None,
                "solution": None,
                "steps": "",
                "steps_list": [],
                "pipeline": [{"stage": "ocr_failed", "value": str(e)}],
                "error": f"Failed during OCR: {str(e)}",
                "where": "ocr_predict"
            })

        if not latex:
            return jsonify({
                "latex": "",
                "cleaned_question": "",
                "question_readable": "",
                "question_type": None,
                "solution": None,
                "steps": "",
                "steps_list": [],
                "pipeline": [{"stage": "ocr_empty", "value": ""}],
                "note": "OCR produced empty text",
                "where": "ocr_predict"
            })

        # Clean and normalize before solving
        try:
            cleaned = clean_equation(latex)
            normalized = normalize_equation(cleaned)
        except Exception as e:
            print("[OCR] clean_normalize error (graceful):", e)
            traceback.print_exc()
            # Soft-fallback: use raw latex as normalized
            cleaned = latex
            normalized = latex

        # Map common OCR misreads of integral to \int and standardize differentials
        mapped = normalized
        integral_variants = [r"\\intop", r"\\bigint", r"\\Bigint", r"\\biggint", r"\\Biggint", r"\\bigcap"]
        for pat in integral_variants:
            mapped = re.sub(pat, r"\\int", mapped)
        # Standardize differentials: \mathrm{d}x, dx -> d x
        mapped = re.sub(r"\\mathrm\s*\{\s*d\s*\}", "d", mapped, flags=re.IGNORECASE)
        mapped = re.sub(r"(?i)(?<![a-zA-Z])d\s*([a-zA-Z])", r"d \1", mapped)

        # Strip noisy wrappers and wide spacing
        mapped = re.sub(r"\\mathbf\s*\{([^}]*)\}", r"\1", mapped)
        mapped = re.sub(r"\\mathit\s*\{([^}]*)\}", r"\1", mapped)
        mapped = re.sub(r"\\quad|\\qquad", " ", mapped)

        # Remove common leading bullet/label like "a) ", "(b) "
        mapped = re.sub(r"^\s*\(?[a-zA-Z]\)\s*", "", mapped)
        # Drop simple LHS labels like y= or f(x)= while preserving RHS
        mapped = re.sub(r"^\s*y\s*=\s*", "", mapped, flags=re.IGNORECASE)
        mapped = re.sub(r"^\s*[a-zA-Z]\s*\(\s*[a-zA-Z]\s*\)\s*=\s*", "", mapped)

        # Heuristically detect problem type early (by tokens)
        detected_type = None
        expr_low = mapped.lower() if isinstance(mapped, str) else ""
        # Check both normalized and original LaTeX for tokens
        latex_low = latex.lower() if isinstance(latex, str) else ""
        if ('\\int' in mapped) or ('∫' in mapped) or ('\\int' in latex) or ('∫' in latex) or ('\\bigcap' in latex_low):
            detected_type = 'integral'
        elif ('\\lim' in mapped) or ('lim' in expr_low) or ('\\lim' in latex) or ('lim' in latex_low) or \
             re.search(r'l\s+i\s+m', mapped, re.IGNORECASE) or re.search(r'l\s+i\s+m', latex, re.IGNORECASE):
            detected_type = 'limit'
        elif ('d/d' in expr_low) or ("'" in mapped) or ('∂' in mapped) or ('\\frac{d' in mapped) \
             or ('d/d' in latex_low) or ("'" in latex) or ('∂' in latex) or ('\\frac{d' in latex):
            detected_type = 'derivative'

        # Optionally allow client to opt-out of solving via query param
        solve = request.args.get("solve", "true").lower() != "false"

        if not solve:
            return jsonify({
                "latex": latex,
                "cleaned_question": mapped,
                "question_readable": latex_to_readable(mapped) if mapped else None,
                "pipeline": [
                    {"stage": "ocr_extracted", "value": latex},
                    {"stage": "cleaned_normalized", "value": normalized}
                ]
            })

        # Solve the extracted expression (use normalized text)
        solver = None
        solver_error = None
        try:
            variable = request.args.get("variable", "x")
            solver = solve_from_ocr(expression=mapped, variable=variable)
        except Exception as e:
            # Do not fail the whole request; return OCR with a note so frontend can still display text
            solver_error = str(e)
            print("[OCR] solve error (graceful return):", e)
            traceback.print_exc()

        # Allow client to force problem type via op=derivative|integral|limit
        forced_op = request.args.get("op")
        if forced_op in ("derivative", "integral", "limit"):
            detected_type = forced_op
        else:
            detected_type = None

        # Prepare Flutter-expected flat fields
        question_type = None
        steps_list = []
        solution_text = None
        
        if solver:
            # Extract problem type
            question_type = solver.get("problem_type") or detected_type
            
            # Extract steps - check multiple possible locations
            if isinstance(solver.get("steps"), list) and solver["steps"]:
                steps_list = solver["steps"]
            elif isinstance(solver.get("result"), dict):
                result = solver["result"]
                # Check if result has steps directly
                if isinstance(result.get("steps"), list) and result["steps"]:
                    steps_list = result["steps"]
                # Check if result has problem with steps
                elif isinstance(result.get("problem"), dict):
                    prob = result["problem"]
                    if isinstance(prob.get("steps"), list) and prob["steps"]:
                        steps_list = prob["steps"]
                # Check if result itself is a problem dict
                if isinstance(result.get("steps"), list) and result["steps"]:
                    steps_list = result["steps"]
            
            # Extract solution from steps or result
            if steps_list:
                # Get the last step as solution
                last_step = steps_list[-1]
                if isinstance(last_step, dict):
                    solution_text = last_step.get('step', '')
                    # Clean LaTeX formatting
                    if solution_text:
                        solution_text = solution_text.replace('$', '').replace('\\boxed{', '').replace('}', '').strip()
                        if solution_text.startswith('Final Answer:'):
                            solution_text = solution_text.replace('Final Answer:', '').strip()
                        elif solution_text.startswith('Final answer:'):
                            solution_text = solution_text.replace('Final answer:', '').strip()
                else:
                    solution_text = str(last_step).replace('$', '').replace('\\boxed{', '').replace('}', '').strip()
            elif isinstance(solver.get("result"), dict):
                result = solver["result"]
                solution_text = result.get("final") or result.get("answer") or result.get("solution")
                # Clean LaTeX formatting
                if solution_text:
                    solution_text = str(solution_text).replace('$', '').replace('\\boxed{', '').replace('}', '').strip()
                
            # If solver had an error but still returned data, include it
            if not solver.get("success", True) and solver.get("error"):
                solver_error = solver.get("error")
        
        # Use detected_type if question_type is still None
        if not question_type:
            question_type = detected_type

        # Build a readable steps string
        steps_text = ""
        if steps_list:
            try:
                formatted_steps = []
                for i, s in enumerate(steps_list):
                    if isinstance(s, dict):
                        step_text = s.get('step', s.get('explanation', ''))
                        explanation = s.get('explanation', '')
                        
                        # Remove LaTeX delimiters and convert to readable format if needed
                        step_text = step_text.replace('$', '').replace('\\boxed{', '').replace('}', '')
                        
                        # Format the step with explanation if available
                        if step_text:
                            if explanation and explanation != step_text:
                                formatted_steps.append(f"Step {i+1}: {step_text}\n   {explanation}")
                            else:
                                formatted_steps.append(f"Step {i+1}: {step_text}")
                    elif isinstance(s, str):
                        # Clean LaTeX from string steps
                        clean_step = s.replace('$', '').replace('\\boxed{', '').replace('}', '')
                        formatted_steps.append(f"Step {i+1}: {clean_step}")
                steps_text = "\n\n".join(formatted_steps)
            except Exception as e:
                print(f"[OCR] Error formatting steps: {e}")
                steps_text = str(steps_list)
        
        # Extract solution if not already extracted
        if not solution_text and steps_list:
            # Pick last step's 'step' text
            last_step = steps_list[-1]
            if isinstance(last_step, dict):
                solution_text = last_step.get('step', '')
                # Clean LaTeX formatting from solution
                if solution_text:
                    solution_text = solution_text.replace('$', '').replace('\\boxed{', '').replace('}', '').strip()
                    # Remove "Final Answer:" prefix if present
                    if solution_text.startswith('Final Answer:'):
                        solution_text = solution_text.replace('Final Answer:', '').strip()
                    elif solution_text.startswith('Final answer:'):
                        solution_text = solution_text.replace('Final answer:', '').strip()
            else:
                solution_text = str(last_step).replace('$', '').replace('\\boxed{', '').replace('}', '').strip()
        
        if not solution_text and solver and isinstance(solver.get("result"), dict):
            # Fallback: latex of result if present
            result = solver["result"]
            solution_text = result.get("final") or result.get("answer") or result.get("solution")
            # Clean LaTeX formatting
            if solution_text:
                solution_text = str(solution_text).replace('$', '').replace('\\boxed{', '').replace('}', '').strip()
            # Or try last step inside nested problem
            if not solution_text and isinstance(result.get("problem"), dict):
                prob = result.get("problem")
                if isinstance(prob.get("steps"), list) and prob["steps"]:
                    last_prob_step = prob["steps"][-1]
                    if isinstance(last_prob_step, dict):
                        solution_text = last_prob_step.get('step', '')
                        if solution_text:
                            solution_text = str(solution_text).replace('$', '').replace('\\boxed{', '').replace('}', '').strip()
                    else:
                        solution_text = str(last_prob_step).replace('$', '').replace('\\boxed{', '').replace('}', '').strip()

        # Final backend-side fallback: if question_type is still missing, route by tokens and solve directly
        if not question_type and not steps_list:
            expr_low = mapped.lower()
            try:
                if ('\\int' in mapped) or ('∫' in mapped):
                    qp = CalculusProblem(ProblemType.INTEGRAL, mapped, variable=request.args.get("variable", "x"))
                    direct = solve_integral(qp)
                    question_type = 'integral'
                    # Harvest steps - check for errors first
                    if isinstance(direct, dict):
                        if not direct.get('error') and isinstance(direct.get('steps'), list):
                            steps_list = direct['steps']
                            formatted_steps = []
                            for i, s in enumerate(steps_list):
                                if isinstance(s, dict):
                                    step_text = s.get('step', s.get('explanation', ''))
                                    if step_text:
                                        formatted_steps.append(f"{i+1}. {step_text}")
                                elif isinstance(s, str):
                                    formatted_steps.append(f"{i+1}. {s}")
                            steps_text = "\n".join(formatted_steps)
                            if steps_list:
                                last_step = steps_list[-1]
                                solution_text = last_step.get('step', '') if isinstance(last_step, dict) else str(last_step)
                elif ('\\lim' in mapped) or ('lim' in expr_low):
                    qp = CalculusProblem(ProblemType.LIMIT, mapped, variable=request.args.get("variable", "x"))
                    direct = solve_limit(qp)
                    question_type = 'limit'
                    if isinstance(direct, dict) and not direct.get('error') and isinstance(direct.get('steps'), list):
                        steps_list = direct['steps']
                        formatted_steps = []
                        for i, s in enumerate(steps_list):
                            if isinstance(s, dict):
                                step_text = s.get('step', s.get('explanation', ''))
                                if step_text:
                                    formatted_steps.append(f"{i+1}. {step_text}")
                            elif isinstance(s, str):
                                formatted_steps.append(f"{i+1}. {s}")
                        steps_text = "\n".join(formatted_steps)
                        if steps_list:
                            last_step = steps_list[-1]
                            solution_text = last_step.get('step', '') if isinstance(last_step, dict) else str(last_step)
                elif ('d/d' in expr_low) or ("'" in mapped) or ('∂' in mapped) or ('\\frac{d' in mapped):
                    qp = CalculusProblem(ProblemType.DERIVATIVE, mapped, variable=request.args.get("variable", "x"))
                    direct = solve_derivative(qp)
                    question_type = 'derivative'
                    if isinstance(direct, dict) and not direct.get('error') and isinstance(direct.get('steps'), list):
                        steps_list = direct['steps']
                        formatted_steps = []
                        for i, s in enumerate(steps_list):
                            if isinstance(s, dict):
                                step_text = s.get('step', s.get('explanation', ''))
                                if step_text:
                                    formatted_steps.append(f"{i+1}. {step_text}")
                            elif isinstance(s, str):
                                formatted_steps.append(f"{i+1}. {s}")
                        steps_text = "\n".join(formatted_steps)
                        if steps_list:
                            last_step = steps_list[-1]
                            solution_text = last_step.get('step', '') if isinstance(last_step, dict) else str(last_step)
            except Exception as fallback_error:
                print(f"[OCR] Fallback solve error: {fallback_error}")
                traceback.print_exc()

        # If we have a type (possibly forced) but no steps yet, attempt a direct solve based on the detected type
        if (question_type or forced_op) and not steps_list:
            try:
                var = request.args.get("variable", "x")
                target_type = question_type or forced_op
                if target_type == 'integral':
                    qp = CalculusProblem(ProblemType.INTEGRAL, mapped, variable=var)
                    direct = solve_integral(qp)
                    if isinstance(direct, dict) and not direct.get('error') and isinstance(direct.get('steps'), list):
                        steps_list = direct['steps']
                elif target_type == 'derivative':
                    qp = CalculusProblem(ProblemType.DERIVATIVE, mapped, variable=var)
                    direct = solve_derivative(qp)
                    if isinstance(direct, dict) and not direct.get('error') and isinstance(direct.get('steps'), list):
                        steps_list = direct['steps']
                elif target_type == 'limit':
                    qp = CalculusProblem(ProblemType.LIMIT, mapped, variable=var)
                    direct = solve_limit(qp)
                    if isinstance(direct, dict) and not direct.get('error') and isinstance(direct.get('steps'), list):
                        steps_list = direct['steps']
                
                # Format steps if we got them
                if steps_list:
                    formatted_steps = []
                    for i, s in enumerate(steps_list):
                        if isinstance(s, dict):
                            step_text = s.get('step', s.get('explanation', ''))
                            if step_text:
                                formatted_steps.append(f"{i+1}. {step_text}")
                        elif isinstance(s, str):
                            formatted_steps.append(f"{i+1}. {s}")
                    steps_text = "\n".join(formatted_steps)
                    if steps_list:
                        last_step = steps_list[-1]
                        solution_text = last_step.get('step', '') if isinstance(last_step, dict) else str(last_step)
            except Exception as retry_error:
                print(f"[OCR] Retry solve error: {retry_error}")
                traceback.print_exc()

        # Build pipeline info
        pipeline = [
            {"stage": "ocr_extracted", "value": latex},
            {"stage": "cleaned_normalized", "value": normalized}
        ]
        
        if question_type:
            pipeline.append({"stage": "parsed_problem_type", "value": question_type})
        
        if solution_text:
            pipeline.append({"stage": "solved", "value": solution_text})
        elif solver_error:
            pipeline.append({"stage": "solve_failed", "value": solver_error})
        elif solver and not solver.get("success", True):
            pipeline.append({"stage": "solve_failed", "value": solver.get("error", "Unknown error")})
        
        # Convert cleaned question to human-readable format
        question_readable = None
        if normalized:
            try:
                question_readable = latex_to_readable(normalized)
            except Exception as e:
                print(f"[OCR] Error converting to readable format: {e}")
                question_readable = normalized  # Fallback to cleaned LaTeX if conversion fails
        
        payload = {
            "latex": latex,
            "cleaned_question": normalized,
            "question_readable": question_readable,
            "question_type": question_type,
            "solution": solution_text,
            "steps": steps_text,
            "steps_list": steps_list,
            "pipeline": pipeline
        }
        
        # Include error if there was one, but still return available data
        if solver_error:
            payload["error"] = solver_error
            payload["note"] = "Solver encountered an error, but OCR extraction succeeded"
        elif solver and not solver.get("success", True):
            payload["error"] = solver.get("error", "Unknown solver error")
            payload["note"] = "Solver returned error, but partial results may be available"
        
        # Save to history if user is authenticated and solution was successful
        try:
            # Check for authentication token
            token = None
            if 'Authorization' in request.headers:
                auth_header = request.headers['Authorization']
                try:
                    token = auth_header.split(' ')[1] if ' ' in auth_header else auth_header
                    print(f"[OCR] Token found: {token[:20]}..." if token and len(token) > 20 else f"[OCR] Token found: {token}")
                except Exception as e:
                    print(f"[OCR] Error extracting token: {e}")
                    pass
            else:
                print("[OCR] No Authorization header found")
            
            # Debug: Check conditions
            print(f"[OCR] History save conditions - token: {bool(token)}, solution_text: {bool(solution_text)}, question_type: {bool(question_type)}, normalized: {bool(normalized)}")
            
            # If token exists, save to history (even if solution is partial)
            # Save if we have at least the question extracted or a solution
            if token and (solution_text or question_type or normalized):
                try:
                    # Verify token and get user_id
                    data = jwt.decode(token, config.SECRET_KEY, algorithms=["HS256"])
                    user_id = data['user_id']
                    print(f"[OCR] Token verified, user_id: {user_id}")
                    
                    # Save to history (internal call to avoid circular imports)
                    from database import SessionLocal
                    from models import History
                    import json
                    
                    db = SessionLocal()
                    history_entry = History(
                        user_id=user_id,
                        latex=latex,
                        cleaned_question=normalized,
                        question_type=question_type,
                        solution=solution_text,
                        steps=steps_text,
                        steps_list=json.dumps(steps_list) if steps_list else None
                    )
                    db.add(history_entry)
                    db.commit()
                    db.refresh(history_entry)
                    print(f"[OCR] History saved successfully with id: {history_entry.id}")
                    db.close()
                except (jwt.ExpiredSignatureError, jwt.InvalidTokenError) as jwt_err:
                    # Token invalid or expired - silently skip history save
                    print(f"[OCR] JWT error (skipping history save): {jwt_err}")
                    pass
                except Exception as e:
                    # Error saving history - log but don't fail the request
                    import traceback
                    print(f"[OCR] Error saving history: {e}")
                    traceback.print_exc()
                    pass
            else:
                print(f"[OCR] History not saved - missing conditions: token={bool(token)}, solution={bool(solution_text)}, type={bool(question_type)}, normalized={bool(normalized)}")
                if not token:
                    print("[OCR] No token provided - make sure to include 'Authorization: Bearer <token>' header")
                elif not solution_text and not question_type and not normalized:
                    print("[OCR] No data to save - all fields are empty")
        except Exception as e:
            # Any error in history saving should not affect the main response
            import traceback
            print(f"[OCR] Unexpected error in history save block: {e}")
            traceback.print_exc()
            pass
        
        return jsonify(payload)
    except Exception as e:
        print("[OCR] unexpected error:", e)
        traceback.print_exc()
        return jsonify({
            "message": f"Unexpected error: {str(e)}",
            "where": "unexpected"
        }), 500

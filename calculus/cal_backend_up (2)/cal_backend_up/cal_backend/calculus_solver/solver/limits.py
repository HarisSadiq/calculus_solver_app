import sympy as sp
import re
from typing import Dict, Tuple, Optional, Union
from ..parser.problem_parser import CalculusProblem, ProblemType
from ..utils.latex_to_readable import (
    sympy_to_readable,
    create_readable_limit_step,
    format_step_with_readable
)

def solve_limit(problem: CalculusProblem) -> Dict:
    """
    Solve a limit problem.
    
    Args:
        problem: The limit problem to solve
        
    Returns:
        Dict: The solution with steps
    """
    if problem.problem_type != ProblemType.LIMIT:
        raise ValueError("Not a limit problem")
    
    x = sp.Symbol(problem.variable)
    
    try:
        from ..utils.math_normalizer import MathNormalizer
        
        # Parse the limit expression to extract function and point
        limit_expr = problem.expression
        
        # Try to extract the point from the limit expression
        point = problem.bounds[0] if problem.bounds and problem.bounds[0] is not None else None
        
        # Extract point from LaTeX limit notation: \lim_{x \to a} or \lim_{x\to a}
        if point is None:
            limit_pattern = r'\\lim\s*_\s*\{\s*([a-zA-Z])\s*\\?to\s*([^}]+)\s*\}'
            match = re.search(limit_pattern, limit_expr, re.IGNORECASE)
            if match:
                var_name = match.group(1)
                point_str = match.group(2).strip()
                # Update variable if found
                if var_name != problem.variable:
                    problem.variable = var_name
                    x = sp.Symbol(var_name)
                point = point_str
        
        # Parse the point
        if point is None:
            point = '0'  # Default to 0 if not specified
        
        if isinstance(point, str):
            point_str = point.strip().lower()
            if point_str in ['oo', 'inf', 'infty', '+oo', '+inf', '+infty']:
                point = sp.oo
            elif point_str in ['-oo', '-inf', '-infty']:
                point = -sp.oo
            else:
                try:
                    point = sp.sympify(point_str)
                except:
                    point = sp.sympify(point)
        else:
            point = sp.sympify(point)
        
        # Extract the function from the limit expression
        func = None
        
        # Method 1: Try SymPy's parse_latex
        try:
            from sympy.parsing.latex import parse_latex
            if '\\lim' in limit_expr:
                parsed = parse_latex(limit_expr)
                if hasattr(parsed, 'args') and len(parsed.args) > 0:
                    func = parsed.args[0]  # First argument is usually the function
        except (ImportError, Exception):
            pass
        
        # Method 2: Extract function after \to in LaTeX notation
        if func is None:
            # Pattern: \lim_{x \to a} f(x) or similar
            match = re.search(r'\\to\s*[^}]+\}\s*(.+?)(?:\s|$)', limit_expr)
            if match:
                func_str = match.group(1).strip()
                try:
                    func = MathNormalizer.latex_to_sympy(func_str, problem.variable)
                except Exception:
                    pass
        
        # Method 3: Remove limit notation and parse remaining
        if func is None:
            # Remove \lim_{x \to a} and extract what's left
            cleaned = re.sub(r'\\lim\s*_\s*\{[^}]+\}\s*', '', limit_expr)
            cleaned = re.sub(r'lim\s*_\s*\{[^}]+\}\s*', '', cleaned, flags=re.IGNORECASE)
            cleaned = cleaned.strip()
            
            if cleaned:
                try:
                    func = MathNormalizer.latex_to_sympy(cleaned, problem.variable)
                except Exception:
                    try:
                        func = MathNormalizer.to_sympy(cleaned)
                    except Exception:
                        func = sp.sympify(cleaned, evaluate=False)
        
        # Method 4: Last resort - try direct parsing
        if func is None:
            # Extract content after last }
            parts = limit_expr.split('}')
            if len(parts) > 1:
                func_str = '}'.join(parts[1:]).strip()
                try:
                    func = MathNormalizer.to_sympy(func_str)
                except Exception:
                    func = sp.sympify(func_str, evaluate=False)
            else:
                func = sp.sympify(limit_expr, evaluate=False)
        
        if func is None:
            return {
                'error': f"Could not parse the limit expression: {problem.expression}",
                'problem': problem.to_dict()
            }
        
        # Add original limit in readable format
        func_readable = sympy_to_readable(func)
        if point == sp.oo:
            point_disp = '∞'
        elif point == -sp.oo:
            point_disp = '-∞'
        else:
            point_disp = sympy_to_readable(point)
        
        problem.add_step(
            step=f"Original limit: lim({problem.variable} → {point_disp}) ({func_readable})",
            explanation="We start with the given limit expression that needs to be evaluated."
        )
        
        # Try direct substitution first
        step_num = 1
        try:
            direct_sub = func.subs(x, point)
            direct_sub_readable = sympy_to_readable(direct_sub)
            
            # Check if we get an indeterminate form
            if direct_sub == sp.nan or direct_sub == sp.zoo or (direct_sub.is_infinite and direct_sub != sp.oo and direct_sub != -sp.oo):
                # Indeterminate form, skip direct substitution
                raise ValueError("Indeterminate form")
            
            problem.add_step(
                step=f"Step {step_num}: Try direct substitution\nSubstitute {problem.variable} = {point_disp} into the function:\n({func_readable}) evaluated at {problem.variable} = {point_disp}",
                explanation="We first try direct substitution, which works when the function is continuous at the limit point."
            )
            step_num += 1
            
            problem.add_step(
                step=f"Step {step_num}: Evaluate\n= {direct_sub_readable}",
                explanation="The function is continuous at this point, so direct substitution gives us the limit value."
            )
            step_num += 1
            
            # If direct substitution works, we're done
            problem.add_step(
                step=f"Final Answer: {direct_sub_readable}",
                explanation="The limit exists and equals this value."
            )
            
            return problem.to_dict()
            
        except (TypeError, ValueError):
            # Direct substitution failed, try other methods
            pass
        
        # Try to simplify the expression
        simplified = sp.simplify(func)
        if simplified != func:
            simplified_readable = sympy_to_readable(simplified)
            problem.add_step(
                step=f"Step {step_num}: Simplify the expression\n{func_readable} = {simplified_readable}",
                explanation="We simplify the expression algebraically to make it easier to evaluate the limit."
            )
            func = simplified
            func_readable = simplified_readable
            step_num += 1
            
            # Try direct substitution again after simplification
            try:
                direct_sub = func.subs(x, point)
                direct_sub_readable = sympy_to_readable(direct_sub)
                
                if direct_sub == sp.nan or direct_sub == sp.zoo:
                    raise ValueError("Still indeterminate")
                
                problem.add_step(
                    step=f"Step {step_num}: Try direct substitution again\nSubstitute {problem.variable} = {point_disp}:\n({func_readable}) evaluated at {problem.variable} = {point_disp} = {direct_sub_readable}",
                    explanation="After simplification, we try direct substitution again."
                )
                step_num += 1
                
                problem.add_step(
                    step=f"Final Answer: {direct_sub_readable}",
                    explanation="The limit exists and can be found by direct substitution after simplification."
                )
                
                return problem.to_dict()
                
            except (TypeError, ValueError):
                # Direct substitution still fails, try other methods
                pass
        
        # Try L'Hôpital's Rule if we have an indeterminate form (0/0 or ∞/∞)
        try:
            # Check if we have a fraction
            if func.is_rational_function(x):
                num, denom = func.as_numer_denom()
                num_readable = sympy_to_readable(num)
                denom_readable = sympy_to_readable(denom)
                
                # Check for 0/0 or ∞/∞
                num_at_point = num.subs(x, point)
                denom_at_point = denom.subs(x, point)
                
                if (num_at_point == 0 and denom_at_point == 0) or \
                   (abs(num_at_point) == sp.oo and abs(denom_at_point) == sp.oo):
                    
                    indeterminate_type = '0/0' if num_at_point == 0 else '∞/∞'
                    problem.add_step(
                        step=f"Step {step_num}: Identify indeterminate form\nWhen we substitute {problem.variable} = {point_disp}, we get:\n({num_readable}) / ({denom_readable}) = {indeterminate_type}",
                        explanation="Direct substitution gives us an indeterminate form, so we need to use L'Hôpital's Rule."
                    )
                    step_num += 1
                    
                    # Apply L'Hôpital's Rule
                    num_deriv = sp.diff(num, x)
                    denom_deriv = sp.diff(denom, x)
                    num_deriv_readable = sympy_to_readable(num_deriv)
                    denom_deriv_readable = sympy_to_readable(denom_deriv)
                    
                    problem.add_step(
                        step=f"Step {step_num}: Apply L'Hôpital's Rule\nDifferentiate numerator: d/d{problem.variable} ({num_readable}) = {num_deriv_readable}\nDifferentiate denominator: d/d{problem.variable} ({denom_readable}) = {denom_deriv_readable}",
                        explanation="L'Hôpital's Rule states that if we have 0/0 or ∞/∞, the limit equals the limit of the ratio of derivatives."
                    )
                    step_num += 1
                    
                    new_limit = num_deriv / denom_deriv
                    new_limit_readable = sympy_to_readable(new_limit)
                    
                    problem.add_step(
                        step=f"Step {step_num}: Write the new limit\nlim({problem.variable} → {point_disp}) ({new_limit_readable})",
                        explanation="We now evaluate this new limit instead of the original one."
                    )
                    step_num += 1
                    
                    # Try direct substitution on the new limit
                    try:
                        result = new_limit.subs(x, point)
                        result_readable = sympy_to_readable(result)
                        
                        if result == sp.nan or result == sp.zoo:
                            raise ValueError("Still indeterminate")
                        
                        problem.add_step(
                            step=f"Step {step_num}: Evaluate the new limit\nSubstitute {problem.variable} = {point_disp}:\n= {result_readable}",
                            explanation="We can now evaluate this limit by direct substitution."
                        )
                        step_num += 1
                        
                        problem.add_step(
                            step=f"Final Answer: {result_readable}",
                            explanation="The limit exists and was found using L'Hôpital's Rule."
                        )
                        
                        return problem.to_dict()
                        
                    except (TypeError, ValueError):
                        # Direct substitution still fails, try more advanced methods
                        pass
        except Exception as e:
            # If L'Hôpital's Rule fails, try other methods
            pass
        
        # Try to compute the limit using SymPy's limit function
        try:
            result = sp.limit(func, x, point)
            
            problem.add_step(
                step=f"Using SymPy's limit function: $\\lim_{{{problem.variable} \\to {point_disp}}} {sp.latex(func)} = {sp.latex(result)}$",
                explanation="Use SymPy's built-in limit function to evaluate the limit."
            )
            
            problem.add_step(
                step=f"Final answer: $\\boxed{{{sp.latex(result)}}}$",
                explanation="The limit was successfully evaluated."
            )
            
            return problem.to_dict()
            
        except (TypeError, ValueError, NotImplementedError) as e:
            # If SymPy's limit function fails, try numerical approximation
            try:
                if point in (sp.oo, -sp.oo):
                    # For infinite limits, try a large number with the same sign
                    large_num = 1e100 if point == sp.oo else -1e100
                    result = func.subs(x, large_num).evalf()
                    
                    problem.add_step(
                        step=f"Numerical approximation: ${sp.latex(func)}$ evaluated at ${problem.variable} = {point_disp} \\approx {sp.latex(result)}$",
                        explanation="Since exact evaluation is not possible, we use a numerical approximation."
                    )
                    
                    problem.add_step(
                        step=f"Final answer (approximate): $\\boxed{{{sp.latex(result)}}}$",
                        explanation="This is an approximate value of the limit."
                    )
                    
                    return problem.to_dict()
                else:
                    # For finite limits, try approaching from both sides
                    h = 1e-10
                    left_limit = func.subs(x, point - h).evalf()
                    right_limit = func.subs(x, point + h).evalf()
                    
                    if abs(left_limit - right_limit) < 1e-10:  # If left and right limits are approximately equal
                        result = (left_limit + right_limit) / 2
                        
                        problem.add_step(
                            step=f"Numerical approximation from both sides: \\lim_{{{problem.variable} \\to {point_disp}^-}} {sp.latex(func)} \\approx {sp.latex(left_limit)}$, $\\lim_{{{problem.variable} \\to {point_disp}^+}} {sp.latex(func)} \\approx {sp.latex(right_limit)}$",
                            explanation="Approximate the limit by evaluating the function very close to the point from both sides."
                        )
                        
                        problem.add_step(
                            step=f"Final answer (approximate): $\\boxed{{{sp.latex(result)}}}$",
                            explanation="The limit exists and is approximately equal to this value."
                        )
                        
                        return problem.to_dict()
                    else:
                        # Left and right limits are different
                        problem.add_step(
                            step=f"The limit does not exist because the left and right limits are different: \\lim_{{{problem.variable} \\to {point_disp}^-}} {sp.latex(func)} \\approx {sp.latex(left_limit)}$, $\\lim_{{{problem.variable} \\to {point_disp}^+}} {sp.latex(func)} \\approx {sp.latex(right_limit)}$",
                            explanation="For a limit to exist, the left and right limits must be equal."
                        )
                        
                        problem.add_step(
                            step="Final answer: $\\boxed{\\text{The limit does not exist.}}$",
                            explanation="The left and right limits are different, so the limit does not exist."
                        )
                        
                        return problem.to_dict()
                        
            except Exception as e:
                # If numerical approximation also fails, give up
                problem.add_step(
                    step="Unable to evaluate the limit using standard methods.",
                    explanation="The limit could not be evaluated using direct substitution, L'Hôpital's Rule, or numerical approximation."
                )
                
                return {
                    'error': f"Could not evaluate limit: {str(e)}",
                    'problem': problem.to_dict()
                }
    
    except Exception as e:
        return {
            'error': f"Error solving limit: {str(e)}",
            'problem': problem.to_dict()
        }

def solve_one_sided_limit(expr_str: str, variable: str, point: str, direction: str = '+') -> Dict:
    """
    Solve a one-sided limit problem.
    
    Args:
        expr_str: The expression to find the limit of
        variable: The variable in the expression
        point: The point the variable is approaching
        direction: '+' for right-hand limit, '-' for left-hand limit
        
    Returns:
        Dict: The solution with steps
    """
    problem = CalculusProblem(
        ProblemType.LIMIT,
        expr_str,
        variable=variable,
        bounds=(point, None)
    )
    
    try:
        # Parse the expression and point
        func = sp.sympify(expr_str, evaluate=False)
        x = sp.Symbol(variable)
        
        # Parse the point
        if point == 'oo':
            point = sp.oo
        elif point == '-oo':
            point = -sp.oo
        else:
            point = sp.sympify(point)
        
        # Add original limit
        point_disp = '\\infty' if point == sp.oo else '-\\infty' if point == -sp.oo else sp.latex(point)
        limit_symbol = f'\\lim_{{{variable} \\to {point}{direction}}}'
        
        problem.add_step(
            step=f"Original {direction}-sided limit: ${limit_symbol} {sp.latex(func)}$",
            explanation=f"Start with the original {direction}-sided limit expression."
        )
        
        # Compute the one-sided limit
        if direction == '+':
            result = sp.limit(func, x, point, dir='+')
        else:  # direction == '-'
            result = sp.limit(func, x, point, dir='-')
        
        # Add the result
        problem.add_step(
            step=f"{direction.upper()}-sided limit: ${limit_symbol} {sp.latex(func)} = {sp.latex(result)}$",
            explanation=f"The {direction}-sided limit was evaluated."
        )
        
        # Final answer
        problem.add_step(
            step=f"Final answer: $\\boxed{{{sp.latex(result)}}}$",
            explanation=f"This is the value of the {direction}-sided limit."
        )
        
        return problem.to_dict()
        
    except Exception as e:
        return {
            'error': f"Error solving {direction}-sided limit: {str(e)}",
            'problem': problem.to_dict()
        }

def solve_limit_at_infinity(expr_str: str, variable: str, point: str = 'oo') -> Dict:
    """
    Solve a limit as the variable approaches infinity.
    
    Args:
        expr_str: The expression to find the limit of
        variable: The variable in the expression
        point: The point the variable is approaching ('oo' for +∞, '-oo' for -∞)
        
    Returns:
        Dict: The solution with steps
    """
    problem = CalculusProblem(
        ProblemType.LIMIT,
        expr_str,
        variable=variable,
        bounds=(point, None)
    )
    
    try:
        # Parse the expression
        func = sp.sympify(expr_str, evaluate=False)
        x = sp.Symbol(variable)
        
        # Parse the point
        if point == 'oo':
            point_sym = sp.oo
            point_disp = '\\infty'
        elif point == '-oo':
            point_sym = -sp.oo
            point_disp = '-\\infty'
        else:
            raise ValueError("point must be 'oo' or '-oo'")
        
        # Add original limit
        problem.add_step(
            step=f"Original limit at infinity: $\\lim_{{{variable} \\to {point_disp}}} {sp.latex(func)}$",
            explanation="Start with the original limit expression as the variable approaches infinity."
        )
        
        # Compute the limit
        result = sp.limit(func, x, point_sym)
        
        # Add the result
        problem.add_step(
            step=f"Limit at infinity: $\\lim_{{{variable} \\to {point_disp}}} {sp.latex(func)} = {sp.latex(result)}$",
            explanation="The limit as the variable approaches infinity was evaluated."
        )
        
        # Final answer
        problem.add_step(
            step=f"Final answer: $\\boxed{{{sp.latex(result)}}}$",
            explanation="This is the value of the limit as the variable approaches infinity."
        )
        
        return problem.to_dict()
        
    except Exception as e:
        return {
            'error': f"Error solving limit at infinity: {str(e)}",
            'problem': problem.to_dict()
        }

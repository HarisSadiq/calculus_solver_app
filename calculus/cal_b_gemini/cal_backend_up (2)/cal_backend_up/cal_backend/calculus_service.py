from google import genai
from google.genai import types
import config
import json
import re
from typing import Any, Dict, Optional

from calculus_solver.utils.latex_to_readable import latex_to_readable

client = genai.Client(api_key=config.GEMINI_API_KEY)


ALLOWED_QUESTION_TYPES = {"integral", "derivative", "limit"}


def _extract_json_object(text: str) -> Optional[str]:
    """
    Gemini sometimes wraps JSON in markdown fences or adds extra text.
    This extracts the first top-level JSON object substring if possible.
    """
    if not text:
        return None

    # Strip common markdown fences
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    # Fast path: already looks like JSON object
    if cleaned.startswith("{") and cleaned.endswith("}"):
        return cleaned

    # Best-effort: find first {...} block
    m = re.search(r"\{[\s\S]*\}", cleaned)
    return m.group(0) if m else None


def _normalize_question_type(raw: Optional[str]) -> str:
    if not raw:
        return "unknown"
    t = str(raw).strip().lower()
    # accept common variants
    if t in {"integration", "integrate", "integral"}:
        return "integral"
    if t in {"derivative", "differentiate", "differentiation"}:
        return "derivative"
    if t in {"limit", "limits"}:
        return "limit"
    return t


def _strip_math_delimiters(s: str) -> str:
    if not s:
        return ""
    # Remove common LaTeX math delimiters and boxing
    out = str(s)
    out = out.replace("$$", "").replace("$", "")
    out = out.replace("\\boxed{", "").replace("}", "")
    return out.strip()


def _to_readable_text(s: str) -> str:
    """
    Convert a (possibly LaTeX-y) string into a human-readable string with symbols.
    """
    if not s:
        return ""
    cleaned = _strip_math_delimiters(s)
    try:
        return latex_to_readable(cleaned)
    except Exception:
        # As a fallback, return cleaned string
        return cleaned


def solve_from_image(image_bytes, mime_type="image/png") -> Dict[str, Any]:
    """
    Send image to Gemini and get structured solution.
    Returns a dict with keys (stable for Flutter):
    - question_type: integral | derivative | limit
    - question_latex: LaTeX of the question
    - question_human: readable text with symbols (unicode) for display
    - overall_solution: final answer (readable)
    - steps: multi-line readable explanation
    - steps_list: list of step strings (optional)
    - latex: final answer in LaTeX (optional)
    """
    try:
        # Wrap image as a Part
        image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)

        # Strongly structured prompt
        prompt = (
            "You are a calculus expert. The user uploaded an image of a calculus problem. "
            "IMPORTANT: Only handle INTEGRALS, DERIVATIVES, or LIMITS. If the problem is not one of these, "
            'return {"question_type":"unsupported","reason":"not_calculus"} and nothing else.\n\n'
            "Otherwise, return a JSON object with EXACTLY these fields (no extra keys):\n"
            "{\n"
            '  "question_type": "<integral|derivative|limit>",\n'
            '  "question_latex": "<LaTeX of the question, no surrounding $>",\n'
            '  "latex": "<LaTeX of the final answer, no surrounding $>",\n'
            '  "question_human": "<Same question as readable text (unicode symbols allowed). Keep it short.>",\n'
            '  "overall_solution": "<Final answer as readable text (unicode symbols allowed).>",\n'
            '  "steps": "<Step-by-step explanation, human readable, numbered as 1., 2., 3. etc.>",\n'
            '  "steps_list": ["<step 1>", "<step 2>", "<step 3>"]\n'
            "}\n"
            "Rules:\n"
            "- steps_list must match the same steps as steps.\n"
            "- Keep question_human and overall_solution concise.\n"
            "- Do not wrap anything in markdown code fences.\n"
        )

        # Generate response with Gemini
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[prompt, image_part],
        )

        text_output = (response.text or "").strip()

        json_blob = _extract_json_object(text_output)
        if not json_blob:
            return {
                "question_type": "unknown",
                "question_latex": "",
                "latex": "",
                "question_human": "Could not parse question from image",
                "overall_solution": "",
                "steps": text_output,
                "steps_list": [],
            }

        try:
            data = json.loads(json_blob)
        except json.JSONDecodeError:
            return {
                "question_type": "unknown",
                "question_latex": "",
                "latex": "",
                "question_human": "Could not parse JSON from model output",
                "overall_solution": "",
                "steps": text_output,
                "steps_list": [],
            }

        # Normalize and backfill readable question if needed
        qt = _normalize_question_type(data.get("question_type"))
        question_latex = (data.get("question_latex") or "").strip()
        final_latex = (data.get("latex") or "").strip()

        question_human = (data.get("question_human") or "").strip()
        if not question_human and question_latex:
            question_human = latex_to_readable(question_latex)

        overall_solution = (data.get("overall_solution") or "").strip()
        if not overall_solution and final_latex:
            overall_solution = latex_to_readable(final_latex)

        # Steps often contain LaTeX; convert to readable symbols
        steps = _to_readable_text((data.get("steps") or "").strip())

        raw_steps_list = data.get("steps_list") if isinstance(data.get("steps_list"), list) else []
        steps_list = []
        for item in raw_steps_list:
            try:
                steps_list.append(_to_readable_text(str(item)))
            except Exception:
                steps_list.append(str(item))

        # If steps_list exists but steps string is empty, build a numbered steps string
        if not steps and steps_list:
            steps = "\n".join([f"{i+1}. {s}" for i, s in enumerate(steps_list)])

        return {
            "question_type": qt,
            "question_latex": question_latex,
            "latex": final_latex,
            "question_human": question_human,
            "overall_solution": overall_solution,
            "steps": steps,
            "steps_list": steps_list,
        }

    except Exception as e:
        print("Gemini API error:", e)
        raise e

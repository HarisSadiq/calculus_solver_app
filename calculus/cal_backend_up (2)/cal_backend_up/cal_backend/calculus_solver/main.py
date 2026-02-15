"""
calculus_solver/main_solver.py
Main integration for solving calculus problems from OCR input
(FIXED & STABLE VERSION)
"""

import re
from typing import Dict

from .parser.problem_parser import (
    CalculusProblem,
    ProblemType,
    identify_problem
)

from .solver.derivatives import solve_derivative
from .solver.integrals import solve_integral
from .solver.limits import solve_limit
from .cleaner.clean_equation import OCRCleaner


# -------------------------------------------------
# Utility: Detect differentiation variable
# -------------------------------------------------
def detect_variable(expr: str) -> str:
    for v in ['x', 't', 'y', 'z']:
        if re.search(rf'\b{v}\b', expr):
            return v
    return 'x'


# -------------------------------------------------
# Main OCR Solver
# -------------------------------------------------
class CalculusOCRSolver:
    """Main class for solving calculus problems from OCR input"""

    @staticmethod
    def solve_from_ocr(ocr_latex: str, question_type: str = None) -> Dict:
        """
        Solve calculus problem from OCR LaTeX

        Args:
            ocr_latex: Raw OCR LaTeX string
            question_type: Optional hint ('derivative', 'integral', 'limit')

        Returns:
            Dict with solution steps
        """

        print("\n" + "=" * 60)
        print("CALCULUS OCR SOLVER")
        print("=" * 60)

        # -----------------------------
        # STEP 1: Clean OCR text ONCE
        # -----------------------------
        cleaned_text = OCRCleaner.clean_ocr_text(ocr_latex)
        print("\n[STEP 1] Cleaned OCR:")
        print(cleaned_text)

        # -----------------------------
        # STEP 2: Detect problem type
        # -----------------------------
        lower = cleaned_text.lower()

        if question_type:
            qt = question_type.lower()
            if qt == 'derivative':
                prob_type = ProblemType.DERIVATIVE
            elif qt == 'integral':
                prob_type = ProblemType.INTEGRAL
            elif qt == 'limit':
                prob_type = ProblemType.LIMIT
            else:
                prob_type = identify_problem(cleaned_text)

        else:
            # Strong OCR-proof heuristics
            if any(k in lower for k in [
                'd/dx', 'dy/dx', 'derivative', 'differentiate',
                'd y', 'd x', 'fipd', 'fipr', '∂'
            ]):
                prob_type = ProblemType.DERIVATIVE

            elif any(k in lower for k in [
                '\\int', '∫', 'integral'
            ]):
                prob_type = ProblemType.INTEGRAL

            elif any(k in lower for k in [
                'limit', '\\lim'
            ]) or re.search(r'l\s+i\s+m', cleaned_text, re.IGNORECASE):
                prob_type = ProblemType.LIMIT

            else:
                prob_type = identify_problem(cleaned_text)

        print("\n[STEP 2] Detected Type:", prob_type.name)

        # -----------------------------
        # STEP 3: Detect variable
        # -----------------------------
        variable = detect_variable(cleaned_text)
        print("[STEP 3] Variable detected:", variable)

        # -----------------------------
        # STEP 4: Create problem object
        # -----------------------------
        problem = CalculusProblem(
            problem_type=prob_type,
            expression=cleaned_text,
            variable=variable
        )

        # -----------------------------
        # STEP 5: Solve
        # -----------------------------
        print("\n[STEP 4] Solving...")

        try:
            if prob_type == ProblemType.DERIVATIVE:
                result = solve_derivative(problem)

            elif prob_type == ProblemType.INTEGRAL:
                result = solve_integral(problem)

            elif prob_type == ProblemType.LIMIT:
                result = solve_limit(problem)

            else:
                # Safe fallback
                result = solve_derivative(problem)

            # Metadata (safe, non-breaking)
            result['ocr_input'] = ocr_latex
            result['cleaned_input'] = cleaned_text
            result['problem_type'] = prob_type.name

            if 'error' in result:
                print("\n❌ ERROR:", result['error'])
            else:
                print("\n✅ SOLVED SUCCESSFULLY")

            return result

        except Exception as e:
            import traceback
            traceback.print_exc()

            return {
                'error': f"Failed to solve: {str(e)}",
                'ocr_input': ocr_latex,
                'cleaned_input': cleaned_text,
                'problem_type': prob_type.name,
            }


# -------------------------------------------------
# Optional helper for image input
# -------------------------------------------------
def solve_calculus_from_image(image_path: str, ocr_service, question_type: str = None) -> Dict:
    """
    Solve calculus problem directly from image
    """

    ocr_result = ocr_service.extract_latex(image_path)
    latex_str = ocr_result.get('latex', '')

    return CalculusOCRSolver.solve_from_ocr(latex_str, question_type)

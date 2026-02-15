from typing import Dict, Any, Optional, List, Union
import logging

from .cleaner.clean_equation import clean_equation, normalize_equation
from .parser.problem_parser import parse_problem, CalculusProblem, ProblemType
from .solver.derivatives import (
    solve_derivative,
    solve_higher_order_derivative,
    solve_partial_derivative,
)
from .solver.integrals import (
    solve_integral,
    solve_multiple_integrals,
    solve_improper_integral,
)
from .solver.limits import (
    solve_limit,
    solve_one_sided_limit,
    solve_limit_at_infinity,
)

logger = logging.getLogger(__name__)


def solve_from_ocr(
    expression: str,
    *,
    variable: str = "x",
    order: int = 1,
    bounds: Optional[List[Optional[Union[float, str]]]] = None,
    direction: Optional[str] = None,
    point: Optional[Union[float, str]] = None,
) -> Dict[str, Any]:
    """
    Clean OCR LaTeX/math, detect problem type, and return a step-by-step solution.

    Args:
        expression: OCR text (noisy LaTeX/math)
        variable: main variable (default 'x')
        order: derivative order if applicable
        bounds: [lower, upper] for definite integrals; use 'oo'/'-oo' for infinities
        direction: '+' or '-' for one-sided limits
        point: limit point (number, 'oo', or '-oo')

    Returns:
        dict with keys: success, problem_type, result, steps (if available), error (if any)
    """
    try:
        cleaned_expr = clean_equation(expression)
        normalized_expr = normalize_equation(cleaned_expr)

        problem = parse_problem(normalized_expr)
        # Heuristic fallback if parser couldn't identify
        if problem.problem_type == ProblemType.UNKNOWN:
            expr_low = normalized_expr.lower()
            if ('\\int' in normalized_expr) or ('∫' in normalized_expr):
                problem.problem_type = ProblemType.INTEGRAL
            elif ('\\lim' in normalized_expr) or ('lim' in expr_low) or re.search(r'l\s+i\s+m', normalized_expr, re.IGNORECASE):
                problem.problem_type = ProblemType.LIMIT
            elif ('d/d' in expr_low) or ("'" in normalized_expr) or ('∂' in normalized_expr) or ('\\frac{d' in normalized_expr):
                problem.problem_type = ProblemType.DERIVATIVE
        problem.variable = variable or problem.variable

        if problem.problem_type == ProblemType.DERIVATIVE:
            if order and order > 1:
                try:
                    result = solve_higher_order_derivative(normalized_expr, order, variable or 'x')
                    steps = result.get('steps') if isinstance(result, dict) else []
                    if result.get('error'):
                        # If there's an error in result, still return what we have
                        return {
                            "success": False,
                            "problem_type": "derivative",
                            "result": result,
                            "steps": steps,
                            "error": result.get('error'),
                        }
                    return {
                        "success": True,
                        "problem_type": "derivative",
                        "result": result,
                        "steps": steps,
                    }
                except Exception as e:
                    logger.exception(f"Error solving higher order derivative: {e}")
                    return {"success": False, "problem_type": "derivative", "error": str(e), "result": None, "steps": []}
            else:
                try:
                    deriv_problem = CalculusProblem(ProblemType.DERIVATIVE, normalized_expr, variable=variable or 'x')
                    result = solve_derivative(deriv_problem)
                    # Check if result has an error
                    if isinstance(result, dict) and result.get('error'):
                        return {
                            "success": False,
                            "problem_type": "derivative",
                            "result": result,
                            "steps": deriv_problem.steps if hasattr(deriv_problem, 'steps') else [],
                            "error": result.get('error'),
                        }
                    return {
                        "success": True,
                        "problem_type": "derivative",
                        "result": result,
                        "steps": deriv_problem.steps,
                    }
                except Exception as e:
                    logger.exception(f"Error solving derivative: {e}")
                    return {"success": False, "problem_type": "derivative", "error": str(e), "result": None, "steps": []}

        if problem.problem_type == ProblemType.INTEGRAL:
            try:
                integral_problem = CalculusProblem(
                    ProblemType.INTEGRAL,
                    normalized_expr,
                    variable=variable or 'x',
                    bounds=(bounds[0], bounds[1]) if bounds and len(bounds) >= 2 else (None, None),
                )
                result = solve_integral(integral_problem)
                # Check if result has an error
                if isinstance(result, dict) and result.get('error'):
                    return {
                        "success": False,
                        "problem_type": "integral",
                        "result": result,
                        "steps": integral_problem.steps if hasattr(integral_problem, 'steps') else [],
                        "error": result.get('error'),
                    }
                return {
                    "success": True,
                    "problem_type": "integral",
                    "result": result,
                    "steps": integral_problem.steps,
                }
            except Exception as e:
                logger.exception(f"Error solving integral: {e}")
                return {"success": False, "problem_type": "integral", "error": str(e), "result": None, "steps": []}

        if problem.problem_type == ProblemType.LIMIT:
            try:
                if direction in ['+', '-'] and point is not None:
                    result = solve_one_sided_limit(normalized_expr, variable or 'x', str(point), direction)
                    steps = result.get('steps') if isinstance(result, dict) else []
                    if result.get('error'):
                        return {
                            "success": False,
                            "problem_type": "limit",
                            "result": result,
                            "steps": steps,
                            "error": result.get('error'),
                        }
                    return {
                        "success": True,
                        "problem_type": "limit",
                        "result": result,
                        "steps": steps,
                    }
                if isinstance(point, str) and point in ['oo', '-oo']:
                    result = solve_limit_at_infinity(normalized_expr, variable or 'x', point)
                    steps = result.get('steps') if isinstance(result, dict) else []
                    if result.get('error'):
                        return {
                            "success": False,
                            "problem_type": "limit",
                            "result": result,
                            "steps": steps,
                            "error": result.get('error'),
                        }
                    return {
                        "success": True,
                        "problem_type": "limit",
                        "result": result,
                        "steps": steps,
                    }
                limit_problem = CalculusProblem(
                    ProblemType.LIMIT, normalized_expr, variable=variable or 'x', bounds=(str(point) if point is not None else None, None)
                )
                result = solve_limit(limit_problem)
                if isinstance(result, dict) and result.get('error'):
                    return {
                        "success": False,
                        "problem_type": "limit",
                        "result": result,
                        "steps": limit_problem.steps if hasattr(limit_problem, 'steps') else [],
                        "error": result.get('error'),
                    }
                return {
                    "success": True,
                    "problem_type": "limit",
                    "result": result,
                    "steps": limit_problem.steps,
                }
            except Exception as e:
                logger.exception(f"Error solving limit: {e}")
                return {"success": False, "problem_type": "limit", "error": str(e), "result": None, "steps": []}

        # Final fallback: try integral if it looks like an integral, even if above didn't trigger
        if ('\\int' in normalized_expr) or ('∫' in normalized_expr):
            try:
                integral_problem = CalculusProblem(ProblemType.INTEGRAL, normalized_expr, variable=variable or 'x', bounds=(None, None))
                result = solve_integral(integral_problem)
                if isinstance(result, dict) and result.get('error'):
                    return {
                        "success": False,
                        "problem_type": "integral",
                        "result": result,
                        "steps": integral_problem.steps if hasattr(integral_problem, 'steps') else [],
                        "error": result.get('error'),
                    }
                return {
                    "success": True,
                    "problem_type": "integral",
                    "result": result,
                    "steps": integral_problem.steps,
                }
            except Exception as e:
                logger.exception(f"Error in fallback integral solving: {e}")
                return {"success": False, "problem_type": "integral", "error": str(e), "result": None, "steps": []}

        return {"success": False, "error": "Could not determine the type of calculus problem.", "result": None, "steps": []}

    except Exception as e:
        logger.exception("Error in solve_from_ocr")
        return {"success": False, "error": f"Error solving problem: {str(e)}", "result": None}

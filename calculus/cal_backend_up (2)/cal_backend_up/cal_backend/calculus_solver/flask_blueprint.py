from flask import Blueprint, request, jsonify
from typing import Optional, Union, List

from .service import solve_from_ocr
from .parser.problem_parser import CalculusProblem, ProblemType
from .solver.derivatives import solve_derivative, solve_higher_order_derivative
from .solver.integrals import solve_integral
from .solver.limits import solve_limit, solve_one_sided_limit, solve_limit_at_infinity
from .cleaner.clean_equation import clean_equation, normalize_equation
from .parser.problem_parser import parse_problem

calc_bp = Blueprint("calc", __name__)

@calc_bp.get("/health")
def health():
    return jsonify({"status": "healthy"})

@calc_bp.post("/solve")
def solve_auto():
    data = request.get_json(force=True, silent=True) or {}
    expression: str = data.get("expression", "")
    variable: str = data.get("variable", "x")
    order: int = int(data.get("order", 1))
    bounds: Optional[List[Optional[Union[float, str]]]] = data.get("bounds")
    direction: Optional[str] = data.get("direction")
    point: Optional[Union[float, str]] = data.get("point")

    if not expression:
        return jsonify({"success": False, "error": "'expression' is required"}), 400

    result = solve_from_ocr(
        expression=expression,
        variable=variable,
        order=order,
        bounds=bounds,
        direction=direction,
        point=point,
    )
    return jsonify(result)

@calc_bp.post("/derivative")
def solve_derivative_endpoint():
    data = request.get_json(force=True, silent=True) or {}
    expression: str = data.get("expression", "")
    variable: str = data.get("variable", "x")
    order: int = int(data.get("order", 1))

    if not expression:
        return jsonify({"success": False, "error": "'expression' is required"}), 400

    cleaned = clean_equation(expression)
    normalized = normalize_equation(cleaned)

    if order > 1:
        result = solve_higher_order_derivative(normalized, order, variable)
        return jsonify({"success": True, "problem_type": "derivative", "result": result})

    problem = CalculusProblem(ProblemType.DERIVATIVE, normalized, variable=variable)
    result = solve_derivative(problem)
    return jsonify({"success": True, "problem_type": "derivative", "result": result, "steps": problem.steps})

@calc_bp.post("/integral")
def solve_integral_endpoint():
    data = request.get_json(force=True, silent=True) or {}
    expression: str = data.get("expression", "")
    variable: str = data.get("variable", "x")
    bounds = data.get("bounds")

    if not expression:
        return jsonify({"success": False, "error": "'expression' is required"}), 400

    cleaned = clean_equation(expression)
    normalized = normalize_equation(cleaned)

    lb = bounds[0] if bounds and len(bounds) >= 1 else None
    ub = bounds[1] if bounds and len(bounds) >= 2 else None

    problem = CalculusProblem(ProblemType.INTEGRAL, normalized, variable=variable, bounds=(lb, ub))
    result = solve_integral(problem)
    return jsonify({"success": True, "problem_type": "integral", "result": result, "steps": problem.steps})

@calc_bp.post("/limit")
def solve_limit_endpoint():
    data = request.get_json(force=True, silent=True) or {}
    expression: str = data.get("expression", "")
    variable: str = data.get("variable", "x")
    point: Optional[Union[float, str]] = data.get("point")
    direction: Optional[str] = data.get("direction")

    if not expression:
        return jsonify({"success": False, "error": "'expression' is required"}), 400

    cleaned = clean_equation(expression)
    normalized = normalize_equation(cleaned)

    # One-sided limit
    if direction in ['+', '-'] and point is not None:
        result = solve_one_sided_limit(normalized, variable, str(point), direction)
        return jsonify({"success": True, "problem_type": "limit", "result": result})

    # Limit at infinity
    if isinstance(point, str) and point in ['oo', '-oo', 'inf', '-inf', 'infinity', '-infinity']:
        pt = 'oo' if point in ['oo', 'inf', 'infinity'] else '-oo'
        result = solve_limit_at_infinity(normalized, variable, pt)
        return jsonify({"success": True, "problem_type": "limit", "result": result})

    # General limit
    problem = CalculusProblem(ProblemType.LIMIT, normalized, variable=variable, bounds=(str(point) if point is not None else None, None))
    result = solve_limit(problem)
    return jsonify({"success": True, "problem_type": "limit", "result": result, "steps": problem.steps})

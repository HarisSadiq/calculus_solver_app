from fastapi import FastAPI, HTTPException, Request, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional, List, Union
import sympy as sp
import logging

# Import our modules (package-relative for safe inclusion)
from .cleaner.clean_equation import clean_equation, normalize_equation, preprocess_expression
from .parser.problem_parser import identify_problem, parse_problem, CalculusProblem, ProblemType
from .solver.derivatives import solve_derivative, solve_higher_order_derivative, solve_partial_derivative
from .solver.integrals import solve_integral, solve_multiple_integrals, solve_improper_integral
from .solver.limits import solve_limit, solve_one_sided_limit, solve_limit_at_infinity
from .utils.math_normalizer import MathNormalizer

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Calculus Solver API",
    description="A REST API for solving calculus problems including derivatives, integrals, and limits.",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request models
class SolveRequest(BaseModel):
    expression: str
    problem_type: Optional[str] = None
    variable: Optional[str] = "x"
    order: Optional[int] = 1
    bounds: Optional[List[Optional[Union[float, str]]]] = None

class DerivativeRequest(SolveRequest):
    order: int = 1
    wrt: Optional[str] = None  # with respect to

class IntegralRequest(SolveRequest):
    bounds: Optional[List[Optional[Union[float, str]]]] = None  # [lower, upper]

class LimitRequest(SolveRequest):
    point: Union[float, str]  # Can be a number or 'oo'/'inf' for infinity
    direction: Optional[str] = None  # '+', '-', or None for two-sided

# Response model
class SolutionResponse(BaseModel):
    success: bool
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    problem_type: Optional[str] = None
    steps: Optional[List[Dict[str, str]]] = None

# Helper functions
def create_error_response(error_msg: str, status_code: int = 400) -> Dict[str, Any]:
    """Create a standardized error response."""
    return {
        "success": False,
        "error": error_msg,
        "result": None
    }

# API endpoints
@app.get("/")
async def root():
    return {
        "message": "Welcome to the Calculus Solver API",
        "endpoints": [
            {"path": "/solve", "method": "POST", "description": "Automatically detect and solve calculus problems"},
            {"path": "/derivative", "method": "POST", "description": "Solve derivative problems"},
            {"path": "/integral", "method": "POST", "description": "Solve integral problems"},
            {"path": "/limit", "method": "POST", "description": "Solve limit problems"},
            {"path": "/health", "method": "GET", "description": "Check API health"}
        ]
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/solve", response_model=SolutionResponse)
async def solve_problem(request: Request, solve_request: SolveRequest):
    """
    Automatically detect and solve a calculus problem.
    """
    try:
        # Clean and preprocess the expression
        cleaned_expr = clean_equation(solve_request.expression)
        normalized_expr = normalize_equation(cleaned_expr)
        
        # Parse the problem
        problem = parse_problem(normalized_expr)
        
        # Override variable if provided
        if solve_request.variable:
            problem.variable = solve_request.variable
        
        # Solve based on problem type
        if problem.problem_type == ProblemType.DERIVATIVE:
            if solve_request.order > 1:
                return await solve_higher_order_derivative_endpoint(request, solve_request)
            else:
                return await solve_derivative_endpoint(request, solve_request)
                
        elif problem.problem_type == ProblemType.INTEGRAL:
            return await solve_integral_endpoint(request, solve_request)
            
        elif problem.problem_type == ProblemType.LIMIT:
            return await solve_limit_endpoint(request, solve_request)
            
        else:
            return create_error_response("Could not determine the type of calculus problem.")
            
    except Exception as e:
        logger.error(f"Error solving problem: {str(e)}", exc_info=True)
        return create_error_response(f"Error solving problem: {str(e)}")

@app.post("/derivative", response_model=SolutionResponse)
async def solve_derivative_endpoint(request: Request, derivative_request: DerivativeRequest):
    """
    Solve a derivative problem.
    """
    try:
        # Clean and preprocess the expression
        cleaned_expr = clean_equation(derivative_request.expression)
        normalized_expr = normalize_equation(cleaned_expr)
        
        # Create a problem instance
        problem = CalculusProblem(
            ProblemType.DERIVATIVE,
            normalized_expr,
            variable=derivative_request.variable or 'x',
            wrt=derivative_request.wrt or derivative_request.variable or 'x'
        )
        
        # Solve the derivative
        if derivative_request.order > 1:
            result = solve_higher_order_derivative(
                normalized_expr,
                derivative_request.order,
                derivative_request.variable or 'x'
            )
        else:
            result = solve_derivative(problem)
        
        return {
            "success": True,
            "problem_type": "derivative",
            "result": result,
            "steps": problem.steps if hasattr(problem, 'steps') else []
        }
        
    except Exception as e:
        logger.error(f"Error solving derivative: {str(e)}", exc_info=True)
        return create_error_response(f"Error solving derivative: {str(e)}")

@app.post("/integral", response_model=SolutionResponse)
async def solve_integral_endpoint(request: Request, integral_request: IntegralRequest):
    """
    Solve an integral problem.
    """
    try:
        # Clean and preprocess the expression
        cleaned_expr = clean_equation(integral_request.expression)
        normalized_expr = normalize_equation(cleaned_expr)
        
        # Parse bounds if provided
        bounds = None
        if integral_request.bounds and len(integral_request.bounds) >= 2:
            bounds = (
                integral_request.bounds[0],
                integral_request.bounds[1] if len(integral_request.bounds) > 1 else None
            )
        
        # Create a problem instance
        problem = CalculusProblem(
            ProblemType.INTEGRAL,
            normalized_expr,
            variable=integral_request.variable or 'x',
            bounds=bounds
        )
        
        # Solve the integral
        result = solve_integral(problem)
        
        return {
            "success": True,
            "problem_type": "integral",
            "result": result,
            "steps": problem.steps if hasattr(problem, 'steps') else []
        }
        
    except Exception as e:
        logger.error(f"Error solving integral: {str(e)}", exc_info=True)
        return create_error_response(f"Error solving integral: {str(e)}")

@app.post("/limit", response_model=SolutionResponse)
async def solve_limit_endpoint(request: Request, limit_request: LimitRequest):
    """
    Solve a limit problem.
    """
    try:
        # Clean and preprocess the expression
        cleaned_expr = clean_equation(limit_request.expression)
        normalized_expr = normalize_equation(cleaned_expr)
        
        # Parse the point
        point = limit_request.point
        if isinstance(point, str):
            point = point.lower()
            if point in ['oo', 'inf', 'infinity']:
                point = 'oo'
            elif point in ['-oo', '-inf', '-infinity']:
                point = '-oo'
        
        # Create a problem instance
        problem = CalculusProblem(
            ProblemType.LIMIT,
            normalized_expr,
            variable=limit_request.variable or 'x',
            bounds=(str(point), None)  # Store point in bounds for limit
        )
        
        # Solve the limit
        if limit_request.direction in ['+', '-']:
            result = solve_one_sided_limit(
                normalized_expr,
                limit_request.variable or 'x',
                str(point),
                limit_request.direction
            )
        elif str(point) in ['oo', '-oo']:
            result = solve_limit_at_infinity(
                normalized_expr,
                limit_request.variable or 'x',
                str(point)
            )
        else:
            result = solve_limit(problem)
        
        return {
            "success": True,
            "problem_type": "limit",
            "result": result,
            "steps": problem.steps if hasattr(problem, 'steps') else []
        }
        
    except Exception as e:
        logger.error(f"Error solving limit: {str(e)}", exc_info=True)
        return create_error_response(f"Error solving limit: {str(e)}")

# Example usage
"""
Expose an APIRouter with identical endpoints so this module can be mounted
into an existing FastAPI project without modifying global auth or app setup.
"""
router = APIRouter()

# Map existing handlers onto the router
router.add_api_route("/", root, methods=["GET"])
router.add_api_route("/health", health_check, methods=["GET"])
router.add_api_route("/solve", solve_problem, methods=["POST"], response_model=SolutionResponse)
router.add_api_route("/derivative", solve_derivative_endpoint, methods=["POST"], response_model=SolutionResponse)
router.add_api_route("/integral", solve_integral_endpoint, methods=["POST"], response_model=SolutionResponse)
router.add_api_route("/limit", solve_limit_endpoint, methods=["POST"], response_model=SolutionResponse)

# Keep this file runnable as a standalone service
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

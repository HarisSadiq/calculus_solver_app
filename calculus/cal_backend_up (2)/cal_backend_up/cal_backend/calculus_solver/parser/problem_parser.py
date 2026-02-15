import re
import sympy as sp
from typing import Dict, Tuple, Optional, Union, List
from enum import Enum, auto

class ProblemType(Enum):
    DERIVATIVE = auto()
    INTEGRAL = auto()
    LIMIT = auto()
    UNKNOWN = auto()

class CalculusProblem:
    def __init__(self, problem_type: ProblemType, expression: str, variable: str = 'x', 
                 wrt: str = None, bounds: Tuple[Optional[Union[int, float, str]], Optional[Union[int, float, str]]] = (None, None)):
        self.problem_type = problem_type
        self.expression = expression
        self.variable = variable
        self.with_respect_to = wrt if wrt else variable
        self.bounds = bounds  # For definite integrals or limits
        self.steps = []
    
    def add_step(self, step: str, explanation: str = ""):
        """Add a step to the solution with an optional explanation."""
        self.steps.append({
            'step': step,
            'explanation': explanation
        })
    
    def to_dict(self) -> Dict:
        """Convert the problem and its solution to a dictionary."""
        return {
            'problem_type': self.problem_type.name.lower(),
            'expression': self.expression,
            'variable': self.variable,
            'with_respect_to': self.with_respect_to,
            'bounds': self.bounds,
            'steps': self.steps
        }

def identify_problem(expression: str) -> ProblemType:
    """
    Identify the type of calculus problem by analyzing the expression.
    Checks for integrals first (most specific), then limits, then derivatives.
    
    Args:
        expression: The mathematical expression to analyze
        
    Returns:
        ProblemType: The identified problem type
    """
    if not expression:
        return ProblemType.UNKNOWN
    
    expr_lower = expression.lower()
    expr_normalized = expression
    
    # Priority 1: Check for integrals (most specific pattern)
    # Look for \int, ∫, or integral keywords
    integral_patterns = [
        r'\\int(?![a-zA-Z])',  # \int (not followed by letter to avoid matching \integrate)
        r'∫',  # Unicode integral
        r'\\iint',  # Double integral
        r'\\iiint',  # Triple integral
    ]
    
    for pattern in integral_patterns:
        if re.search(pattern, expr_normalized, re.IGNORECASE):
            return ProblemType.INTEGRAL
    
    # Also check for integral keywords (after cleaning might have removed \int)
    if re.search(r'\bintegral\b|\bantiderivative\b|\bintegrate\b', expr_lower):
        return ProblemType.INTEGRAL
    
    # Priority 2: Check for limits
    # Look for \lim, lim, or limit keywords (including spaced "l i m")
    limit_patterns = [
        r'\\lim(?![a-zA-Z])',  # \lim (not followed by letter)
        r'\blim\s*_',  # lim_ (with underscore)
        r'\blim\s*\(',  # lim( (with parenthesis)
        r'\\lim_\{',  # \lim_{
        r'l\s+i\s+m\s*_',  # l i m_ (spaced out OCR error with underscore)
        r'\\?l\s+i\s+m\s*_',  # \l i m_ or l i m_ (spaced with underscore)
    ]
    
    for pattern in limit_patterns:
        if re.search(pattern, expr_normalized, re.IGNORECASE):
            return ProblemType.LIMIT
    
    # Check for limit keywords
    if re.search(r'\blimit\b|\bapproaches\b|\btends?\s+to\b|as\s+\w+\s*(?:->|→|approaches)', expr_lower):
        return ProblemType.LIMIT
    
    # Check for arrow patterns which often indicate limits: x -> 2 or x→2
    if re.search(r'[a-zA-Z]\s*(?:->|→)\s*[0-9]', expr_normalized):
        return ProblemType.LIMIT
    
    # Priority 3: Check for derivatives
    # Look for d/dx, f'(x), \frac{d}{dx}, etc.
    derivative_patterns = [
        r'\\frac\s*\{d[^}]*\}\s*\{d[^}]*\}',  # \frac{d}{dx} or variations
        r'd\s*/\s*d\s*[a-zA-Z]',  # d/dx (ASCII)
        r'∂\s*/\s*∂\s*[a-zA-Z]',  # ∂/∂x (partial)
        r'\\partial\s*/\s*\\partial\s*[a-zA-Z]',  # \partial/\partial x
        r'[a-zA-Z]\s*\'+',  # f'(x), f''(x), etc.
        r'\\dot\s*\{?[a-zA-Z]\}?',  # \dot{x}
        r'D_?[a-zA-Z]',  # Dx or D_x
    ]
    
    for pattern in derivative_patterns:
        if re.search(pattern, expr_normalized, re.IGNORECASE):
            return ProblemType.DERIVATIVE
    
    # Check for derivative keywords
    if re.search(r'\bderivative\b|\bdifferentiate\b|\bdifferentiation\b', expr_lower):
        return ProblemType.DERIVATIVE
    
    # Fallback: Check for implicit patterns
    # "find dy/dx" or similar
    if re.search(r'find\s+\\?frac\s*\{d[^}]*\}\s*\{d[^}]*\}|find\s+[a-zA-Z]\s*\'', expr_lower):
        return ProblemType.DERIVATIVE
    
    # If no pattern matches, return UNKNOWN
    return ProblemType.UNKNOWN

def parse_derivative(expression: str) -> CalculusProblem:
    """
    Parse a derivative expression.
    
    Args:
        expression: The derivative expression to parse
        
    Returns:
        CalculusProblem: The parsed problem
    """
    # Default values
    var = 'x'
    wrt = 'x'
    
    # Try to extract the variable
    var_match = re.search(r'[a-zA-Z]', expression)
    if var_match:
        var = var_match.group(0)
    
    # Try to extract with respect to variable (for partial derivatives)
    wrt_match = re.search(r'\\frac\s*\{d\s*\w*\}\s*\{d\s*([a-zA-Z])\s*\}', expression)
    if wrt_match:
        wrt = wrt_match.group(1)
    
    return CalculusProblem(ProblemType.DERIVATIVE, expression, var, wrt)

def parse_integral(expression: str) -> CalculusProblem:
    """
    Parse an integral expression.
    
    Args:
        expression: The integral expression to parse
        
    Returns:
        CalculusProblem: The parsed problem
    """
    # Default values
    var = 'x'
    lower_bound = None
    upper_bound = None
    
    # Try to extract the variable of integration
    var_match = re.search(r'\\int(?:\s*_\{([a-zA-Z])\})?', expression)
    if var_match and var_match.group(1):
        var = var_match.group(1)
    
    # Try to extract bounds for definite integrals
    bounds_match = re.search(r'\\int\s*_\{([^}]+)\}\s*\^\s*\{([^}]*)\}', expression)
    if bounds_match:
        lower_bound = bounds_match.group(1).strip() or None
        upper_bound = bounds_match.group(2).strip() or None
    
    return CalculusProblem(ProblemType.INTEGRAL, expression, var, bounds=(lower_bound, upper_bound))

def parse_limit(expression: str) -> CalculusProblem:
    """
    Parse a limit expression.
    
    Args:
        expression: The limit expression to parse
        
    Returns:
        CalculusProblem: The parsed problem
    """
    # Default values
    var = 'x'
    point = None
    
    # Try multiple patterns to extract the variable and point
    patterns = [
        # Pattern: \lim_{x}\to2 or \lim_{x\to2}
        r'\\lim_\{([a-zA-Z])\s*\}\s*\\?to\s*([0-9+\-\.]+)',
        # Pattern: \lim_{x\to2}
        r'\\lim_\{([a-zA-Z])\s*\\to\s*([^}]*)\}',
        # Pattern: lim_{x}\to2 (without backslash, after cleaning)
        r'\blim_\{([a-zA-Z])\s*\}\s*\\?to\s*([0-9+\-\.]+)',
        # Pattern: x -> 2 or x→2 (simple arrow pattern)
        r'([a-zA-Z])\s*(?:->|→)\s*([0-9+\-\.]+)',
    ]
    
    for pattern in patterns:
        limit_match = re.search(pattern, expression)
        if limit_match:
            var = limit_match.group(1)
            point = limit_match.group(2).strip()
            # Clean up point (remove extra characters)
            point = re.sub(r'[^0-9+\-\.]', '', point)
            break
    
    return CalculusProblem(ProblemType.LIMIT, expression, var, bounds=(point, None))

def parse_problem(expression: str) -> CalculusProblem:
    """
    Parse a calculus problem from a string expression.
    
    Args:
        expression: The expression to parse
        
    Returns:
        CalculusProblem: The parsed problem
    """
    problem_type = identify_problem(expression)
    
    if problem_type == ProblemType.DERIVATIVE:
        return parse_derivative(expression)
    elif problem_type == ProblemType.INTEGRAL:
        return parse_integral(expression)
    elif problem_type == ProblemType.LIMIT:
        return parse_limit(expression)
    else:
        # Default to derivative if type is unknown
        return CalculusProblem(ProblemType.UNKNOWN, expression)

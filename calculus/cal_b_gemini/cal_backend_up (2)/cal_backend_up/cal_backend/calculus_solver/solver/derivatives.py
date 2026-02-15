import sympy as sp
from typing import Dict, Tuple, Optional, List, Union
from ..parser.problem_parser import CalculusProblem, ProblemType
from ..utils.latex_to_readable import (
    sympy_to_readable,
    create_readable_derivative_step,
    format_step_with_readable
)
from ..utils.math_normalizer import MathNormalizer
import re

def solve_derivative(problem: CalculusProblem) -> Dict:
    """
    Solve a derivative problem. Handles LaTeX input and converts to SymPy.
    
    Args:
        problem: The derivative problem to solve
        
    Returns:
        Dict: The solution with steps
    """
    if problem.problem_type != ProblemType.DERIVATIVE:
        raise ValueError("Not a derivative problem")
    
    x = sp.Symbol(problem.variable)
    
    try:
        # Try to parse LaTeX expression first
        expr = None
        
        # Method 1: Try SymPy's parse_latex if available
        try:
            from sympy.parsing.latex import parse_latex
            if '\\' in problem.expression or '∫' in problem.expression:
                expr = parse_latex(problem.expression)
        except (ImportError, Exception):
            pass
        
        # Method 2: Extract function from derivative notation
        if expr is None:
            # Check if expression contains derivative notation like \frac{d}{dx}(f(x))
            deriv_pattern = r'\\frac\s*\{d[^}]*\}\s*\{d[^}]*\}\s*\(([^)]+)\)'
            match = re.search(deriv_pattern, problem.expression)
            if match:
                func_str = match.group(1)
                try:
                    expr = MathNormalizer.to_sympy(func_str)
                except Exception:
                    pass
            
            # Check if expression contains f'(x) notation - extract f(x)
            prime_pattern = r'([a-zA-Z])\s*\'+\s*\(([^)]+)\)'
            match = re.search(prime_pattern, problem.expression)
            if match and expr is None:
                func_str = match.group(2)
                try:
                    expr = MathNormalizer.to_sympy(func_str)
                except Exception:
                    pass
        
        # Method 3: Try MathNormalizer's LaTeX to SymPy conversion
        if expr is None:
            try:
                expr = MathNormalizer.latex_to_sympy(problem.expression, problem.variable)
            except Exception:
                pass
        
        # Method 4: Direct sympify (for simple expressions)
        if expr is None:
            try:
                # Remove derivative notation if present and try to parse the function
                cleaned = problem.expression
                cleaned = re.sub(r'\\frac\s*\{d[^}]*\}\s*\{d[^}]*\}\s*', '', cleaned)
                cleaned = re.sub(r'[a-zA-Z]\s*\'+\s*', '', cleaned)
                cleaned = re.sub(r'^\s*d\s*/\s*d\s*[a-zA-Z]\s*', '', cleaned)
                
                expr = MathNormalizer.to_sympy(cleaned)
            except Exception:
                try:
                    expr = sp.sympify(problem.expression, evaluate=False)
                except Exception as e:
                    return {
                        'error': f"Could not parse expression: {str(e)}. Expression: {problem.expression}",
                        'problem': problem.to_dict()
                    }
        
        # Ensure we have a valid expression
        if expr is None:
            return {
                'error': f"Could not parse the derivative expression: {problem.expression}",
                'problem': problem.to_dict()
            }
        
        # Find the derivative
        derivative = sp.diff(expr, x)
        
        # Add steps in readable format
        expr_readable = sympy_to_readable(expr)
        derivative_readable = sympy_to_readable(derivative)
        
        problem.add_step(
            step=f"Step 1: Identify the function\nf({problem.variable}) = {expr_readable}",
            explanation="We start with the given function that needs to be differentiated."
        )
        
        # Analyze the expression structure to show which rules apply
        step_num = 2
        
        # Check if it's a product
        if expr.is_Mul and len(expr.args) > 1:
            factors = [sympy_to_readable(arg) for arg in expr.args if not arg.is_number]
            if len(factors) > 1:
                factors_str = " · ".join(factors)
                problem.add_step(
                    step=f"Step {step_num}: Recognize the product rule\nf({problem.variable}) = {factors_str}",
                    explanation="This is a product of functions, so we'll need to apply the product rule: (fg)' = f'g + fg'."
                )
                step_num += 1
        
        # Check if it's a quotient
        if expr.is_Pow and expr.exp < 0:
            base_readable = sympy_to_readable(expr.base)
            problem.add_step(
                step=f"Step {step_num}: Recognize negative exponent\nf({problem.variable}) = 1 / ({base_readable})^{abs(expr.exp)}",
                explanation="A negative exponent represents a fraction, which may require the quotient rule."
            )
            step_num += 1
        
        # Check if it's a composition (chain rule needed)
        if expr.is_Function or (expr.is_Pow and expr.exp != 1):
            problem.add_step(
                step=f"Step {step_num}: Identify composition of functions",
                explanation="This function involves composition, so we'll apply the chain rule: (f(g(x)))' = f'(g(x)) · g'(x)."
            )
            step_num += 1
        
        # Show differentiation
        problem.add_step(
            step=f"Step {step_num}: Apply differentiation rules\nd/d{problem.variable} ({expr_readable}) = {derivative_readable}",
            explanation=f"We apply the appropriate differentiation rules (power rule, product rule, chain rule, etc.) to find the derivative with respect to {problem.variable}."
        )
        step_num += 1
        
        # Simplify if possible
        simplified = sp.simplify(derivative)
        if simplified != derivative:
            simplified_readable = sympy_to_readable(simplified)
            problem.add_step(
                step=f"Step {step_num}: Simplify the result\n{derivative_readable} = {simplified_readable}",
                explanation="We simplify the derivative expression by combining like terms and reducing fractions."
            )
            step_num += 1
        else:
            simplified_readable = derivative_readable
        
        # Final answer
        problem.add_step(
            step=f"Final Answer: {simplified_readable}",
            explanation="This is the derivative of the given function."
        )
        
        return problem.to_dict()
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {
            'error': f"Error solving derivative: {str(e)}",
            'problem': problem.to_dict()
        }

def solve_higher_order_derivative(expr_str: str, order: int, variable: str = 'x') -> Dict:
    """
    Solve higher order derivatives.
    
    Args:
        expr_str: The expression to differentiate
        order: The order of the derivative
        variable: The variable to differentiate with respect to
        
    Returns:
        Dict: The solution with steps
    """
    problem = CalculusProblem(
        ProblemType.DERIVATIVE, 
        expr_str, 
        variable=variable
    )
    
    x = sp.Symbol(variable)
    
    try:
        # Parse the expression
        expr = sp.sympify(expr_str, evaluate=False)
        
        # Add original function
        problem.add_step(
            step=f"Original function: ${sp.latex(expr)}$",
            explanation="Start with the original function."
        )
        
        # Calculate derivatives up to the specified order
        current_expr = expr
        for i in range(1, order + 1):
            current_expr = sp.diff(current_expr, x)
            
            # Add step for this derivative
            ordinal = 'st' if i == 1 else 'nd' if i == 2 else 'rd' if i == 3 else 'th'
            problem.add_step(
                step=f"{i}{ordinal} derivative: ${sp.latex(current_expr)}$",
                explanation=f"Differentiate with respect to ${variable}$."
            )
            
            # Simplify if possible
            simplified = sp.simplify(current_expr)
            if simplified != current_expr:
                problem.add_step(
                    step=f"Simplified {i}{ordinal} derivative: ${sp.latex(simplified)}$",
                    explanation="Simplify the derivative expression."
                )
                current_expr = simplified
        
        # Final answer
        problem.add_step(
            step=f"{order}th order derivative: $\\boxed{{{sp.latex(current_expr)}}}$",
            explanation=f"This is the {order}th order derivative of the given function."
        )
        
        return problem.to_dict()
        
    except (sp.SympifyError, TypeError) as e:
        return {
            'error': f"Error solving {order}th order derivative: {str(e)}",
            'problem': problem.to_dict()
        }

def solve_partial_derivative(expr_str: str, variables: List[str], order: int = 1) -> Dict:
    """
    Solve partial derivatives.
    
    Args:
        expr_str: The expression to differentiate
        variables: List of variables to differentiate with respect to
        order: The order of the partial derivative
        
    Returns:
        Dict: The solution with steps
    """
    problem = CalculusProblem(
        ProblemType.DERIVATIVE, 
        expr_str, 
        variable=variables[0] if variables else 'x'
    )
    
    try:
        # Parse the expression
        expr = sp.sympify(expr_str, evaluate=False)
        
        # Add original function
        problem.add_step(
            step=f"Original function: $f({', '.join(variables)}) = {sp.latex(expr)}$",
            explanation="Start with the original function."
        )
        
        # Calculate partial derivatives
        current_expr = expr
        for var in variables:
            for _ in range(order):
                current_expr = sp.diff(current_expr, var)
                
                # Add step for this derivative
                problem.add_step(
                    step=f"Partial derivative with respect to ${var}$: $\\frac{{\\partial}}{{\\partial {var}}} f = {sp.latex(current_expr)}$",
                    explanation=f"Differentiate with respect to ${var}$."
                )
                
                # Simplify if possible
                simplified = sp.simplify(current_expr)
                if simplified != current_expr:
                    problem.add_step(
                        step=f"Simplified: ${sp.latex(simplified)}$",
                        explanation="Simplify the partial derivative expression."
                    )
                    current_expr = simplified
        
        # Final answer
        derivative_symbol = '\\partial' * len(variables) + 'f' + ''.join([f'\\over \\partial {var}^{order}' for var in variables])
        problem.add_step(
            step=f"Final answer: $\\boxed{{{derivative_symbol} = {sp.latex(current_expr)}}}$",
            explanation=f"This is the partial derivative of the function with respect to {', '.join(variables)}."
        )
        
        return problem.to_dict()
        
    except (sp.SympifyError, TypeError) as e:
        return {
            'error': f"Error solving partial derivative: {str(e)}",
            'problem': problem.to_dict()
        }

"""
solver/derivatives.py
Enhanced derivative solver with robust OCR handling
"""

import sympy as sp
import re
from typing import Dict, Optional
from ..parser.problem_parser import CalculusProblem, ProblemType
from ..utils.latex_to_readable import sympy_to_readable
from ..cleaner.clean_equation import OCRCleaner


class DerivativeSolver:
    """Enhanced derivative solver with robust parsing"""
    
    @staticmethod
    def parse_derivative_expression(problem: CalculusProblem) -> Optional[sp.Expr]:
        """
        Parse derivative expression with multiple fallback strategies
        """
        expression = problem.expression
        variable = problem.variable
        x = sp.Symbol(variable)
        
        # First, clean OCR errors
        cleaned_expr, prob_type = OCRCleaner.extract_function_expression(expression)
        if cleaned_expr:
            expression = cleaned_expr
        
        # Strategy 1: Try parse_latex for LaTeX input
        try:
            from sympy.parsing.latex import parse_latex
            if '\\' in expression:
                parsed = parse_latex(expression)
                
                # If parsed to Derivative, extract the expression
                if hasattr(parsed, 'expr'):
                    return parsed.expr
                
                # If it's a function, return it
                if hasattr(parsed, 'function'):
                    return parsed.function
                
                # Check if it's already a valid expression
                if x in parsed.free_symbols or parsed.is_number:
                    return parsed
                    
        except Exception as e:
            print(f"[DEBUG] parse_latex failed: {e}")
        
        # Strategy 2: Extract function from derivative notation
        patterns = [
            # d/dx(f(x)) or \frac{d}{dx}(f(x))
            r'\\frac\s*\{d[^}]*\}\s*\{d[^}]*\}\s*\(?([^)]+)\)?',
            r'd\s*/\s*d[a-zA-Z]\s*\(?([^)]+)\)?',
            # derivative of f(x) = ...
            r'derivative\s+of\s+(?:f\s*\(x\)\s*=\s*)?([^.]+)',
            # find d/dx ...
            r'find\s+d/dx\s+(?:of\s+)?([^.]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, expression, re.IGNORECASE)
            if match:
                func_str = match.group(1).strip()
                try:
                    return DerivativeSolver._parse_function_string(func_str, x)
                except Exception as e:
                    print(f"[DEBUG] Pattern match failed for '{func_str}': {e}")
                    continue
        
        # Strategy 3: Look for f(x) = ... or y = ...
        func_patterns = [
            r'f\s*\(\s*x\s*\)\s*=\s*([^.]+)',
            r'y\s*=\s*([^.]+)',
        ]
        
        for pattern in func_patterns:
            match = re.search(pattern, expression, re.IGNORECASE)
            if match:
                func_str = match.group(1).strip()
                try:
                    return DerivativeSolver._parse_function_string(func_str, x)
                except Exception as e:
                    print(f"[DEBUG] Function pattern failed for '{func_str}': {e}")
                    continue
        
        # Strategy 4: Direct parsing (expression is just the function)
        try:
            # Remove common noise
            cleaned = expression
            cleaned = re.sub(r'find|the|derivative|of', '', cleaned, flags=re.IGNORECASE)
            cleaned = cleaned.strip()
            
            if cleaned:
                return DerivativeSolver._parse_function_string(cleaned, x)
        except Exception as e:
            print(f"[DEBUG] Direct parsing failed: {e}")
        
        return None
    
    @staticmethod
    def _parse_function_string(func_str: str, variable: sp.Symbol) -> sp.Expr:
        """Parse a function string to SymPy expression"""
        
        # Clean the string
        func_str = func_str.strip().rstrip('.,;')
        
        # Try parse_latex first
        try:
            from sympy.parsing.latex import parse_latex
            if '\\' in func_str:
                return parse_latex(func_str)
        except:
            pass
        
        # Apply transformations for sympify
        transformed = DerivativeSolver._transform_for_sympify(func_str)
        
        try:
            return sp.sympify(transformed, evaluate=False)
        except:
            # Last resort: very aggressive cleaning
            cleaned = re.sub(r'[^0-9a-zA-Z+\-*/()^.\s]', '', transformed)
            return sp.sympify(cleaned, evaluate=False)
    
    @staticmethod
    def _transform_for_sympify(expr: str) -> str:
        """Transform expression to sympify-friendly format"""
        
        # Convert \frac{a}{b} to (a)/(b)
        while r'\frac' in expr:
            match = re.search(r'\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}', expr)
            if match:
                num, den = match.group(1), match.group(2)
                expr = expr[:match.start()] + f'(({num})/({den}))' + expr[match.end():]
            else:
                break
        
        # Convert x^{n} to x**(n)
        expr = re.sub(r'\^\s*\{([^{}]*)\}', r'**(\1)', expr)
        expr = re.sub(r'\^([a-zA-Z0-9])', r'**\1', expr)
        
        # Convert \sqrt{x} to sqrt(x)
        expr = re.sub(r'\\sqrt\s*\{([^{}]*)\}', r'sqrt(\1)', expr)
        
        # Trig functions
        trig_funcs = ['sin', 'cos', 'tan', 'sec', 'csc', 'cot', 'arcsin', 'arccos', 'arctan', 'sinh', 'cosh', 'tanh']
        for func in trig_funcs:
            expr = re.sub(rf'\\{func}\s*\{{([^{{}}]*)\}}', rf'{func}(\1)', expr)
            expr = re.sub(rf'\\{func}\s*\(', rf'{func}(', expr)
        
        # Log and exponential
        expr = re.sub(r'\\ln\s*\{([^{}]*)\}', r'log(\1)', expr)
        expr = re.sub(r'\\log\s*\{([^{}]*)\}', r'log(\1, 10)', expr)
        expr = re.sub(r'\\exp\s*\{([^{}]*)\}', r'exp(\1)', expr)
        expr = re.sub(r'e\s*\*\*\s*\(([^()]*)\)', r'exp(\1)', expr)
        
        # Remove remaining backslashes
        expr = re.sub(r'\\([a-zA-Z]+)', r'\1', expr)
        
        # Fix multiplication (3x -> 3*x)
        expr = re.sub(r'(\d)([a-zA-Z])', r'\1*\2', expr)
        
        return expr


def solve_derivative(problem: CalculusProblem) -> Dict:
    """
    Solve a derivative problem with robust error handling
    """
    if problem.problem_type != ProblemType.DERIVATIVE:
        raise ValueError("Not a derivative problem")
    
    x = sp.Symbol(problem.variable)
    
    try:
        # Parse the expression
        expr = DerivativeSolver.parse_derivative_expression(problem)
        
        if expr is None:
            return {
                'error': f"Could not parse the derivative expression: {problem.expression}",
                'problem': problem.to_dict(),
                'suggestion': "Please check the format. Expected: 'f(x) = ...', 'y = ...', or 'd/dx(...)'",
            }
        
        # Ensure expression contains the variable (unless it's a constant)
        if x not in expr.free_symbols:
            # Expression might be a constant
            if expr.is_number:
                problem.add_step(
                    step=f"Step 1: Identify the function\nf({problem.variable}) = {sympy_to_readable(expr)}",
                    explanation="This is a constant function."
                )
                problem.add_step(
                    step=f"Step 2: Derivative of a constant\nd/d{problem.variable} (constant) = 0",
                    explanation="The derivative of any constant is zero."
                )
                problem.add_step(
                    step="Final Answer: 0",
                    explanation="The derivative is zero."
                )
                return problem.to_dict()
        
        # Calculate derivative
        derivative = sp.diff(expr, x)
        
        # Generate step-by-step solution
        expr_readable = sympy_to_readable(expr)
        derivative_readable = sympy_to_readable(derivative)
        
        # Step 1: Identify the function
        problem.add_step(
            step=f"Step 1: Identify the function\nf({problem.variable}) = {expr_readable}",
            explanation="We start with the given function that needs to be differentiated."
        )
        
        step_num = 2
        
        # Step 2: Identify applicable rules
        rules_used = []
        
        if expr.is_Add:
            rules_used.append("sum rule")
        
        if expr.is_Mul and len(expr.args) > 1:
            non_const_factors = [arg for arg in expr.args if not arg.is_number]
            if len(non_const_factors) > 1:
                rules_used.append("product rule")
        
        if expr.is_Pow and expr.base == x:
            rules_used.append("power rule")
        
        if any(isinstance(expr, func_type) for func_type in [sp.sin, sp.cos, sp.tan, sp.exp, sp.log]):
            rules_used.append("chain rule")
        
        if expr.has(sp.sin, sp.cos, sp.tan, sp.sec, sp.csc, sp.cot):
            rules_used.append("trigonometric rules")
        
        if rules_used:
            problem.add_step(
                step=f"Step {step_num}: Identify differentiation rules\nWe will use: {', '.join(rules_used)}",
                explanation="These are the calculus rules needed for this derivative."
            )
            step_num += 1
        
        # Step 3: Show the differentiation
        problem.add_step(
            step=f"Step {step_num}: Apply differentiation\nd/d{problem.variable} ({expr_readable}) = {derivative_readable}",
            explanation=f"We differentiate the function with respect to {problem.variable}."
        )
        step_num += 1
        
        # Step 4: Simplify if needed
        simplified = sp.simplify(derivative)
        if simplified != derivative:
            simplified_readable = sympy_to_readable(simplified)
            problem.add_step(
                step=f"Step {step_num}: Simplify\n{derivative_readable} = {simplified_readable}",
                explanation="We simplify the result by combining like terms."
            )
            derivative_readable = simplified_readable
            step_num += 1
        
        # Final answer
        problem.add_step(
            step=f"Final Answer: {derivative_readable}",
            explanation="This is the derivative of the given function."
        )
        
        return problem.to_dict()
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {
            'error': f"Error solving derivative: {str(e)}",
            'problem': problem.to_dict(),
            'debug_info': {
                'expression': problem.expression,
                'variable': problem.variable,
            }
        }


def solve_higher_order_derivative(expr_str: str, order: int, variable: str = 'x') -> Dict:
    """
    Solve higher order derivatives.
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
            step=f"Original function: {sp.latex(expr)}",
            explanation="Start with the original function."
        )
        
        # Calculate derivatives up to the specified order
        current_expr = expr
        for i in range(1, order + 1):
            current_expr = sp.diff(current_expr, x)
            
            # Add step for this derivative
            ordinal = 'st' if i == 1 else 'nd' if i == 2 else 'rd' if i == 3 else 'th'
            problem.add_step(
                step=f"{i}{ordinal} derivative: {sp.latex(current_expr)}",
                explanation=f"Differentiate with respect to {variable}."
            )
            
            # Simplify if possible
            simplified = sp.simplify(current_expr)
            if simplified != current_expr:
                problem.add_step(
                    step=f"Simplified {i}{ordinal} derivative: {sp.latex(simplified)}",
                    explanation="Simplify the derivative expression."
                )
                current_expr = simplified
        
        # Final answer
        problem.add_step(
            step=f"{order}th order derivative: {sp.latex(current_expr)}",
            explanation=f"This is the {order}th order derivative of the given function."
        )
        
        return problem.to_dict()
        
    except (sp.SympifyError, TypeError) as e:
        return {
            'error': f"Error solving {order}th order derivative: {str(e)}",
            'problem': problem.to_dict()
        }

def solve_partial_derivative(problem: CalculusProblem) -> Dict:
    """
    Solve a partial derivative problem.
    """
    if problem.problem_type != ProblemType.DERIVATIVE:
        raise ValueError("Not a derivative problem")

    try:
        var = sp.Symbol(problem.variable)

        # Parse expression using existing robust logic
        expr = DerivativeSolver.parse_derivative_expression(problem)

        if expr is None:
            return {
                'error': f"Could not parse expression for partial derivative: {problem.expression}",
                'problem': problem.to_dict(),
            }

        # Compute partial derivative
        derivative = sp.diff(expr, var)

        expr_readable = sympy_to_readable(expr)
        derivative_readable = sympy_to_readable(derivative)

        problem.add_step(
            step=f"Step 1: Given function\nf = {expr_readable}",
            explanation="Identify the multivariable function."
        )

        problem.add_step(
            step=f"Step 2: Partial differentiation\n∂/∂{problem.variable} (f)",
            explanation=f"Differentiate with respect to {problem.variable}, treating other variables as constants."
        )

        problem.add_step(
            step=f"Final Answer: {derivative_readable}",
            explanation="This is the partial derivative."
        )

        return problem.to_dict()

    except Exception as e:
        return {
            'error': f"Error solving partial derivative: {str(e)}",
            'problem': problem.to_dict(),
        }

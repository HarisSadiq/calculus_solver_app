"""
Utility functions to convert LaTeX mathematical expressions to human-readable format.
"""
import re
import sympy as sp

# Superscript mapping for powers
SUPERSCRIPT_MAP = {
    '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵',
    '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹',
    '+': '⁺', '-': '⁻', '=': '⁼', '(': '⁽', ')': '⁾',
}


def latex_to_readable(latex_expr: str) -> str:
    """
    Convert LaTeX mathematical expression to human-readable format.
    
    Args:
        latex_expr: LaTeX expression string
        
    Returns:
        Human-readable string representation
    """
    if not latex_expr:
        return ""
    
    # Remove LaTeX math delimiters
    text = latex_expr.replace('$', '').replace('\\boxed{', '').replace('}', '')
    
    # Convert common LaTeX commands to readable format
    replacements = {
        r'\\int\s*': '∫',
        r'\\frac\s*\{([^}]+)\}\s*\{([^}]+)\}': r'(\1)/(\2)',
        r'\\cdot': '·',
        r'\\times': '×',
        r'\\div': '÷',
        r'\\pm': '±',
        r'\\infty': '∞',
        r'\\partial': '∂',
        r'\\sum': 'Σ',
        r'\\prod': 'Π',
        r'\\sqrt\s*\{([^}]+)\}': r'√(\1)',
        r'\\lim': 'lim',
        r'\\to': '→',
        r'\\left\s*([\[\]()|.{}])': r'\1',
        r'\\right\s*([\[\]()|.{}])': r'\1',
        r'\\,|\\:|\\;|\\!|\\ ': ' ',
        r'\s+': ' ',  # Normalize whitespace
    }
    
    for pattern, replacement in replacements.items():
        text = re.sub(pattern, replacement, text)
    
    # Convert exponents: x^{2} -> x² or x^2 -> x²
    def convert_exponent(match):
        exp = match.group(1) if match.group(1) else match.group(2)
        # Convert common exponents to superscript Unicode
        superscript_map = {
            '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
            '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹',
            '+': '⁺', '-': '⁻', '=': '⁼', '(': '⁽', ')': '⁾',
        }
        if exp in superscript_map:
            return superscript_map[exp]
        elif len(exp) == 1 and exp.isdigit():
            return superscript_map.get(exp, f'^{exp}')
        else:
            return f'^{exp}'
    
    text = re.sub(r'\^\s*\{([^}]+)\}|\^\s*([0-9a-zA-Z])', convert_exponent, text)
    
    # Convert subscripts: x_{n} -> xₙ
    def convert_subscript(match):
        sub = match.group(1) if match.group(1) else match.group(2)
        subscript_map = {
            '0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄',
            '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉',
            '+': '₊', '-': '₋', '=': '₌', '(': '₍', ')': '₎',
        }
        if sub in subscript_map:
            return subscript_map[sub]
        elif len(sub) == 1 and sub.isdigit():
            return subscript_map.get(sub, f'_{sub}')
        else:
            return f'_{sub}'
    
    text = re.sub(r'_\s*\{([^}]+)\}|_\s*([0-9a-zA-Z])', convert_subscript, text)
    
    # Clean up extra spaces
    text = ' '.join(text.split())
    
    return text.strip()


def sympy_to_readable(expr: sp.Expr) -> str:
    """
    Convert SymPy expression to human-readable format (compact, single-line).
    
    Args:
        expr: SymPy expression
        
    Returns:
        Human-readable string representation (compact format)
    """
    try:
        # Handle fractions specially
        if expr.is_Rational:
            num = expr.p
            den = expr.q
            if den == 1:
                return str(num)
            return f"{num}/{den}"
        
        # Handle multiplication - organize parts for better readability
        if expr.is_Mul:
            # Separate into: numbers, symbols, powers, functions
            numbers = []
            symbols = []
            powers = []
            functions = []
            others = []
            
            for arg in expr.args:
                if arg.is_Rational:
                    numbers.append(arg)
                elif arg.is_Symbol:
                    symbols.append(str(arg))
                elif arg.is_Pow:
                    powers.append(arg)
                elif arg.is_Function and arg.func == sp.exp:
                    functions.append(arg)
                else:
                    others.append(arg)
            
            # Build readable string - format: coefficient·functions·symbols·powers / denominator
            numerator_parts = []
            denominator = None
            
            # Process numbers - separate numerator and denominator
            if numbers:
                total_num = 1
                for num in numbers:
                    total_num *= num
                if total_num.q != 1:
                    denominator = total_num.q
                    if total_num.p != 1:
                        numerator_parts.append(str(total_num.p))
                elif total_num.p != 1:
                    numerator_parts.append(str(total_num.p))
            
            # Add functions (like e²)
            for func in functions:
                if len(func.args) == 1:
                    exp_val = func.args[0]
                    if exp_val == 1:
                        numerator_parts.append('e')
                    elif exp_val == 2:
                        numerator_parts.append('e²')
                    elif isinstance(exp_val, sp.Integer):
                        exp_str = str(exp_val)
                        if exp_str in SUPERSCRIPT_MAP:
                            numerator_parts.append(f'e{SUPERSCRIPT_MAP[exp_str]}')
                        else:
                            numerator_parts.append(f'e^{exp_str}')
                    else:
                        exp_readable = sympy_to_readable(exp_val)
                        numerator_parts.append(f'e^{exp_readable}')
            
            # Add symbols
            numerator_parts.extend(symbols)
            
            # Add powers
            for power in powers:
                base = sympy_to_readable(power.base)
                exp_str = str(power.exp)
                if exp_str in SUPERSCRIPT_MAP:
                    numerator_parts.append(f"{base}{SUPERSCRIPT_MAP[exp_str]}")
                else:
                    exp_readable = sympy_to_readable(power.exp)
                    numerator_parts.append(f"{base}^{exp_readable}")
            
            # Add others
            for other in others:
                numerator_parts.append(sympy_to_readable(other))
            
            # Combine numerator (no dots, just concatenate)
            numerator = ''.join(numerator_parts) if numerator_parts else '1'
            
            # Format result
            if denominator:
                return f"{numerator}/{denominator}"
            else:
                return numerator
        
        # Handle powers
        if expr.is_Pow:
            base = sympy_to_readable(expr.base)
            exp = sympy_to_readable(expr.exp)
            if exp in SUPERSCRIPT_MAP:
                return f"{base}{SUPERSCRIPT_MAP[exp]}"
            else:
                return f"{base}^{exp}"
        
        # Handle addition
        if expr.is_Add:
            parts = [sympy_to_readable(arg) for arg in expr.args]
            return ' + '.join(parts)
        
        # Handle symbols
        if expr.is_Symbol:
            return str(expr)
        
        # Handle numbers
        if expr.is_Number:
            if expr == sp.E:
                return 'e'
            elif expr == sp.pi:
                return 'π'
            elif expr == sp.oo:
                return '∞'
            elif expr == -sp.oo:
                return '-∞'
            else:
                return str(expr)
        
        # Fallback: use string representation and clean
        expr_str = str(expr)
        # Replace ** with ^
        expr_str = expr_str.replace('**', '^')
        # Replace * with · (but be careful with spaces)
        expr_str = re.sub(r'(\w)\s*\*\s*(\w)', r'\1·\2', expr_str)
        # Handle exp(2) -> e²
        expr_str = re.sub(r'exp\(2\)', 'e²', expr_str)
        expr_str = re.sub(r'exp\((\d+)\)', lambda m: f'e{SUPERSCRIPT_MAP.get(m.group(1), m.group(1))}', expr_str)
        # Remove extra whitespace
        expr_str = ' '.join(expr_str.split())
        return expr_str
        
    except Exception:
        # Last resort: simple string conversion
        return str(expr).replace('**', '^').replace('*', '·')


def format_step_with_readable(step_text: str, expr: sp.Expr = None) -> str:
    """
    Format a step description with readable math instead of LaTeX.
    
    Args:
        step_text: Step text that may contain LaTeX
        expr: Optional SymPy expression to convert
        
    Returns:
        Formatted step with readable math
    """
    # If we have a SymPy expression, convert it to readable format
    if expr is not None:
        readable_expr = sympy_to_readable(expr)
        # Replace LaTeX math in step_text with readable version
        step_text = re.sub(r'\$[^$]+\$', readable_expr, step_text)
    
    # Convert any remaining LaTeX in the step text
    step_text = latex_to_readable(step_text)
    
    return step_text


def create_readable_integral_step(integrand: sp.Expr, variable: str, result: sp.Expr = None, 
                                  bounds: tuple = None) -> str:
    """
    Create a human-readable step for an integral.
    
    Args:
        integrand: The function being integrated
        variable: Variable of integration
        result: Optional result of integration
        bounds: Optional tuple (lower, upper) for definite integrals
        
    Returns:
        Human-readable step description
    """
    integrand_readable = sympy_to_readable(integrand)
    
    if bounds and bounds[0] is not None and bounds[1] is not None:
        # Definite integral
        lower = str(bounds[0])
        upper = str(bounds[1])
        if result is not None:
            result_readable = sympy_to_readable(result)
            return f"∫ from {lower} to {upper} of ({integrand_readable}) d{variable} = {result_readable}"
        else:
            return f"∫ from {lower} to {upper} of ({integrand_readable}) d{variable}"
    else:
        # Indefinite integral
        if result is not None:
            result_readable = sympy_to_readable(result)
            return f"∫ ({integrand_readable}) d{variable} = {result_readable} + C"
        else:
            return f"∫ ({integrand_readable}) d{variable}"


def create_readable_derivative_step(func: sp.Expr, variable: str, result: sp.Expr = None) -> str:
    """
    Create a human-readable step for a derivative.
    
    Args:
        func: The function being differentiated
        variable: Variable of differentiation
        result: Optional result of differentiation
        
    Returns:
        Human-readable step description
    """
    func_readable = sympy_to_readable(func)
    
    if result is not None:
        result_readable = sympy_to_readable(result)
        return f"d/d{variable} ({func_readable}) = {result_readable}"
    else:
        return f"d/d{variable} ({func_readable})"


def create_readable_limit_step(func: sp.Expr, variable: str, point: str, result: sp.Expr = None) -> str:
    """
    Create a human-readable step for a limit.
    
    Args:
        func: The function
        variable: Variable approaching the limit point
        point: The limit point (can be number, '∞', '-∞')
        result: Optional result of the limit
        
    Returns:
        Human-readable step description
    """
    func_readable = sympy_to_readable(func)
    
    # Format the point
    if point == 'oo' or point == '∞' or str(point).lower() in ['inf', 'infinity']:
        point_str = '∞'
    elif point == '-oo' or point == '-∞' or str(point).lower() in ['-inf', '-infinity']:
        point_str = '-∞'
    else:
        point_str = str(point)
    
    if result is not None:
        result_readable = sympy_to_readable(result)
        return f"lim({variable} → {point_str}) ({func_readable}) = {result_readable}"
    else:
        return f"lim({variable} → {point_str}) ({func_readable})"

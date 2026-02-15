import re
import sympy as sp
from typing import Dict, List, Tuple, Optional, Union

class MathNormalizer:
    """
    A utility class for normalizing mathematical expressions.
    """
    
    @staticmethod
    def normalize_expression(expr: str) -> str:
        """
        Normalize a mathematical expression string to a standard form.
        
        Args:
            expr: The expression to normalize
            
        Returns:
            str: The normalized expression
        """
        if not expr:
            return ""
        
        # Remove extra whitespace
        expr = ' '.join(expr.split())
        
        # Replace common alternative representations
        replacements = {
            r'\s*\*\*\s*': '^',  # Convert ** to ^
            r'\s*\^\s*': '^',     # Normalize ^ spacing
            r'\s*\*\s*': '*',     # Normalize * spacing
            r'\s*\/\s*': '/',     # Normalize / spacing
            r'\s*\+\s*': '+',     # Normalize + spacing
            r'\s*\-\s*': '-',     # Normalize - spacing
            r'\s*=\s*': '=',       # Normalize = spacing
            r'\s*<\s*': '<',       # Normalize < spacing
            r'\s*>\s*': '>',       # Normalize > spacing
            r'\s*<\s*=\s*': '<=', # Normalize <= spacing
            r'\s*>\s*=\s*': '>=', # Normalize >= spacing
            r'\s*!\s*=\s*': '!=', # Normalize != spacing
            r'\s*=\s*=\s*': '==', # Normalize == spacing
            r'\\cdot': '*',        # Convert \cdot to *
            r'\\times': '*',       # Convert \times to *
            r'\\div': '/',         # Convert \div to /
            r'\\left\s*\(': '(',  # Remove \left(
            r'\\right\s*\)': ')', # Remove \right)
            r'\\left\s*\[': '[',  # Remove \left[
            r'\\right\s*\]': ']', # Remove \right]
            r'\\left\\\{': '{',  # Remove \left\{
            r'\\right\\\}': '}', # Remove \right\}
            r'\\left\s*\|': '|',  # Remove \left|
            r'\\right\s*\|': '|', # Remove \right|
            r'\\,|\\:|\\;|\\!|\\ ': ' ',  # Remove spacing commands
        }
        
        for pattern, repl in replacements.items():
            expr = re.sub(pattern, repl, expr)
        
        # Handle fractions
        expr = MathNormalizer._normalize_fractions(expr)
        
        # Handle exponents and subscripts
        expr = MathNormalizer._normalize_exponents(expr)
        
        # Handle functions
        expr = MathNormalizer._normalize_functions(expr)
        
        # Handle Greek letters
        expr = MathNormalizer._normalize_greek(expr)
        
        # Handle special constants
        expr = MathNormalizer._normalize_constants(expr)
        
        # Final cleanup
        expr = expr.replace(' ', '')  # Remove all spaces
        
        return expr
    
    @staticmethod
    def _normalize_fractions(expr: str) -> str:
        """Normalize fraction expressions."""
        # Convert \frac{a}{b} to (a)/(b)
        def replace_frac(match):
            num = match.group(1).strip()
            denom = match.group(2).strip()
            return f'({num})/({denom})'
        
        # Handle nested fractions
        while '\\frac' in expr:
            expr = re.sub(r'\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}', replace_frac, expr)
        
        return expr
    
    @staticmethod
    def _normalize_exponents(expr: str) -> str:
        """Normalize exponent and subscript expressions."""
        # Handle exponents with multiple characters: x^{abc} -> x^(abc)
        expr = re.sub(r'\^\s*\{([^}]*)\}', r'^(\1)', expr)
        
        # Handle subscripts with multiple characters: x_{abc} -> x_abc
        expr = re.sub(r'_\s*\{([^}]*)\}', r'_\1', expr)
        
        # Handle exponents with single character: x^2 -> x^2 (no change)
        # This is already in the desired format
        
        return expr
    
    @staticmethod
    def _normalize_functions(expr: str) -> str:
        """Normalize function calls."""
        # Standardize common functions
        func_map = {
            'sin': 'sin', 'cos': 'cos', 'tan': 'tan',
            'csc': 'csc', 'sec': 'sec', 'cot': 'cot',
            'arcsin': 'asin', 'arccos': 'acos', 'arctan': 'atan',
            'sinh': 'sinh', 'cosh': 'cosh', 'tanh': 'tanh',
            'ln': 'log', 'log10': 'log10', 'log2': 'log2',
            'sqrt': 'sqrt', 'cbrt': 'cbrt',
            'exp': 'exp',
        }
        
        # Replace function names
        for old, new in func_map.items():
            # Match function names followed by an optional * and an optional space
            expr = re.sub(fr'\\{old}\s*\*?\s*\\?left\s*\\([()])', f'{new}\\1', expr)
            expr = re.sub(fr'\\{old}(?![a-zA-Z])', new, expr)
        
        # Handle function arguments
        def process_func_args(match):
            func = match.group(1)
            args = match.group(2)
            return f'{func}({args})'
        
        # Match function calls with arguments in braces
        expr = re.sub(r'([a-zA-Z]+)\s*\\left\(([^)]*)\\right\)', process_func_args, expr)
        
        return expr
    
    @staticmethod
    def _normalize_greek(expr: str) -> str:
        """Normalize Greek letters."""
        greek_map = {
            'alpha': 'alpha', 'beta': 'beta', 'gamma': 'gamma',
            'delta': 'delta', 'epsilon': 'epsilon', 'zeta': 'zeta',
            'eta': 'eta', 'theta': 'theta', 'iota': 'iota',
            'kappa': 'kappa', 'lambda': 'lambda', 'mu': 'mu',
            'nu': 'nu', 'xi': 'xi', 'pi': 'pi',
            'rho': 'rho', 'sigma': 'sigma', 'tau': 'tau',
            'upsilon': 'upsilon', 'phi': 'phi', 'chi': 'chi',
            'psi': 'psi', 'omega': 'omega',
            'Gamma': 'Gamma', 'Delta': 'Delta', 'Theta': 'Theta',
            'Lambda': 'Lambda', 'Xi': 'Xi', 'Pi': 'Pi',
            'Sigma': 'Sigma', 'Upsilon': 'Upsilon', 'Phi': 'Phi',
            'Psi': 'Psi', 'Omega': 'Omega',
        }
        
        # Replace Greek letters
        for greek, name in greek_map.items():
            expr = re.sub(fr'\\{greek}(?![a-zA-Z])', name, expr)
        
        return expr
    
    @staticmethod
    def _normalize_constants(expr: str) -> str:
        """Normalize mathematical constants."""
        const_map = {
            'pi': 'pi', 'e': 'E', 'i': 'I', 'inf': 'oo', 'infty': 'oo',
            'infinity': 'oo', 'j': 'I',  # 'j' is sometimes used for imaginary unit
        }
        
        # Replace constants
        for old, new in const_map.items():
            # Match whole words or after backslash
            expr = re.sub(fr'(?<![a-zA-Z])\\{old}(?![a-zA-Z])', new, expr)
            expr = re.sub(fr'(?<![a-zA-Z\\]){old}(?![a-zA-Z])', new, expr)
        
        return expr
    
    @staticmethod
    def latex_to_sympy(latex_expr: str, variable: str = 'x') -> sp.Expr:
        """
        Convert LaTeX expression to SymPy expression.
        Tries multiple methods to handle various LaTeX formats.
        
        Args:
            latex_expr: LaTeX expression string
            variable: Default variable name if needed
            
        Returns:
            sp.Expr: The SymPy expression
        """
        if not latex_expr:
            raise ValueError("Empty expression")
        
        # Method 1: Try SymPy's parse_latex if available
        try:
            # Check if sympy.parsing.latex is available (requires antlr4-python3-runtime)
            from sympy.parsing.latex import parse_latex
            return parse_latex(latex_expr)
        except ImportError:
            pass  # parse_latex not available, try other methods
        except Exception:
            pass  # parse_latex failed, try other methods
        
        # Method 2: Try to extract and convert LaTeX to SymPy-compatible format
        try:
            # Convert common LaTeX to Python/SymPy syntax
            converted = MathNormalizer._latex_to_python_syntax(latex_expr)
            return sp.sympify(converted, evaluate=False)
        except (sp.SympifyError, TypeError):
            pass
        
        # Method 3: Use MathNormalizer's normalize and convert
        try:
            normalized = MathNormalizer.normalize_expression(latex_expr)
            return sp.sympify(normalized, evaluate=False)
        except (sp.SympifyError, TypeError):
            pass
        
        # Method 4: Fallback - try direct sympify (might work for simple cases)
        try:
            return sp.sympify(latex_expr, evaluate=False)
        except (sp.SympifyError, TypeError) as e:
            raise ValueError(f"Could not parse LaTeX expression: {latex_expr}. Error: {str(e)}")
    
    @staticmethod
    def _latex_to_python_syntax(latex_expr: str) -> str:
        """
        Convert LaTeX syntax to Python/SymPy-compatible syntax.
        This is a helper for latex_to_sympy.
        """
        converted = latex_expr
        
        # Convert fractions: \frac{a}{b} -> (a)/(b)
        def replace_frac(match):
            num = match.group(1).strip()
            denom = match.group(2).strip()
            return f'({num})/({denom})'
        
        # Handle nested fractions
        while '\\frac' in converted:
            converted = re.sub(r'\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}', replace_frac, converted)
        
        # Convert exponents: x^{n} -> x**n or x^n
        converted = re.sub(r'\^\s*\{([^}]+)\}', r'**(\1)', converted)
        converted = re.sub(r'\^\s*([a-zA-Z0-9])', r'**\1', converted)
        
        # Convert subscripts (usually just variable names, so we can ignore for now)
        converted = re.sub(r'_\s*\{([^}]+)\}', r'_\1', converted)
        
        # Convert common functions
        func_map = {
            'sin': 'sin', 'cos': 'cos', 'tan': 'tan',
            'ln': 'log', 'log': 'log',
            'sqrt': 'sqrt', 'exp': 'exp',
        }
        
        for latex_func, sympy_func in func_map.items():
            converted = re.sub(fr'\\{latex_func}(?![a-zA-Z])', sympy_func, converted)
        
        # Convert infinity
        converted = re.sub(r'\\infty|inf', 'oo', converted, flags=re.IGNORECASE)
        
        # Convert Greek letters to names (SymPy recognizes them)
        greek_map = {
            'alpha': 'alpha', 'beta': 'beta', 'gamma': 'gamma',
            'delta': 'delta', 'theta': 'theta', 'pi': 'pi',
            'lambda': 'lambda', 'mu': 'mu', 'sigma': 'sigma',
        }
        
        for greek, name in greek_map.items():
            converted = re.sub(fr'\\{greek}(?![a-zA-Z])', name, converted)
        
        # Insert multiplication where needed: 2x -> 2*x
        converted = re.sub(r'(?<=[0-9a-zA-Z)])(?=[a-zA-Z(])', '*', converted)
        
        return converted
    
    @staticmethod
    def to_sympy(expr: str) -> sp.Expr:
        """
        Convert a normalized expression string to a SymPy expression.
        This method attempts to handle both LaTeX and plain math expressions.
        
        Args:
            expr: The expression string (can be LaTeX or plain math)
            
        Returns:
            sp.Expr: The SymPy expression
        """
        if not expr:
            raise ValueError("Empty expression")
        
        # Handle special cases
        expr_lower = expr.lower().strip()
        if expr_lower in ['inf', '+inf', 'infty', '+infty', 'oo']:
            return sp.oo
        elif expr_lower in ['-inf', '-infty', '-oo']:
            return -sp.oo
        
        # Check if it looks like LaTeX (contains \ commands)
        if '\\' in expr:
            try:
                return MathNormalizer.latex_to_sympy(expr)
            except ValueError:
                pass  # Fall through to other methods
        
        # Try direct normalization and parsing
        try:
            normalized = MathNormalizer.normalize_expression(expr)
            return sp.sympify(normalized, evaluate=False)
        except (sp.SympifyError, TypeError):
            pass
        
        # Try direct sympify
        try:
            # Insert '*' between number/letter and next letter or '('
            normalized = re.sub(r'(?<=[0-9a-zA-Z)])(?=[a-zA-Z(])', '*', expr)
            return sp.sympify(normalized, evaluate=False)
        except (sp.SympifyError, TypeError) as e:
            raise ValueError(f"Could not parse expression: {expr}. Error: {str(e)}")
    
    @staticmethod
    def to_latex(expr: Union[str, sp.Expr]) -> str:
        """
        Convert an expression to LaTeX format.
        
        Args:
            expr: The expression (as string or SymPy expression)
            
        Returns:
            str: The LaTeX representation
        """
        if isinstance(expr, str):
            try:
                expr = MathNormalizer.to_sympy(expr)
            except (sp.SympifyError, TypeError):
                # If we can't parse it, return the original string
                return expr
        
        if isinstance(expr, sp.Expr):
            return sp.latex(expr)
        else:
            return str(expr)
    
    @staticmethod
    def is_equivalent(expr1: str, expr2: str) -> bool:
        """
        Check if two expressions are mathematically equivalent.
        
        Args:
            expr1: First expression
            expr2: Second expression
            
        Returns:
            bool: True if the expressions are equivalent, False otherwise
        """
        try:
            # Normalize both expressions
            norm1 = MathNormalizer.normalize_expression(expr1)
            norm2 = MathNormalizer.normalize_expression(expr2)
            
            # Convert to SymPy expressions
            sympy1 = MathNormalizer.to_sympy(norm1)
            sympy2 = MathNormalizer.to_sympy(norm2)
            
            # Check if they're equal
            return sympy1.equals(sympy2)
            
        except (sp.SympifyError, TypeError):
            # If we can't parse one of the expressions, do a string comparison
            return norm1 == norm2

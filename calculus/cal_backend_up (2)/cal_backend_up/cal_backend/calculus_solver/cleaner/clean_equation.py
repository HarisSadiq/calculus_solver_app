"""
cleaner/clean_equation.py
OCR cleaning and preprocessing for calculus expressions
"""

import re
from typing import Tuple, Optional


class OCRCleaner:
    """Clean and normalize OCR output for calculus expressions"""
    
    # Common OCR misreads for derivative problems
    DERIVATIVE_OCR_FIXES = {
        r'fipd\s*=\s*d\s*\|\s*d\s*x': 'find d/dx',
        r'f\s*i\s*[Il1]\s*p\s*[rR]': 'find',
        r'fIiPR': 'find',
        r'[Ff]\s*[Il1]\s*[Nn]\s*[Dd]': 'find',
        r'deriVatiVe': 'derivative',
        r'the\s+deriVatiVe': 'the derivative',
        r'd\s*y\s*\(\s*d_?x': 'dy/dx',
        r'dy\s+d_?x': 'dy/dx',
        r'\\mathrm\s*\{\s*~?the~?derivative~?of~?\s*\}': 'derivative of',
        r'\\mathrm\s*\{\s*~?find~?\s*\}': 'find',
    }
    
    # Garbage patterns to remove
    NOISE_PATTERNS = [
        r'\\sim\s*\\?cdots\s*\\?leftrightarrow.*?\)',
        r'\\begin\{array\}.*?\\end\{array\}',
        r'beginarrayl.*?',
        r'\\?psi\s*\\?cdot\s*\\?vec',
        r'\\vec\{[^}]*\}',
        r'Eq\s*\([^)]*\)',
        r'isSubs\s*\([^)]*\)',
        r'coDerivative\s*\([^)]*\)',
        r'Derivative\s*\([^)]*\)',
        r'_xi_\d+',
    ]
    
    @staticmethod
    def clean_ocr_text(text: str) -> str:
        """Clean OCR errors from text"""
        if not text:
            return ""
        
        cleaned = str(text).strip()
        
        # Remove dollar signs
        cleaned = re.sub(r'\$+', '', cleaned)
        
        # Fix derivative OCR errors
        for pattern, replacement in OCRCleaner.DERIVATIVE_OCR_FIXES.items():
            cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)
        
        # Remove noise patterns
        for pattern in OCRCleaner.NOISE_PATTERNS:
            cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
        
        # Fix common LaTeX issues
        cleaned = re.sub(r'\\underline\{([^}]*)\}', r'\1', cleaned)
        cleaned = re.sub(r'\\mathsf\{([^}]*)\}', r'\1', cleaned)
        
        # Fix spaced out function names (OCR error)
        spaced_fixes = {
            r's\s+i\s+n': 'sin',
            r'c\s+o\s+s': 'cos',
            r't\s+a\s+n': 'tan',
            r'l\s+n': 'ln',
            r'l\s+o\s+g': 'log',
            r'e\s+x\s+p': 'exp',
            r'l\s+i\s+m': 'lim',  # Fix "l i m" -> "lim" for limits
        }
        
        for pattern, replacement in spaced_fixes.items():
            cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)
        
        # Fix "lim" without backslash to "\lim" for LaTeX (only if it looks like a limit)
        if re.search(r'\blim\s*_', cleaned, re.IGNORECASE):
            cleaned = re.sub(r'(?<!\\)\blim\b', r'\\lim', cleaned, flags=re.IGNORECASE)
        
        # Normalize whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        return cleaned
    
    @staticmethod
    def extract_function_expression(latex_str: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Extract the actual mathematical expression from LaTeX.
        Returns: (expression, problem_type)
        """
        if not latex_str:
            return None, None
        
        # Clean OCR errors first
        cleaned = OCRCleaner.clean_ocr_text(latex_str)
        
        # Pattern priority: most specific to least specific
        patterns = [
            # Derivative patterns
            (r'derivative\s+of\s+f?\s*\(?\s*x?\s*\)?\s*=\s*([^.]+)', 'derivative'),
            (r'derivative\s+of\s+([^.]+)', 'derivative'),
            (r'find\s+d/dx\s*\(?([^)]+)\)?', 'derivative'),
            (r'\\frac\s*\{d[^}]*\}\s*\{dx\}\s*\(?([^)]+)\)?', 'derivative'),
            (r'f\s*\'\s*\(x\)\s*(?:for|if|when|where)?\s*f\s*\(x\)\s*=\s*([^.]+)', 'derivative'),
            (r'find\s+dy/dx\s*(?:for|of|when)?\s*y\s*=\s*([^.]+)', 'derivative'),
            
            # Function definitions
            (r'f\s*\(\s*x\s*\)\s*=\s*([^.]+)', 'function'),
            (r'y\s*=\s*([^.]+)', 'function'),
            
            # Integral patterns
            (r'\\int\s*([^.]+)', 'integral'),
            (r'integral\s+of\s+([^.]+)', 'integral'),
            
            # Limit patterns
            (r'\\lim\s*_?\s*\{?[^}]*\}?\s*([^.]+)', 'limit'),
            (r'limit\s+(?:as\s+x\s+approaches\s+\d+\s+)?of\s+([^.]+)', 'limit'),
        ]
        
        for pattern, prob_type in patterns:
            match = re.search(pattern, cleaned, re.IGNORECASE)
            if match:
                expr = match.group(1).strip()
                # Clean up the extracted expression
                expr = expr.rstrip('.,;')
                return expr, prob_type
        
        # If no pattern matches, try to extract anything after common keywords
        keywords = ['find', 'calculate', 'evaluate', 'compute', 'solve', 'determine']
        for keyword in keywords:
            pattern = rf'{keyword}\s+(?:the\s+)?(?:derivative|integral|limit)?\s*(?:of\s+)?(.+?)(?:\.|$)'
            match = re.search(pattern, cleaned, re.IGNORECASE)
            if match:
                return match.group(1).strip(), None
        
        return cleaned, None


def clean_equation(latex_str: str) -> str:
    """
    Main function to clean equation (backwards compatible with your existing code)
    """
    if not latex_str:
        return ""

    cleaned = str(latex_str).strip()

    # Remove LaTeX math delimiters
    cleaned = re.sub(r'\$\$?', '', cleaned)

    # Remove text wrappers
    cleaned = re.sub(r'\\text\s*\{([^}]*)\}', r'\1', cleaned)
    cleaned = re.sub(r'\\mathrm\s*\{([^}]*)\}', r'\1', cleaned)
    cleaned = re.sub(r'\\mathit\s*\{([^}]*)\}', r'\1', cleaned)
    cleaned = re.sub(r'\\mathbf\s*\{([^}]*)\}', r'\1', cleaned)

    # Remove spacing commands
    cleaned = re.sub(r'\\,|\\:|\\;|\\!|\\ |\\quad|\\qquad', ' ', cleaned)

    # Fix integral variants
    integral_variants = [
        r'\\intop', r'\\bigint', r'\\Bigint',
        r'\\biggint', r'\\Biggint', r'\\bigcap'
    ]
    for variant in integral_variants:
        cleaned = re.sub(variant, r'\\int', cleaned, flags=re.IGNORECASE)

    # Differential normalization
    cleaned = re.sub(r'\\mathrm\s*\{\s*d\s*\}', 'd', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'(?<![a-zA-Z\\])d\s+([a-zA-Z])', r'd\1', cleaned)

    # Unicode → LaTeX
    char_replacements = {
        'α': r'\alpha', 'β': r'\beta', 'γ': r'\gamma', 'δ': r'\delta',
        'ε': r'\epsilon', 'θ': r'\theta', 'λ': r'\lambda', 'μ': r'\mu',
        'π': r'\pi', 'σ': r'\sigma', 'τ': r'\tau', 'φ': r'\phi',
        'ω': r'\omega', '∞': r'\infty', '∫': r'\\int',
        '∂': r'\partial', '∑': r'\sum', '∏': r'\prod',
        '√': r'\sqrt', '≠': r'\neq', '≤': r'\leq',
        '≥': r'\geq', '→': r'\to', '×': r'\times',
        '÷': r'\div', '±': r'\pm', '≈': r'\approx',
        '°': r'^\circ', 'ℯ': 'e', 'ⅆ': 'd', '\u2061': ''
    }

    for char, replacement in char_replacements.items():
        cleaned = cleaned.replace(char, replacement)

    # Remove \left and \right
    cleaned = re.sub(r'\\left\s*([\[\]()|.{}])', r'\1', cleaned)
    cleaned = re.sub(r'\\right\s*([\[\]()|.{}])', r'\1', cleaned)

    # Fix LaTeX spacing issues
    cleaned = re.sub(r'\\lim\s*_\{', r'\\lim_{', cleaned)
    cleaned = re.sub(r'\\sum\s*_\{', r'\\sum_{', cleaned)
    cleaned = re.sub(r'\\prod\s*_\{', r'\\prod_{', cleaned)
    cleaned = re.sub(r'\\int\s*_\{', r'\\int_{', cleaned)
    
    # Fix limit arrow notation: -> or → to \to (only for limits)
    if '\\lim' in cleaned or re.search(r'\blim\s*_', cleaned, re.IGNORECASE):
        cleaned = re.sub(r'->', r'\\to', cleaned)
        cleaned = re.sub(r'→', r'\\to', cleaned)

    cleaned = re.sub(r'\\frac\s*\{', r'\\frac{', cleaned)

    # Fix exponent spacing
    cleaned = re.sub(
        r'([a-zA-Z0-9\)])\s*\^\s*([a-zA-Z0-9\(])',
        r'\1^{\2}',
        cleaned
    )

    # Remove question labels
    cleaned = re.sub(r'^\s*\(?[a-zA-Z0-9]+[\.\)]\s*', '', cleaned)
    cleaned = re.sub(
        r'^\s*(?:find|compute|evaluate|calculate|solve|determine)\s+',
        '',
        cleaned,
        flags=re.IGNORECASE
    )

    # Normalize whitespace
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()

    # Remove stray equals
    cleaned = re.sub(r'^\s*=\s*', '', cleaned)
    cleaned = re.sub(r'\s*=\s*$', '', cleaned)
    
    # Balance parentheses for limits (add missing closing parentheses)
    # Only do this if it looks like a limit to avoid affecting other problem types
    if '\\lim' in cleaned or re.search(r'\blim\s*_', cleaned, re.IGNORECASE):
        open_count = cleaned.count('(')
        close_count = cleaned.count(')')
        if open_count > close_count:
            cleaned += ')' * (open_count - close_count)

    return cleaned


def normalize_equation(equation: str) -> str:
    """Normalize equation for parsing"""
    if not equation:
        return ""

    normalized = equation.strip()

    # Fix \frac ab → \frac{a}{b}
    normalized = re.sub(
        r'\\frac\s*([^{])\s*([^{])',
        r'\\frac{\1}{\2}',
        normalized
    )

    # Normalize infinity
    normalized = re.sub(
        r'\\infty|\\inf',
        r'\\infty',
        normalized,
        flags=re.IGNORECASE
    )

    normalized = re.sub(r'\s+', ' ', normalized).strip()
    return normalized


def preprocess_expression(expr: str) -> str:
    """Preprocess expression (backwards compatible)"""
    cleaned = clean_equation(expr)
    normalized = normalize_equation(cleaned)
    return normalized
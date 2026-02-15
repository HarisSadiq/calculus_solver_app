import re
import sympy as sp

def clean_equation(latex_str: str) -> str:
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
        'ω': r'\omega', '∞': r'\infty', '∫': r'\int',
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

    # FIXED LaTeX spacing issues (RAW STRINGS)
    cleaned = re.sub(r'\\lim\s*_\{', r'\\lim_{', cleaned)
    cleaned = re.sub(r'\\sum\s*_\{', r'\\sum_{', cleaned)
    cleaned = re.sub(r'\\prod\s*_\{', r'\\prod_{', cleaned)
    cleaned = re.sub(r'\\int\s*_\{', r'\\int_{', cleaned)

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

    return cleaned


def normalize_equation(equation: str) -> str:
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
    cleaned = clean_equation(expr)
    print("\n[DEBUG] Cleaned LaTeX:", cleaned)

    normalized = normalize_equation(cleaned)
    print("[DEBUG] Normalized LaTeX:", normalized)

    return normalized


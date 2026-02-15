import sympy as sp
from typing import Dict, Tuple, Optional, List, Union
from ..parser.problem_parser import CalculusProblem, ProblemType
from ..utils.math_normalizer import MathNormalizer
from ..utils.latex_to_readable import (
    sympy_to_readable, 
    create_readable_integral_step,
    format_step_with_readable
)
from sympy import Integral


# Local helper to make LaTeX-like power syntax SymPy-friendly
def _normalize_for_sympy(s: str) -> str:
    try:
        import re
        # Convert x^{...} -> x**(...)
        s = re.sub(r'\^\s*\{([^}]*)\}', r'**(\1)', s)
        # Convert remaining carets x^2 -> x**2
        s = re.sub(r'\^\s*', '**', s)
        return s
    except Exception:
        return s

def solve_integral(problem: CalculusProblem) -> Dict:
    """
    Solve an integral problem.
    
    Args:
        problem: The integral problem to solve
        
    Returns:
        Dict: The solution with steps
    """
    if problem.problem_type != ProblemType.INTEGRAL:
        raise ValueError("Not an integral problem")
    
    x = sp.Symbol(problem.variable)
    
    try:
        # Attempt to parse LaTeX directly if present
        integrand = None
        detected_var = problem.variable
        expr_from_latex = None
        try:
            if '\\int' in problem.expression or '\\frac' in problem.expression:
                from sympy.parsing.latex import parse_latex  # type: ignore
                expr_from_latex = parse_latex(problem.expression)
        except Exception:
            expr_from_latex = None

        if expr_from_latex is not None:
            if isinstance(expr_from_latex, Integral):

            # If LaTeX parsed to an Integral, extract components
                try:
                    # SymPy Integral structure: Integral(function, (var, [a], [b])) possibly nested
                    if len(expr_from_latex.limits) == 1:
                        lim = expr_from_latex.limits[0]
                        # lim is a tuple like (x) or (x, a, b)
                        if len(lim) >= 1:
                            detected_var = str(lim[0])
                            x = sp.Symbol(detected_var)
                    integrand = expr_from_latex.function
                    # If bounds weren't set in problem, try to read them from LaTeX
                    if problem.bounds == (None, None) and len(expr_from_latex.limits) == 1 and len(expr_from_latex.limits[0]) == 3:
                        _, a_latex, b_latex = expr_from_latex.limits[0]
                        problem.bounds = (a_latex, b_latex)
                except Exception:
                    # Fallback to entire expression as integrand
                    integrand = expr_from_latex
            else:
                # Parsed expression is not an Integral; treat it as integrand
                integrand = expr_from_latex

        if integrand is None:
            # Fallback: try to extract integrand and variable via regex from LaTeX-like strings
            import re
            tex = problem.expression
            
            # First, try to parse the entire expression with parse_latex if it contains \int
            if '\\int' in tex:
                try:
                    from sympy.parsing.latex import parse_latex  # type: ignore
                    # Try parsing the whole expression
                    parsed_expr = parse_latex(tex)
                    # If it parsed to an Integral, extract the integrand
                    if hasattr(parsed_expr, 'function'):
                        integrand = parsed_expr.function
                    elif hasattr(parsed_expr, 'args') and len(parsed_expr.args) > 0:
                        integrand = parsed_expr.args[0]
                    else:
                        integrand = parsed_expr
                except Exception:
                    pass
            
            # If that didn't work, try regex extraction
            if integrand is None:
                # Remove spaces around d x or dx variations
                tex_no_space = tex.replace('\\,', ' ').replace('~', ' ')
                # Pattern: \int{<integrand>} ... d x  (variable optional spacing)
                # Also handle \int \frac{...}{...} d x
                m = re.search(r"\\int\s*(?:\{([^}]*)\}|\\frac\{([^}]*)\}\{([^}]*)\}).*?d\s*([a-zA-Z])", tex_no_space)
                if m:
                    if m.group(1):  # Simple integrand in braces
                        integrand_str = m.group(1)
                    elif m.group(2) and m.group(3):  # Fraction
                        integrand_str = f"\\frac{{{m.group(2)}}}{{{m.group(3)}}}"
                    else:
                        integrand_str = m.group(0)
                    
                    detected_var = m.group(4) if m.group(4) else 'x'
                    x = sp.Symbol(detected_var)
                    try:
                        # Try LaTeX parse of the integrand alone first
                        try:
                            from sympy.parsing.latex import parse_latex  # type: ignore
                            integrand = parse_latex(integrand_str)
                        except Exception:
                            # Normalize and parse with MathNormalizer; if it fails, try local caret conversion
                            try:
                                integrand = MathNormalizer.to_sympy(integrand_str)
                            except Exception:
                                integrand = sp.sympify(_normalize_for_sympy(integrand_str), evaluate=False)
                    except Exception:
                        # As a last resort, strip braces and try sympify with caret normalization
                        rough = integrand_str.replace('{', '(').replace('}', ')')
                        integrand = sp.sympify(_normalize_for_sympy(rough), evaluate=False)
                else:
                    # Last fallback: remove leading \int and trailing differentials, then parse
                    cleaned = tex.replace('\\int', '').strip()
                    # Remove d x or dx at the end
                    cleaned = re.sub(r"\\,?\s*d\s*[a-zA-Z]\s*$", '', cleaned).strip()
                    # Remove outer braces if present
                    cleaned = cleaned.strip('{}')
                    try:
                        from sympy.parsing.latex import parse_latex  # type: ignore
                        integrand = parse_latex(cleaned)
                    except Exception:
                        try:
                            integrand = MathNormalizer.to_sympy(cleaned)
                        except Exception:
                            integrand = sp.sympify(_normalize_for_sympy(cleaned), evaluate=False)

        # Update variable if detected from LaTeX
        if detected_var and detected_var != problem.variable:
            problem.variable = detected_var
            x = sp.Symbol(problem.variable)
        
        # Add original integral in readable format
        integrand_readable = sympy_to_readable(integrand)
        problem.add_step(
            step=f"Original integral: ∫ ({integrand_readable}) d{problem.variable}",
            explanation="We start with the given integral that needs to be evaluated."
        )
        
        # Check if it's a rational function that needs partial fraction decomposition
        if integrand.is_rational_function(x):
            num, denom = integrand.as_numer_denom()
            num_readable = sympy_to_readable(num)
            denom_readable = sympy_to_readable(denom)
            
            # Try to factor the denominator
            try:
                denom_factored = sp.factor(denom)
                if denom_factored != denom:
                    denom_factored_readable = sympy_to_readable(denom_factored)
                    problem.add_step(
                        step=f"Step 1: Factor the denominator\n{denom_readable} = {denom_factored_readable}",
                        explanation="We factor the denominator to prepare for partial fraction decomposition."
                    )
                    
                    # Perform partial fraction decomposition
                    try:
                        partial_fracs = sp.apart(integrand, x)
                        partial_fracs_readable = sympy_to_readable(partial_fracs)
                        problem.add_step(
                            step=f"Step 2: Partial fraction decomposition\n({num_readable}) / ({denom_factored_readable}) = {partial_fracs_readable}",
                            explanation="We decompose the rational function into simpler fractions that are easier to integrate."
                        )
                    except Exception:
                        pass  # If apart() fails, continue with regular integration
            except Exception:
                pass  # If factoring fails, continue with regular integration
        
        # Check if it's a definite or indefinite integral
        if problem.bounds[0] is not None or problem.bounds[1] is not None:
            # Definite integral
            a = sp.sympify(problem.bounds[0]) if problem.bounds[0] is not None else None
            b = sp.sympify(problem.bounds[1]) if problem.bounds[1] is not None else None
            
            # Add bounds information
            if a is not None and b is not None:
                a_readable = sympy_to_readable(a)
                b_readable = sympy_to_readable(b)
                problem.add_step(
                    step=f"This is a definite integral evaluated from {a_readable} to {b_readable}",
                    explanation="A definite integral computes the area under the curve between two points."
                )
            
            # Solve the indefinite integral first
            indefinite = sp.integrate(integrand, x)
            indefinite_readable = sympy_to_readable(indefinite)
            problem.add_step(
                step=f"Step 1: Find the antiderivative\n∫ ({integrand_readable}) d{problem.variable} = {indefinite_readable} + C",
                explanation="We integrate the function to find its antiderivative. The +C represents the constant of integration."
            )
            
            if a is not None and b is not None:
                # Evaluate at bounds
                F_b = indefinite.subs(x, b)
                F_a = indefinite.subs(x, a)
                result = F_b - F_a
                
                b_readable = sympy_to_readable(b)
                a_readable = sympy_to_readable(a)
                F_b_readable = sympy_to_readable(F_b)
                F_a_readable = sympy_to_readable(F_a)
                result_readable = sympy_to_readable(result)
                
                problem.add_step(
                    step=f"Step 2: Apply the Fundamental Theorem of Calculus\nF({b_readable}) - F({a_readable}) = {F_b_readable} - ({F_a_readable})",
                    explanation="We evaluate the antiderivative at the upper bound and subtract its value at the lower bound."
                )
                
                # Final result
                problem.add_step(
                    step=f"Final Answer: {result_readable}",
                    explanation="This is the final value of the definite integral."
                )
            else:
                # One-sided integral (improper integral)
                if a is not None:
                    # Integral from a to infinity
                    F_inf = sp.limit(indefinite, x, sp.oo)
                    F_a = indefinite.subs(x, a)
                    result = F_inf - F_a
                    
                    problem.add_step(
                        step=f"Evaluate improper integral: $\\lim_{{t \\to \\infty}} F(t) - F({sp.latex(a)})$",
                        explanation="Evaluate the improper integral with an infinite upper bound."
                    )
                    
                    problem.add_step(
                        step=f"Final answer: $\\boxed{{{sp.latex(result)}}}$",
                        explanation="This is the value of the improper integral."
                    )
                else:
                    # Integral from -infinity to b
                    F_b = indefinite.subs(x, b)
                    F_neg_inf = sp.limit(indefinite, x, -sp.oo)
                    result = F_b - F_neg_inf
                    
                    problem.add_step(
                        step=f"Evaluate improper integral: $F({sp.latex(b)}) - \\lim_{{t \\to -\\infty}} F(t)$",
                        explanation="Evaluate the improper integral with an infinite lower bound."
                    )
                    
                    problem.add_step(
                        step=f"Final answer: $\\boxed{{{sp.latex(result)}}}$",
                        explanation="This is the value of the improper integral."
                    )
        else:
            # Indefinite integral - show detailed steps in proper format
            step_num = 1
            constant_part = 1
            extracted_constant = False
            
            # Simplify the integrand first
            simplified_integrand = sp.simplify(integrand)
            if simplified_integrand != integrand:
                integrand = simplified_integrand
                integrand_readable = sympy_to_readable(integrand)
            
            # Step 1: Show the original integral
            problem.add_step(
                step=f"Step {step_num}: Initial Integral\n∫ ({integrand_readable}) d{problem.variable}",
                explanation="We start with the given integral that needs to be evaluated."
            )
            step_num += 1
            
            # Check if integrand is a rational function - handle it specially
            if integrand.is_rational_function(x) and not integrand.is_polynomial(x):
                # Use SymPy's integrate which handles partial fractions automatically
                # But first show the decomposition if possible
                num, denom = integrand.as_numer_denom()
                try:
                    partial_fracs = sp.apart(integrand, x)
                    partial_fracs_readable = sympy_to_readable(partial_fracs)
                    problem.add_step(
                        step=f"Step {step_num}: Partial fraction decomposition\n{integrand_readable} = {partial_fracs_readable}",
                        explanation="We decompose the rational function into simpler fractions using partial fractions."
                    )
                    step_num += 1
                except Exception:
                    pass
            
            # Step 2: Extract constants (if applicable) - but skip for rational functions
            # Check if integrand is a product with constants
            original_integrand = integrand
            if integrand.is_Mul and not integrand.is_rational_function(x):
                constant_part = 1
                variable_part = 1
                variable_factors = []
                
                for factor in integrand.args:
                    # Check if factor is constant (number, or symbol that's not x, or power not involving x)
                    is_constant = False
                    if factor.is_number:
                        is_constant = True
                    elif factor.is_Symbol and factor != x:
                        is_constant = True
                    elif factor.is_Pow:
                        # Check if base is not x (like e^2)
                        if factor.base != x:
                            is_constant = True
                        else:
                            is_constant = False
                    else:
                        is_constant = False
                    
                    if is_constant:
                        constant_part *= factor
                    else:
                        variable_part *= factor
                        variable_factors.append(factor)
                
                # Only extract if we have a meaningful constant
                if constant_part != 1 and len(variable_factors) > 0:
                    constant_readable = sympy_to_readable(constant_part)
                    variable_readable = sympy_to_readable(variable_part)
                    problem.add_step(
                        step=f"Step {step_num}: Take constants outside\nSince {constant_readable} is constant:\n{constant_readable} ∫ ({variable_readable}) d{problem.variable}",
                        explanation="Constants can be factored out of the integral."
                    )
                    step_num += 1
                    integrand = variable_part
                    integrand_readable = variable_readable
                    extracted_constant = True
            
            # Step 3: Apply power rule (for polynomial terms only, not rational functions)
            if (integrand.is_polynomial(x) or integrand.is_Pow) and not integrand.is_rational_function(x):
                # Check if it's a single power term
                if integrand.is_Pow and integrand.base == x:
                    power = integrand.exp
                    if power != -1:  # Not 1/x
                        new_power = power + 1
                        problem.add_step(
                            step=f"Step {step_num}: Apply the power rule\n∫ xⁿ dx = xⁿ⁺¹ / (n + 1)\n∫ {problem.variable}^{power} d{problem.variable} = {problem.variable}^{new_power} / ({new_power})",
                            explanation="We apply the power rule for integration."
                        )
                        step_num += 1
                elif integrand == x:
                    problem.add_step(
                        step=f"Step {step_num}: Apply the power rule\n∫ xⁿ dx = xⁿ⁺¹ / (n + 1)\n∫ {problem.variable} d{problem.variable} = {problem.variable}² / 2",
                        explanation="We apply the power rule for integration where n = 1."
                    )
                    step_num += 1
                elif integrand.is_polynomial(x):
                    # Check if it's a single term polynomial (like x^2)
                    poly = integrand.as_poly(x)
                    if poly:
                        coeffs = poly.all_coeffs()
                        nonzero_terms = [i for i, c in enumerate(coeffs) if c != 0]
                        if len(nonzero_terms) == 1:
                            # Single term
                            i = nonzero_terms[0]
                            coeff = coeffs[i]
                            power = len(coeffs) - 1 - i
                            if power > 0:
                                new_power = power + 1
                                # For the step, show just the variable part (coefficient was already extracted)
                                if coeff == 1:
                                    problem.add_step(
                                        step=f"Step {step_num}: Apply the power rule\n∫ xⁿ dx = xⁿ⁺¹ / (n + 1)\n∫ {problem.variable}^{power} d{problem.variable} = {problem.variable}^{new_power} / ({new_power})",
                                        explanation="We apply the power rule for integration."
                                    )
                                else:
                                    # Still has coefficient (shouldn't happen if extraction worked, but handle it)
                                    coeff_readable = sympy_to_readable(coeff)
                                    problem.add_step(
                                        step=f"Step {step_num}: Apply the power rule\n∫ xⁿ dx = xⁿ⁺¹ / (n + 1)\n∫ {coeff_readable}·{problem.variable}^{power} d{problem.variable} = {coeff_readable}·{problem.variable}^{new_power} / ({new_power})",
                                        explanation="We apply the power rule for integration."
                                    )
                                step_num += 1
            
            # Perform the actual integration
            # For rational functions, SymPy will handle partial fractions automatically
            result = sp.integrate(integrand, x)
            result_readable = sympy_to_readable(result)
            
            # If it's a rational function, show integration of each partial fraction term
            if integrand.is_rational_function(x) and not integrand.is_polynomial(x):
                try:
                    partial_fracs = sp.apart(integrand, x)
                    if partial_fracs.is_Add:
                        integration_steps = []
                        for term in partial_fracs.args:
                            term_integrated = sp.integrate(term, x)
                            term_readable = sympy_to_readable(term)
                            term_result_readable = sympy_to_readable(term_integrated)
                            integration_steps.append(f"∫ {term_readable} d{problem.variable} = {term_result_readable}")
                        
                        if integration_steps:
                            steps_str = "\n".join(integration_steps)
                            problem.add_step(
                                step=f"Step {step_num}: Integrate each term\n{steps_str}",
                                explanation="We integrate each term from the partial fraction decomposition."
                            )
                            step_num += 1
                except Exception:
                    pass
            
            # Step 4: Multiply constants back (if we extracted them)
            if extracted_constant and constant_part != 1:
                final_result = result * constant_part
                final_result_readable = sympy_to_readable(final_result)
                constant_readable = sympy_to_readable(constant_part)
                result_readable_part = sympy_to_readable(result)
                
                problem.add_step(
                    step=f"Step {step_num}: Multiply the constant\n{constant_readable} · ({result_readable_part}) = {final_result_readable}",
                    explanation="We multiply the constant back with the integrated result."
                )
                step_num += 1
                result = final_result
                result_readable = final_result_readable
            
            # Final answer
            problem.add_step(
                step=f"Final Answer: {result_readable} + C",
                explanation="This is the indefinite integral with the constant of integration C."
            )
        
        return problem.to_dict()
        
    except (sp.SympifyError, TypeError) as e:
        return {
            'error': f"Error solving integral: {str(e)}",
            'problem': problem.to_dict()
        }

def solve_multiple_integrals(integrand_str: str, variables: List[str], bounds: List[Tuple[Optional[str], Optional[str]]] = None) -> Dict:
    """
    Solve multiple integrals (double, triple, etc.).
    
    Args:
        integrand_str: The integrand expression
        variables: List of variables to integrate over (in order of integration)
        bounds: List of (lower, upper) bounds for each variable
        
    Returns:
        Dict: The solution with steps
    """
    problem = CalculusProblem(
        ProblemType.INTEGRAL,
        integrand_str,
        variable=variables[0] if variables else 'x'
    )
    
    try:
        # Parse the integrand
        integrand = sp.sympify(integrand_str, evaluate=False)
        
        # Add original integral
        integral_signs = ''.join(['\\int'] * len(variables))
        bounds_str = ''.join([f'_{{{bounds[i][0] if bounds and i < len(bounds) and bounds[i][0] else ""}}}' + 
                            f'^{{{bounds[i][1] if bounds and i < len(bounds) and bounds[i][1] else ""}}}' 
                            for i in range(len(variables))])
        
        problem.add_step(
            step=f"Original {len(variables)}-dimensional integral: ${integral_signs}{bounds_str} {sp.latex(integrand)} \\, d{' \\, d'.join(variables)}$",
            explanation=f"Start with the original {len(variables)}-dimensional integral."
        )
        
        # Solve iterated integrals
        current_integrand = integrand
        current_vars = variables.copy()
        
        for i, var in enumerate(variables):
            current_var = sp.Symbol(var)
            
            # Get bounds for this variable
            lower = None
            upper = None
            if bounds and i < len(bounds):
                lower = sp.sympify(bounds[i][0]) if bounds[i][0] is not None else None
                upper = sp.sympify(bounds[i][1]) if bounds[i][1] is not None else None
            
            if lower is not None and upper is not None:
                # Definite integral for this variable
                integral = sp.integrate(current_integrand, (current_var, lower, upper))
                
                problem.add_step(
                    step=f"Integrate with respect to ${var}$ from ${sp.latex(lower)}$ to ${sp.latex(upper)}$: ${sp.latex(integral)}$",
                    explanation=f"Integrate the current expression with respect to ${var}$."
                )
            else:
                # Indefinite integral for this variable
                integral = sp.integrate(current_integrand, current_var)
                
                problem.add_step(
                    step=f"Integrate with respect to ${var}$: ${sp.latex(integral)} + C_{i+1}$",
                    explanation=f"Find the antiderivative with respect to ${var}$ and add a constant of integration."
                )
            
            current_integrand = integral
            current_vars = current_vars[1:]
        
        # Final result
        result = current_integrand
        
        # Add constants of integration for any remaining variables
        if not bounds or len(bounds) < len(variables):
            constants = ' + '.join([f'C_{i+1}' for i in range(len(variables) - (len(bounds) if bounds else 0))])
            result = f"{sp.latex(result)} + {constants}"
        
        problem.add_step(
            step=f"Final answer: $\\boxed{{{result}}}$",
            explanation=f"This is the result of the {len(variables)}-dimensional integral."
        )
        
        return problem.to_dict()
        
    except (sp.SympifyError, TypeError) as e:
        return {
            'error': f"Error solving multiple integral: {str(e)}",
            'problem': problem.to_dict()
        }

def solve_improper_integral(integrand_str: str, variable: str, lower_limit: str, upper_limit: str) -> Dict:
    """
    Solve an improper integral with infinite limits.
    
    Args:
        integrand_str: The integrand expression
        variable: The variable of integration
        lower_limit: The lower limit (can be '-oo' for -infinity)
        upper_limit: The upper limit (can be 'oo' for infinity)
        
    Returns:
        Dict: The solution with steps
    """
    problem = CalculusProblem(
        ProblemType.INTEGRAL,
        integrand_str,
        variable=variable,
        bounds=(lower_limit if lower_limit != '-oo' else None, 
                upper_limit if upper_limit != 'oo' else None)
    )
    
    try:
        # Parse the integrand
        integrand = sp.sympify(integrand_str, evaluate=False)
        x = sp.Symbol(variable)
        
        # Add original integral
        lower_disp = lower_limit if lower_limit != '-oo' else '-\\infty'
        upper_disp = upper_limit if upper_limit != 'oo' else '\\infty'
        
        problem.add_step(
            step=f"Original improper integral: $\\int_{{{lower_disp}}}^{{{upper_disp}}} {sp.latex(integrand)} \\, d{variable}$",
            explanation="Start with the original improper integral."
        )
        
        # Handle different cases of improper integrals
        if lower_limit == '-oo' and upper_limit == 'oo':
            # Integral from -infinity to infinity
            # Split into two integrals: from -infinity to 0 and from 0 to infinity
            problem.add_step(
                step="Split the integral into two parts at 0:",
                explanation="For improper integrals with both limits infinite, we can split the integral at any finite point (we choose 0)."
            )
            
            # First part: -infinity to 0
            problem.add_step(
                step="$\\int_{-\\infty}^0 {sp.latex(integrand)} \\, d{variable}$",
                explanation="First part: from negative infinity to 0."
            )
            
            # Second part: 0 to infinity
            problem.add_step(
                step="$+ \\int_0^{\\infty} {sp.latex(integrand)} \\, d{variable}$",
                explanation="Second part: from 0 to positive infinity."
            )
            
            # Calculate the antiderivative
            antiderivative = sp.integrate(integrand, x)
            problem.add_step(
                step=f"Find the antiderivative: ${sp.latex(antiderivative)} + C$",
                explanation="Find the antiderivative of the integrand."
            )
            
            # Evaluate the limits
            # For the first part: limit as a -> -infinity of F(0) - F(a)
            F_0 = antiderivative.subs(x, 0)
            F_neg_inf = sp.limit(antiderivative, x, -sp.oo)
            part1 = F_0 - F_neg_inf
            
            problem.add_step(
                step=f"First part: $\\lim_{{a \\to -\\infty}} [F(0) - F(a)] = {sp.latex(part1)}$",
                explanation="Evaluate the first part using limits."
            )
            
            # For the second part: limit as b -> infinity of F(b) - F(0)
            F_inf = sp.limit(antiderivative, x, sp.oo)
            part2 = F_inf - F_0
            
            problem.add_step(
                step=f"Second part: $\\lim_{{b \\to \\infty}} [F(b) - F(0)] = {sp.latex(part2)}$",
                explanation="Evaluate the second part using limits."
            )
            
            # Final result
            result = part1 + part2
            
        elif lower_limit == '-oo':
            # Integral from -infinity to b
            upper = sp.sympify(upper_limit)
            antiderivative = sp.integrate(integrand, x)
            
            problem.add_step(
                step=f"Find the antiderivative: ${sp.latex(antiderivative)} + C$",
                explanation="Find the antiderivative of the integrand."
            )
            
            # Evaluate the limit
            F_b = antiderivative.subs(x, upper)
            F_neg_inf = sp.limit(antiderivative, x, -sp.oo)
            result = F_b - F_neg_inf
            
            problem.add_step(
                step=f"Evaluate: $\\lim_{{a \\to -\\infty}} [F({sp.latex(upper)}) - F(a)] = {sp.latex(result)}$",
                explanation="Evaluate the improper integral using limits."
            )
            
        elif upper_limit == 'oo':
            # Integral from a to infinity
            lower = sp.sympify(lower_limit)
            antiderivative = sp.integrate(integrand, x)
            
            problem.add_step(
                step=f"Find the antiderivative: ${sp.latex(antiderivative)} + C$",
                explanation="Find the antiderivative of the integrand."
            )
            
            # Evaluate the limit
            F_inf = sp.limit(antiderivative, x, sp.oo)
            F_a = antiderivative.subs(x, lower)
            result = F_inf - F_a
            
            problem.add_step(
                step=f"Evaluate: $\\lim_{{b \\to \\infty}} [F(b) - F({sp.latex(lower)})] = {sp.latex(result)}$",
                explanation="Evaluate the improper integral using limits."
            )
        else:
            # This should not happen as per the function's contract
            raise ValueError("Invalid limits for improper integral")
        
        # Final result
        problem.add_step(
            step=f"Final answer: $\\boxed{{{sp.latex(result)}}}$",
            explanation="This is the value of the improper integral."
        )
        
        return problem.to_dict()
        
    except (sp.SympifyError, TypeError) as e:
        return {
            'error': f"Error solving improper integral: {str(e)}",
            'problem': problem.to_dict()
        }

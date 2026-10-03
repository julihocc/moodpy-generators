"""Average values on valid real intervals and partial-fraction coefficients."""

import math

import sympy as sp

from .common import Problem, Recipe, integer, nonzero

x = sp.Symbol("x", real=True)


def average_sample(rng, kind):
    return {
        "kind": kind,
        "scale": nonzero(rng, 5),
        "denominator": integer(rng, 1, 5),
        "n": integer(rng, 0, 4),
        "k": integer(rng, 0, 4),
        "frequency": integer(rng, 1, 5),
        "rate": -integer(rng, 1, 3),
        "p": nonzero(rng, 5),
        "q": integer(rng, -5, 5),
        "left": integer(rng, 1, 3),
        "width": integer(rng, 1, 4),
    }


def average_expression(d):
    kind = d["kind"]
    scale = sp.Rational(d["scale"], d["denominator"])
    frequency, rate, n, k = d["frequency"], d["rate"], d["n"], d["k"]
    a, b = sp.Integer(d["left"]), sp.Integer(d["left"] + d["width"])
    if kind == "log":
        u = d["p"] * x + d["q"]
        a, b = sorted(
            (
                sp.Rational(d["left"] - d["q"], d["p"]),
                sp.Rational(d["left"] + d["width"] - d["q"], d["p"]),
            )
        )
        f, primitive = scale * d["p"] * sp.log(u), scale * (u * sp.log(u) - u)
    elif kind == "tan":
        a, b = -sp.Rational(d["left"], 10), sp.Rational(d["width"], 10)
        f, primitive = scale * sp.tan(x), -scale * sp.log(sp.cos(x))
    elif kind == "poly-exp":
        f = x**n * sp.exp(rate * x)
        polynomial = sum(
            (-1) ** j
            * sp.factorial(n)
            / sp.factorial(n - j)
            * x ** (n - j)
            / rate ** (j + 1)
            for j in range(n + 1)
        )
        primitive = sp.exp(rate * x) * polynomial
    elif kind == "exp-cos":
        f = sp.exp(rate * x) * sp.cos(frequency * x)
        primitive = (
            sp.exp(rate * x)
            * (rate * sp.cos(frequency * x) + frequency * sp.sin(frequency * x))
            / (rate**2 + frequency**2)
        )
    elif kind == "sin-cos":
        f = sp.sin(frequency * x) ** k * sp.cos(frequency * x) ** n
        primitive = sp.integrate(f, x)
    elif kind == "tan-sec":
        # Keep the entire interval inside a single branch between the poles.
        a, b = -sp.pi / (4 * frequency), sp.pi / (4 * frequency)
        f = sp.tan(frequency * x) ** k * sp.sec(frequency * x) ** n
        primitive = sp.integrate(f, x)
    else:
        raise ValueError("unknown average-value kind: " + kind)
    return f, primitive, a, b


def average_solve(d):
    f, primitive, a, b = average_expression(d)
    if primitive.has(sp.Integral):
        raise ValueError("antiderivative was not evaluated")
    value = float(((primitive.subs(x, b) - primitive.subs(x, a)) / (b - a)).evalf())
    if not math.isfinite(value):
        raise ValueError("average value must be finite and real")
    prompt = (
        r"<p>Encuentre el valor promedio de \(f(x)="
        + sp.latex(f)
        + r"\) en \(["
        + sp.latex(a)
        + ","
        + sp.latex(b)
        + r"]\).</p>"
    )
    solution = (
        r"<p>Una antiderivada es \(F(x)="
        + sp.latex(primitive)
        + r"\). El promedio es (F(b)−F(a))/(b−a).</p>"
    )
    return Problem(prompt, (("Valor promedio", value),), solution)


def partial_sample(rng, kind):
    return {
        "kind": kind,
        "roots": rng.choice(range(-9, 10), size=3, replace=False).tolist(),
        "coefficients": [nonzero(rng, 9) for _ in range(3)],
        "h": integer(rng, -5, 5),
        "k": integer(rng, 1, 9),
    }


def partial_expression(d):
    a, b, c = d["roots"]
    A, B, C = d["coefficients"]
    if d["kind"] == "distinct":
        expression = A / (x - a) + B / (x - b) + C / (x - c)
        pattern = (
            sp.Symbol("A_0") / (x - a)
            + sp.Symbol("A_1") / (x - b)
            + sp.Symbol("A_2") / (x - c)
        )
    elif d["kind"] == "repeated":
        expression = A / (x - a) + B / (x - a) ** 2 + C / (x - a) ** 3
        pattern = sum(
            sp.Symbol("A_{}".format(j)) / (x - a) ** (j + 1) for j in range(3)
        )
    elif d["kind"] == "quadratic":
        quadratic = (x - d["h"]) ** 2 + d["k"]
        expression = A / (x - a) + (B * x + C) / quadratic
        pattern = (
            sp.Symbol("A_0") / (x - a)
            + (sp.Symbol("A_1") * x + sp.Symbol("A_2")) / quadratic
        )
    else:
        raise ValueError("unknown partial-fraction kind")
    return sp.cancel(expression), pattern


def partial_solve(d):
    expression, pattern = partial_expression(d)
    prompt = (
        r"<p>Determine los coeficientes en \("
        + sp.latex(expression)
        + "="
        + sp.latex(pattern)
        + r"\).</p>"
    )
    return Problem(
        prompt,
        tuple(("A_{}".format(j), value) for j, value in enumerate(d["coefficients"])),
        r"<p>Multiplique por el denominador común e iguale los coeficientes del polinomio; compruebe recombinando las fracciones.</p>",
    )


RECIPES = tuple(
    Recipe(
        "average-" + kind,
        "Valor promedio: " + kind,
        "Matemáticas/Cálculo integral",
        lambda rng, k=kind: average_sample(rng, k),
        average_solve,
    )
    for kind in ("log", "tan", "poly-exp", "exp-cos", "sin-cos", "tan-sec")
) + tuple(
    Recipe(
        "partial-" + kind,
        "Fracciones parciales: " + kind,
        "Matemáticas/Fracciones parciales",
        lambda rng, k=kind: partial_sample(rng, k),
        partial_solve,
    )
    for kind in ("distinct", "repeated", "quadratic")
)

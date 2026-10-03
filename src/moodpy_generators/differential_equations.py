"""Closed-form solutions with bounded, real-valued initial-value problems."""

import sympy as sp

from .common import Problem, Recipe, integer, nonzero

x, y = sp.symbols("x y", real=True)


def homogeneous_solution(b, c, y0, y1):
    """Solve y''+by'+cy=0, including all three discriminant cases."""
    delta = b * b - 4 * c
    r = -sp.Rational(b, 2)
    if delta == 0:
        return sp.exp(r * x) * (y0 + (y1 - r * y0) * x)
    if delta > 0:
        r1, r2 = r + sp.sqrt(delta) / 2, r - sp.sqrt(delta) / 2
        c1 = (y1 - r2 * y0) / (r1 - r2)
        return c1 * sp.exp(r1 * x) + (y0 - c1) * sp.exp(r2 * x)
    omega = sp.sqrt(-delta) / 2
    return sp.exp(r * x) * (
        y0 * sp.cos(omega * x) + (y1 - r * y0) / omega * sp.sin(omega * x)
    )


def ode_solution(d, forced=False):
    b, c = d["b"], d["c"]
    particular = sp.S.Zero
    if forced:
        k, amplitude = d["k"], d["amplitude"]
        denominator = k * k + b * k + c
        if denominator:
            particular = sp.Rational(amplitude, denominator) * sp.exp(k * x)
        elif 2 * k + b:
            particular = sp.Rational(amplitude, 2 * k + b) * x * sp.exp(k * x)
        else:
            particular = sp.Rational(amplitude, 2) * x**2 * sp.exp(k * x)
    initial = d["y0"] - particular.subs(x, 0)
    derivative = d["y1"] - sp.diff(particular, x).subs(x, 0)
    return particular + homogeneous_solution(b, c, initial, derivative)


def ode_sample(rng, forced=False):
    d = {
        "b": integer(rng, -4, 4),
        "c": integer(rng, -4, 4),
        "y0": nonzero(rng, 2),
        "y1": integer(rng, -2, 2),
        "point": integer(rng, 5, 20) / 10,
    }
    if forced:
        d.update(k=nonzero(rng, 3), amplitude=nonzero(rng, 5))
    return d


def ode_solve(d, forced=False):
    solution = ode_solution(d, forced)
    rhs = "{}e^{{{}x}}".format(d["amplitude"], d["k"]) if forced else "0"
    prompt = r"<p>Resuelva \(y''+({b})y'+({c})y={rhs}\), con \(y(0)={y0}\), \(y'(0)={y1}\). Evalúe en x={point}.</p>".format(
        rhs=rhs, **d
    )
    return Problem(
        prompt,
        (("y({})".format(d["point"]), float(solution.subs(x, d["point"]).evalf())),),
        r"<p>Solución: \(y(x)=" + sp.latex(solution) + r"\).</p>",
    )


def implicit_sample(rng):
    return {
        key: integer(rng, -5, 5)
        for key in ("a", "b", "c", "d", "x0", "y0", "x1", "y1", "x2", "y2")
    }


def implicit_polynomial(d):
    return d["a"] * x**2 + d["b"] * x + d["c"] * y**2 + d["d"] * y


def implicit_accept(d):
    g = implicit_polynomial(d)
    return bool(
        d["a"] != 0
        and 2 * d["c"] * d["y0"] + d["d"] != 0
        and g.subs({x: d["x1"], y: d["y1"]}) != g.subs({x: d["x0"], y: d["y0"]})
    )


def implicit_solve(d):
    g = implicit_polynomial(d)
    g -= g.subs({x: d["x0"], y: d["y0"]})
    g /= g.subs({x: d["x1"], y: d["y1"]})
    slope = -(2 * d["a"] * x + d["b"]) / (2 * d["c"] * y + d["d"])
    prompt = (
        r"<p>Resuelva \(y'="
        + sp.latex(slope)
        + r"\), con \(y({x0})={y0}\). Escriba la solución como G(x,y)=0, normalizada con G({x1},{y1})=1. Evalúe G({x2},{y2}).</p>".format(
            **d
        )
    )
    return Problem(
        prompt,
        (("G en el punto indicado", float(g.subs({x: d["x2"], y: d["y2"]}))),),
        r"<p>Separando e integrando: \(G(x,y)=" + sp.latex(g) + r"\).</p>",
    )


def growth_sample(rng):
    return {
        "a": nonzero(rng, 2),
        "b": integer(rng, -2, 2),
        "y0": integer(rng, 1, 8),
        "x0": integer(rng, -2, 2),
        "point": integer(rng, -20, 20) / 10,
    }


def growth_solution(d):
    return d["y0"] * sp.exp(
        sp.Rational(d["a"], 2) * (x**2 - d["x0"] ** 2) + d["b"] * (x - d["x0"])
    )


def growth_solve(d):
    solution = growth_solution(d)
    return Problem(
        r"<p>Resuelva \(y'=({a}x+({b}))y\), con \(y({x0})={y0}\). Evalúe en x={point}.</p>".format(
            **d
        ),
        (("y en el punto indicado", float(solution.subs(x, d["point"]).evalf())),),
        r"<p>Separe dy/y e integre: \(y=" + sp.latex(solution) + r"\).</p>",
    )


def logistic_sample(rng):
    return {
        "capacity": integer(rng, 30, 150),
        "B": integer(rng, 1, 12),
        "a": integer(rng, 1, 10) / 1000,
        "point": integer(rng, 2, 30) / 10,
    }


def logistic_solution(d):
    a = sp.Rational(str(d["a"]))
    return d["capacity"] / (1 + d["B"] * sp.exp(-d["capacity"] * a * x))


def logistic_solve(d):
    solution = logistic_solution(d)
    initial = solution.subs(x, 0)
    prompt = (
        r"<p>Resuelva \(y'={a}y({capacity}−y)\), con \(y(0)=".format(**d)
        + sp.latex(initial)
        + r"\). Evalúe en x={}.</p>".format(d["point"])
    )
    return Problem(
        prompt,
        (("y en el punto indicado", float(solution.subs(x, d["point"]).evalf())),),
        r"<p>La solución logística es \(y=" + sp.latex(solution) + r"\).</p>",
    )


RECIPES = (
    Recipe(
        "separable-implicit",
        "EDO separable implícita",
        "Matemáticas/EDO",
        implicit_sample,
        implicit_solve,
        implicit_accept,
    ),
    Recipe(
        "exponential-growth",
        "EDO separable exponencial",
        "Matemáticas/EDO",
        growth_sample,
        growth_solve,
    ),
    Recipe(
        "logistic",
        "Curva logística",
        "Matemáticas/EDO",
        logistic_sample,
        logistic_solve,
    ),
    Recipe(
        "ode-homogeneous",
        "EDO homogénea de segundo orden",
        "Matemáticas/EDO",
        ode_sample,
        ode_solve,
    ),
    Recipe(
        "ode-exponential",
        "EDO con fuerza exponencial",
        "Matemáticas/EDO",
        lambda rng: ode_sample(rng, True),
        lambda d: ode_solve(d, True),
    ),
)

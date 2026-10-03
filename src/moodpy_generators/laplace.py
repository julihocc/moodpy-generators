"""Inverse Laplace questions without Sage or global symbols."""

import sympy as sp

from .common import Problem, Recipe, integer, nonzero

x = sp.Symbol("x", real=True)
s = sp.Symbol("s")


def sample(rng, kind):
    return {
        "kind": kind,
        "b": nonzero(rng, 2),
        "n": integer(rng, 1, 4),
        "A": nonzero(rng, 5),
        "B": nonzero(rng, 5),
        "frequency": integer(rng, 1, 6),
        "point": integer(rng, 1, 20) / 10,
    }


def expressions(d):
    b, n, A, B, frequency = d["b"], d["n"], d["A"], d["B"], d["frequency"]
    if d["kind"] == "poly-exp":
        return A * x**n * sp.exp(b * x), A * sp.factorial(n) / (s - b) ** (n + 1)
    if d["kind"] == "damped-trig":
        return sp.exp(b * x) * (
            A * sp.cos(frequency * x) + B * sp.sin(frequency * x)
        ), (A * (s - b) + B * frequency) / ((s - b) ** 2 + frequency**2)
    raise ValueError("unknown inverse Laplace kind")


def solve(d):
    f, transform = expressions(d)
    prompt = (
        r"<p>Encuentre la transformada inversa de Laplace de \(F(s)="
        + sp.latex(transform)
        + r"\) y evalúe f({}).</p>".format(d["point"])
    )
    return Problem(
        prompt,
        (("f en el punto indicado", float(f.subs(x, d["point"]).evalf())),),
        r"<p>Usando el desplazamiento en s: \(f(x)=" + sp.latex(f) + r"\).</p>",
    )


RECIPES = tuple(
    Recipe(
        "laplace-" + kind,
        "Laplace inversa: " + kind,
        "Matemáticas/Laplace",
        lambda rng, k=kind: sample(rng, k),
        solve,
    )
    for kind in ("poly-exp", "damped-trig")
)

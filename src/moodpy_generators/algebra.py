"""Proportions, Cramer's rule, and recurrence questions."""

from fractions import Fraction

import numpy as np
import sympy as sp

from .common import Problem, Recipe, integer, table


def proportion_sample(rng):
    return {
        "flour": str(Fraction(integer(rng, 1, 12), integer(rng, 1, 8))),
        "milk": str(Fraction(integer(rng, 1, 12), integer(rng, 1, 8))),
        "amount": str(Fraction(integer(rng, 1, 100), integer(rng, 1, 8))),
    }


def proportion_solve(d):
    answer = float(Fraction(d["amount"]) * Fraction(d["milk"]) / Fraction(d["flour"]))
    return Problem(
        "<p>Una receta usa {} tazas de harina por {} tazas de leche. ¿Cuánta leche necesita para {} tazas de harina?</p>".format(
            d["flour"], d["milk"], d["amount"]
        ),
        (("Tazas de leche", answer),),
        "<p>Mantenga la razón leche/harina: leche = harina nueva × leche original / harina original.</p>",
    )


def segments_sample(rng):
    return {
        "weights": [integer(rng, 1, 12) for _ in range(integer(rng, 2, 5))],
        "total": integer(rng, 20, 500),
    }


def segments_solve(d):
    totalweight = sum(d["weights"])
    answers = tuple(
        ("Parte {}".format(i + 1), d["total"] * w / totalweight)
        for i, w in enumerate(d["weights"])
    )
    return Problem(
        "<p>Divida {} en partes proporcionales a {}. Dé cada parte en el orden indicado.</p>".format(
            d["total"], ":".join(map(str, d["weights"]))
        ),
        answers,
        "<p>Cada parte es el total multiplicado por su peso y dividido por la suma de los pesos, {}.</p>".format(
            totalweight
        ),
    )


def cramer_sample(rng, size):
    return {
        "matrix": rng.integers(-9, 10, size=(size, size)).tolist(),
        "rhs": rng.integers(-20, 21, size=size).tolist(),
    }


def cramer_accept(d):
    return sp.Matrix(d["matrix"]).det() != 0


def cramer_solve(d):
    matrix = sp.Matrix(d["matrix"])
    rhs = sp.Matrix(d["rhs"])
    solution = matrix.inv() * rhs
    rows = [list(row) + [b] for row, b in zip(d["matrix"], d["rhs"])]
    return Problem(
        "<p>Resuelva Ax=b usando la regla de Cramer. Las primeras columnas son A; la última es b.</p>"
        + table(["x{}".format(i + 1) for i in range(matrix.rows)] + ["b"], rows),
        tuple(("x{}".format(i + 1), float(value)) for i, value in enumerate(solution)),
        "<p>det(A) = {}. Para cada variable, sustituya su columna por b y divida el determinante resultante por det(A).</p>".format(
            matrix.det()
        ),
    )


def recurrence_sample(rng):
    return {
        "initial": integer(rng, -10, 10),
        "a": integer(rng, -5, 5),
        "b": integer(rng, -20, 20),
        "n": integer(rng, 2, 6),
    }


def recurrence_solve(d):
    value = d["initial"]
    steps = [value]
    for _ in range(d["n"]):
        value = d["a"] * value + d["b"]
        steps.append(value)
    return Problem(
        "<p>x(0)={initial}; x(n)={a}x(n−1)+({b}). Calcule x({n}).</p>".format(**d),
        (("x({})".format(d["n"]), value),),
        "<p>Itere la recurrencia: {}.</p>".format(", ".join(map(str, steps))),
    )


RECIPES = (
    Recipe(
        "direct-proportion",
        "Proporciones directas",
        "Matemáticas/Proporciones",
        proportion_sample,
        proportion_solve,
    ),
    Recipe(
        "proportional-segments",
        "Segmentos proporcionales",
        "Matemáticas/Proporciones",
        segments_sample,
        segments_solve,
    ),
    Recipe(
        "cramer-2",
        "Cramer 2×2",
        "Matemáticas/Álgebra",
        lambda rng: cramer_sample(rng, 2),
        cramer_solve,
        cramer_accept,
    ),
    Recipe(
        "cramer-3",
        "Cramer 3×3",
        "Matemáticas/Álgebra",
        lambda rng: cramer_sample(rng, 3),
        cramer_solve,
        cramer_accept,
    ),
    Recipe(
        "recurrence",
        "Recurrencias lineales",
        "Matemáticas/Sucesiones",
        recurrence_sample,
        recurrence_solve,
    ),
)

"""Known-variance z tests, independence tests, and correlation statistics."""

import math

import numpy as np
from scipy import stats

from .common import Problem, Recipe, integer, table


def normal_sample(rng, tail):
    mu, sigma, n = integer(rng, 10, 200), integer(rng, 2, 30), integer(rng, 30, 200)
    mean = round(float(rng.normal(mu, sigma / math.sqrt(n))), 4)
    return {
        "mu": mu,
        "sigma": sigma,
        "n": n,
        "mean": mean,
        "alpha": float(rng.choice([0.01, 0.05, 0.1])),
        "tail": tail,
    }


def normal_values(d):
    z = (d["mean"] - d["mu"]) / (d["sigma"] / math.sqrt(d["n"]))
    p = float(stats.norm.cdf(z) if d["tail"] == "left" else stats.norm.sf(z))
    return z, p, "rechaza" if p <= d["alpha"] else "no se rechaza"


def normal_solve(d):
    z, p, decision = normal_values(d)
    inequality = "&lt;" if d["tail"] == "left" else "&gt;"
    prompt = "<p>Para una población normal con desviación estándar conocida σ={sigma}, pruebe H₀: μ={mu} frente a H₁: μ {op} {mu}. Tiene n={n}, media muestral={mean} y α={alpha}. Responda 'rechaza' o 'no se rechaza'.</p>".format(
        op=inequality, **d
    )
    return Problem(
        prompt,
        (("Z", z), ("Valor p", p), ("Decisión sobre H₀", decision)),
        "<p>Z = (media−μ₀)/(σ/√n). Use la cola {} de la distribución normal. Rechace H₀ si p≤α; de otro modo, no se rechaza.</p>".format(
            "izquierda" if d["tail"] == "left" else "derecha"
        ),
    )


def chi_sample(rng, biased=False):
    observed = rng.poisson(30, size=(2, 3))
    if biased:
        observed += np.array([[20, 0, 15], [0, 20, 15]])
    return {
        "observed": observed.tolist(),
        "alpha": float(rng.choice([0.01, 0.05, 0.1])),
    }


def chi_accept(d):
    observed = np.asarray(d["observed"], dtype=float)
    if observed.sum() <= 0:
        return False
    expected = np.outer(observed.sum(axis=1), observed.sum(axis=0)) / observed.sum()
    return bool(np.all(expected >= 5))


def chi_solve(d):
    statistic, pvalue, _, _ = stats.chi2_contingency(d["observed"], correction=False)
    decision = "rechaza" if pvalue <= d["alpha"] else "no se rechaza"
    prompt = "<p>Pruebe si grupo y materia son independientes con α={}. Use la prueba chi-cuadrado sin corrección de continuidad. Responda 'rechaza' o 'no se rechaza'.</p>".format(
        d["alpha"]
    ) + table(
        ["Matemáticas", "Artes", "Comercio"], d["observed"]
    )
    solution = "<p>Eᵢⱼ = total fila × total columna / total. χ² = Σ(O−E)²/E. Grados de libertad = (2−1)(3−1)=2. Use la cola derecha de χ²₂.</p>"
    return Problem(
        prompt,
        (
            ("χ²", float(statistic)),
            ("Valor p", float(pvalue)),
            ("Decisión sobre H₀", decision),
        ),
        solution,
    )


def discrete_sample(rng):
    return {
        "coefficients": [integer(rng, 0, 8) for _ in range(5)] + [integer(rng, 1, 8)],
        "xmin": integer(rng, 1, 3),
        "ymin": integer(rng, 1, 3),
        "xwidth": integer(rng, 2, 4),
        "ywidth": integer(rng, 2, 4),
    }


def discrete_distribution(d):
    x, y = np.meshgrid(
        np.arange(d["xmin"], d["xmin"] + d["xwidth"] + 1),
        np.arange(d["ymin"], d["ymin"] + d["ywidth"] + 1),
    )
    a, b, c, e, f, g = d["coefficients"]
    weights = a * x**2 + b * y**2 + c * x * y + e * x + f * y + g
    return x, y, weights / weights.sum(), float(weights.sum())


def discrete_solve(d):
    x, y, p, normalizer = discrete_distribution(d)
    ex, ey = float(np.sum(x * p)), float(np.sum(y * p))
    exy, ex2, ey2 = (
        float(np.sum(x * y * p)),
        float(np.sum(x * x * p)),
        float(np.sum(y * y * p)),
    )
    vx, vy = float(np.sum((x - ex) ** 2 * p)), float(np.sum((y - ey) ** 2 * p))
    covariance = float(np.sum((x - ex) * (y - ey) * p))
    sx, sy = math.sqrt(vx), math.sqrt(vy)
    values = (
        1 / normalizer,
        ex,
        ey,
        exy,
        ex2,
        ey2,
        vx,
        vy,
        covariance,
        sx,
        sy,
        covariance / (sx * sy),
    )
    labels = (
        "c",
        "E(X)",
        "E(Y)",
        "E(XY)",
        "E(X²)",
        "E(Y²)",
        "Var(X)",
        "Var(Y)",
        "Cov(X,Y)",
        "σX",
        "σY",
        "ρ",
    )
    a, b, c, e, f, g = d["coefficients"]
    prompt = "<p>P(X=x,Y=y)=c({}x²+{}y²+{}xy+{}x+{}y+{}), para x entero en [{},{}] y y entero en [{},{}]; cero fuera de estos intervalos. Calcule la normalización y los momentos.</p>".format(
        a,
        b,
        c,
        e,
        f,
        g,
        d["xmin"],
        d["xmin"] + d["xwidth"],
        d["ymin"],
        d["ymin"] + d["ywidth"],
    )
    return Problem(
        prompt,
        tuple(zip(labels, values)),
        "<p>La suma de pesos es {}. Normalice para sumar uno, calcule E(h)=Σh(x,y)p(x,y), y use Var(X)=E(X²)−E(X)² y ρ=Cov(X,Y)/(σXσY).</p>".format(
            normalizer
        ),
    )


def correlation_sample(rng):
    return {"data": rng.integers(1, 100, size=(8, 3)).tolist()}


def correlation_accept(d):
    return bool(np.all(np.var(d["data"], axis=0) > 0))


def correlation_solve(d):
    correlations = np.corrcoef(d["data"], rowvar=False)
    answers = tuple(
        ("r{}{}".format(i + 1, j + 1), float(correlations[i, j]))
        for i in range(3)
        for j in range(i + 1, 3)
    )
    return Problem(
        "<p>Calcule las correlaciones de Pearson entre las columnas de la tabla.</p>"
        + table(["X₁", "X₂", "X₃"], d["data"]),
        answers,
        "<p>Centre cada columna y divida la suma de productos por la raíz del producto de las sumas de cuadrados. La matriz es simétrica con diagonal igual a uno.</p>",
    )


RECIPES = (
    Recipe(
        "normal-left",
        "Prueba Z: cola izquierda",
        "Estadística/Hipótesis",
        lambda rng: normal_sample(rng, "left"),
        normal_solve,
    ),
    Recipe(
        "normal-right",
        "Prueba Z: cola derecha",
        "Estadística/Hipótesis",
        lambda rng: normal_sample(rng, "right"),
        normal_solve,
    ),
    Recipe(
        "chi-square",
        "Independencia chi-cuadrado",
        "Estadística/Independencia",
        chi_sample,
        chi_solve,
        chi_accept,
    ),
    Recipe(
        "chi-square-biased",
        "Independencia con asociación",
        "Estadística/Independencia",
        lambda rng: chi_sample(rng, True),
        chi_solve,
        chi_accept,
    ),
    Recipe(
        "discrete-moments",
        "Momentos de distribución conjunta",
        "Estadística/Probabilidad",
        discrete_sample,
        discrete_solve,
    ),
    Recipe(
        "correlation",
        "Matriz de correlación",
        "Estadística/Correlación",
        correlation_sample,
        correlation_solve,
        correlation_accept,
    ),
)

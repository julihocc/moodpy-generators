"""Equilibrium prices, investment allocation, and amortization."""

import math

from .common import Problem, Recipe, integer, table


def loan_payment(principal, rate, periods):
    """Level end-of-period payment; rate is the periodic decimal rate."""
    if principal <= 0 or periods < 1 or rate < 0:
        raise ValueError(
            "principal and periods must be positive; rate must be nonnegative"
        )
    return (
        principal / periods
        if rate == 0
        else principal * rate / -math.expm1(-periods * math.log1p(rate))
    )


def amortization_rows(principal, rate, periods):
    payment = loan_payment(principal, rate, periods)
    balance = float(principal)
    rows = []
    for period in range(1, periods + 1):
        interest = balance * rate
        paid = payment - interest
        end = balance - paid
        if period == periods and abs(end) < 1e-7:
            end = 0.0
        rows.append((period, balance, interest, payment, paid, end))
        balance = end
    return rows


def loan_sample(rng):
    return {
        "principal": integer(rng, 10, 300) * 100,
        "percent": integer(rng, 2, 18),
        "frequency": int(rng.choice([1, 2, 4, 6, 12])),
        "years": integer(rng, 2, 6),
    }


def loan_prompt(d):
    return "<p>Préstamo de ${principal}, tasa nominal anual {percent}%, compuesto {frequency} veces al año, a {years} años. Los pagos se hacen al final de cada periodo. Use valores sin redondear durante el cálculo.</p>".format(
        **d
    )


def payment_solve(d):
    i = d["percent"] / 100 / d["frequency"]
    n = d["years"] * d["frequency"]
    payment = loan_payment(d["principal"], i, n)
    return Problem(
        loan_prompt(d),
        (("Pago periódico", payment),),
        "<p>R = Ai / (1 − (1+i)<sup>−N</sup>), con i={}, N={}.</p>".format(i, n),
    )


def amortization_sample(rng):
    d = loan_sample(rng)
    # Full tables remain reviewable while retaining every original table column.
    d["frequency"] = int(rng.choice([1, 2]))
    d["years"] = integer(rng, 2, 4)
    return d


def amortization_solve(d):
    rows = amortization_rows(
        d["principal"], d["percent"] / 100 / d["frequency"], d["years"] * d["frequency"]
    )
    labels = ("Saldo inicial", "Interés", "Pago", "Capital pagado", "Saldo final")
    answers = tuple(
        ("Periodo {} — {}".format(row[0], label), value)
        for row in rows
        for label, value in zip(labels, row[1:])
    )
    solution = (
        "<p>Interés = saldo inicial × i; capital pagado = pago − interés; saldo final = saldo inicial − capital pagado.</p>"
        + table(
            ["Periodo"] + list(labels),
            [[v if i == 0 else round(v, 4) for i, v in enumerate(row)] for row in rows],
        )
    )
    return Problem(
        loan_prompt(d) + "<p>Complete los cinco valores de cada periodo.</p>",
        answers,
        solution,
    )


def portfolio_sample(rng):
    return {
        "bonds": integer(rng, 10, 100) * 1000,
        "stocks": integer(rng, 10, 100) * 1000,
        "bond_percent": integer(rng, 1, 8),
        "stock_percent": integer(rng, 10, 25),
    }


def portfolio_solve(d):
    total = d["bonds"] + d["stocks"]
    interest = (d["bonds"] * d["bond_percent"] + d["stocks"] * d["stock_percent"]) / 100
    return Problem(
        "<p>Invirtió ${} en bonos al {}% y acciones al {}%, con interés anual simple. El interés total fue ${}. Determine cada inversión.</p>".format(
            total, d["bond_percent"], d["stock_percent"], interest
        ),
        (("Bonos", d["bonds"]), ("Acciones", d["stocks"])),
        "<p>Resuelva B+S={} y {}B+{}S={}.</p>".format(
            total, d["bond_percent"] / 100, d["stock_percent"] / 100, interest
        ),
    )


def equilibrium_sample(rng):
    return {
        "quantity": integer(rng, 20, 100),
        "supply_slope": integer(rng, 20, 100),
        "demand_slope": integer(rng, 20, 100),
    }


def equilibrium_solve(d):
    q, a, b = d["quantity"], d["supply_slope"], d["demand_slope"]
    rows = [(x, a * x, (a + b) * q - b * x) for x in (0, 1, 2, 3)]
    return Problem(
        "<p>Oferta y demanda son lineales. Encuentre el precio de equilibrio a partir de la tabla.</p>"
        + table(["Unidades", "Precio oferta", "Precio demanda"], rows),
        (("Precio de equilibrio", a * q),),
        "<p>S(u)={}u; D(u)={}−{}u. Igualando S=D, u={} y precio={}.</p>".format(
            a, (a + b) * q, b, q, a * q
        ),
    )


RECIPES = (
    Recipe(
        "equilibrium",
        "Precio de equilibrio",
        "Economía/Oferta y demanda",
        equilibrium_sample,
        equilibrium_solve,
    ),
    Recipe(
        "portfolio",
        "Portafolio de inversión",
        "Finanzas/Interés simple",
        portfolio_sample,
        portfolio_solve,
    ),
    Recipe(
        "loan-payment",
        "Renta de un préstamo",
        "Finanzas/Anualidades",
        loan_sample,
        payment_solve,
    ),
    Recipe(
        "amortization",
        "Tabla de amortización",
        "Finanzas/Amortización",
        amortization_sample,
        amortization_solve,
    ),
)

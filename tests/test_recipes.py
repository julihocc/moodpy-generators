"""Verify exported answers with independent mathematical algorithms."""

import math
import unittest
from fractions import Fraction

import numpy as np
import sympy as sp
from scipy.integrate import quad, solve_ivp
from scipy.special import gammaincc

from moodpy import build_bank
from moodpy.bank import parse_answers
from moodpy_generators import CATALOG, make_families
from moodpy_generators import calculus, differential_equations as de, finance, laplace


def expected_answers(recipe_id, d):
    """Oracles based on stated inputs, not the recipes' saved answer values."""
    if recipe_id == "direct-proportion":
        return [
            float(Fraction(d["amount"]) * Fraction(d["milk"]) / Fraction(d["flour"]))
        ]
    if recipe_id == "proportional-segments":
        return [d["total"] * w / sum(d["weights"]) for w in d["weights"]]
    if recipe_id.startswith("cramer-"):
        return np.linalg.solve(np.array(d["matrix"], dtype=float), d["rhs"]).tolist()
    if recipe_id == "recurrence":
        a, b, n = d["a"], d["b"], d["n"]
        return [a**n * d["initial"] + (b * n if a == 1 else b * (a**n - 1) / (a - 1))]
    if recipe_id == "equilibrium":
        # Intersect the lines determined by the first two displayed table rows.
        s0, s1 = 0, d["supply_slope"]
        d0 = (d["supply_slope"] + d["demand_slope"]) * d["quantity"]
        d1 = d0 - d["demand_slope"]
        quantity = (d0 - s0) / ((s1 - s0) - (d1 - d0))
        return [s0 + (s1 - s0) * quantity]
    if recipe_id == "portfolio":
        total = d["bonds"] + d["stocks"]
        interest = (
            d["bonds"] * d["bond_percent"] + d["stocks"] * d["stock_percent"]
        ) / 100
        return np.linalg.solve(
            [[1, 1], [d["bond_percent"] / 100, d["stock_percent"] / 100]],
            [total, interest],
        ).tolist()
    if recipe_id in ("loan-payment", "amortization"):
        i, n = d["percent"] / 100 / d["frequency"], d["years"] * d["frequency"]
        payment = d["principal"] / sum((1 + i) ** -k for k in range(1, n + 1))
        if recipe_id == "loan-payment":
            return [payment]
        values = []
        for k in range(n):
            # Value the remaining payment stream at the start of this period.
            balance = payment * sum((1 + i) ** -j for j in range(1, n - k + 1))
            interest = balance * i
            paid = payment - interest
            values.extend([balance, interest, payment, paid, balance - paid])
        return values
    if recipe_id == "separable-implicit":

        def g(x, y):
            return d["a"] * x * x + d["b"] * x + d["c"] * y * y + d["d"] * y

        initial = g(d["x0"], d["y0"])
        return [(g(d["x2"], d["y2"]) - initial) / (g(d["x1"], d["y1"]) - initial)]
    if recipe_id in (
        "exponential-growth",
        "logistic",
        "ode-homogeneous",
        "ode-exponential",
    ):
        if recipe_id == "exponential-growth":
            function = lambda t, u: [(d["a"] * t + d["b"]) * u[0]]
            initial, start = [d["y0"]], d["x0"]
        elif recipe_id == "logistic":
            function = lambda t, u: [d["a"] * u[0] * (d["capacity"] - u[0])]
            initial, start = [d["capacity"] / (1 + d["B"])], 0
        else:
            forcing = (
                (lambda t: d["amplitude"] * math.exp(d["k"] * t))
                if recipe_id == "ode-exponential"
                else (lambda t: 0)
            )
            function = lambda t, u: [u[1], forcing(t) - d["b"] * u[1] - d["c"] * u[0]]
            initial, start = [d["y0"], d["y1"]], 0
        if start == d["point"]:
            return [initial[0]]
        result = solve_ivp(
            function, (start, d["point"]), initial, rtol=1e-10, atol=1e-11
        )
        if not result.success:
            raise AssertionError(result.message)
        return [result.y[0, -1]]
    if recipe_id.startswith("average-"):
        kind, rate, c, k, n = d["kind"], d["rate"], d["frequency"], d["k"], d["n"]
        a, b = d["left"], d["left"] + d["width"]
        scale = d["scale"] / d["denominator"]
        if kind == "log":
            f = lambda t: scale * d["p"] * math.log(d["p"] * t + d["q"])
            a, b = sorted(
                (
                    (d["left"] - d["q"]) / d["p"],
                    (d["left"] + d["width"] - d["q"]) / d["p"],
                )
            )
        elif kind == "tan":
            f = lambda t: scale * math.tan(t)
            a, b = -d["left"] / 10, d["width"] / 10
        elif kind == "poly-exp":
            f = lambda t: t**n * math.exp(rate * t)
        elif kind == "exp-cos":
            f = lambda t: math.exp(rate * t) * math.cos(c * t)
        elif kind == "sin-cos":
            f = lambda t: math.sin(c * t) ** k * math.cos(c * t) ** n
        else:
            f = lambda t: math.tan(c * t) ** k / math.cos(c * t) ** n
            a, b = -math.pi / (4 * c), math.pi / (4 * c)
        return [quad(f, a, b, epsabs=1e-10, epsrel=1e-10)[0] / (b - a)]
    if recipe_id.startswith("partial-"):
        # Solve for the coefficients at independent off-pole evaluation points.
        expression, _ = calculus.partial_expression(d)
        points = (sp.Rational(101, 10), sp.Rational(113, 10), sp.Rational(127, 10))
        a, b, c = d["roots"]
        if d["kind"] == "distinct":
            basis = [1 / (calculus.x - root) for root in (a, b, c)]
        elif d["kind"] == "repeated":
            basis = [1 / (calculus.x - a) ** power for power in (1, 2, 3)]
        else:
            q = (calculus.x - d["h"]) ** 2 + d["k"]
            basis = [1 / (calculus.x - a), calculus.x / q, 1 / q]
        matrix = sp.Matrix(
            [[v.subs(calculus.x, point) for v in basis] for point in points]
        )
        rhs = sp.Matrix([expression.subs(calculus.x, point) for point in points])
        return [float(v) for v in matrix.inv() * rhs]
    if recipe_id.startswith("laplace-"):
        # Recover f from the displayed transform with a separate symbolic solver.
        _, transform = laplace.expressions(d)
        t = sp.Symbol("t", positive=True)
        recovered = sp.inverse_laplace_transform(transform, laplace.s, t)
        return [float(recovered.subs(t, d["point"]).evalf())]
    if recipe_id.startswith("normal-"):
        z = (d["mean"] - d["mu"]) * math.sqrt(d["n"]) / d["sigma"]
        p = math.erfc((-z if d["tail"] == "left" else z) / math.sqrt(2)) / 2
        return [z, p, "rechaza" if p <= d["alpha"] else "no se rechaza"]
    if recipe_id.startswith("chi-square"):
        observed = d["observed"]
        total = sum(sum(row) for row in observed)
        rowtotals = [sum(row) for row in observed]
        coltotals = [sum(row[j] for row in observed) for j in range(3)]
        chi = sum(
            (observed[i][j] - rowtotals[i] * coltotals[j] / total) ** 2
            / (rowtotals[i] * coltotals[j] / total)
            for i in range(2)
            for j in range(3)
        )
        p = float(gammaincc((2 - 1) * (3 - 1) / 2, chi / 2))
        return [chi, p, "rechaza" if p <= d["alpha"] else "no se rechaza"]
    if recipe_id == "correlation":
        columns = list(zip(*d["data"]))

        def corr(a, b):
            ma, mb = sum(a) / len(a), sum(b) / len(b)
            return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(
                sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)
            )

        return [corr(columns[i], columns[j]) for i in range(3) for j in range(i + 1, 3)]
    if recipe_id == "discrete-moments":
        a, b, c, e, f, g = d["coefficients"]
        items = [
            (x, y, a * x * x + b * y * y + c * x * y + e * x + f * y + g)
            for x in range(d["xmin"], d["xmin"] + d["xwidth"] + 1)
            for y in range(d["ymin"], d["ymin"] + d["ywidth"] + 1)
        ]
        total = sum(w for _, _, w in items)

        def expectation(fn):
            return sum(fn(x, y) * w for x, y, w in items) / total

        ex, ey = expectation(lambda x, y: x), expectation(lambda x, y: y)
        exy, ex2, ey2 = (
            expectation(lambda x, y: x * y),
            expectation(lambda x, y: x * x),
            expectation(lambda x, y: y * y),
        )
        vx, vy, cov = ex2 - ex * ex, ey2 - ey * ey, exy - ex * ey
        return [
            1 / total,
            ex,
            ey,
            exy,
            ex2,
            ey2,
            vx,
            vy,
            cov,
            math.sqrt(vx),
            math.sqrt(vy),
            cov / math.sqrt(vx * vy),
        ]
    raise AssertionError("Missing mathematical oracle for " + recipe_id)


class RecipeMathematicsTests(unittest.TestCase):
    def test_every_exported_answer_across_seeds(self):
        for seed in (0, 42, 98765):
            bank = build_bank(
                make_families(count=3), title="Mathematical verification", seed=seed
            )
            self.assertEqual(len(bank.questions), len(CATALOG) * 3)
            for question in bank.questions:
                with self.subTest(seed=seed, question=question.id):
                    d = question.parameters["inputs"]
                    self.assertTrue(CATALOG[question.family_id].accept(d))
                    expected = expected_answers(question.family_id, d)
                    exported = parse_answers(question.text)
                    self.assertEqual(len(exported), len(expected))
                    for field, answer in zip(exported, expected):
                        if isinstance(answer, str):
                            self.assertEqual(field.answer, answer)
                        else:
                            self.assertTrue(math.isfinite(float(field.answer)))
                            self.assertAlmostEqual(
                                float(field.answer),
                                answer,
                                delta=max(1e-7, abs(answer) * 2e-8),
                            )
                    self.assertTrue(question.feedback.strip())

    def test_homogeneous_discriminants_and_resonant_forcing(self):
        for b, c in ((-3, 2), (2, 1), (0, 4)):
            solution = de.homogeneous_solution(b, c, 2, -1)
            self.assertEqual(
                sp.simplify(
                    sp.diff(solution, de.x, 2)
                    + b * sp.diff(solution, de.x)
                    + c * solution
                ),
                0,
            )
            self.assertEqual(sp.simplify(solution.subs(de.x, 0)), 2)
            self.assertEqual(sp.simplify(sp.diff(solution, de.x).subs(de.x, 0)), -1)
        for b, c, k in ((1, 2, 1), (-3, 2, 1), (-2, 1, 1)):
            d = dict(b=b, c=c, k=k, amplitude=3, y0=2, y1=-1, point=1.2)
            solution = de.ode_solution(d, True)
            residual = (
                sp.diff(solution, de.x, 2)
                + b * sp.diff(solution, de.x)
                + c * solution
                - 3 * sp.exp(k * de.x)
            )
            self.assertEqual(sp.simplify(residual), 0)
            self.assertEqual(sp.simplify(solution.subs(de.x, 0)), 2)
            self.assertEqual(sp.simplify(sp.diff(solution, de.x).subs(de.x, 0)), -1)

    def test_original_recurrence_examples(self):
        for d, expected in (
            (dict(initial=9, a=4, b=3, n=6), 40959),
            (dict(initial=8, a=-5, b=-17, n=3), -1357),
        ):
            self.assertEqual(CATALOG["recurrence"].solve(d).answers[0][1], expected)

    def test_all_supported_trig_powers_and_log_domains(self):
        for kind in ("sin-cos", "tan-sec"):
            for k in range(5):
                for n in range(5):
                    d = dict(
                        kind=kind,
                        scale=2,
                        denominator=3,
                        n=n,
                        k=k,
                        frequency=2,
                        rate=-1,
                        p=-2,
                        q=3,
                        left=1,
                        width=2,
                    )
                    answer = calculus.average_solve(d).answers[0][1]
                    self.assertAlmostEqual(
                        answer, expected_answers("average-" + kind, d)[0], delta=1e-8
                    )
        for p in (-5, -1, 1, 5):
            d = dict(
                kind="log",
                scale=2,
                denominator=3,
                n=1,
                k=2,
                frequency=2,
                rate=-1,
                p=p,
                q=-3,
                left=1,
                width=2,
            )
            _, primitive, a, b = calculus.average_expression(d)
            self.assertLess(a, b)
            self.assertGreater(p * a + d["q"], 0)
            self.assertGreater(p * b + d["q"], 0)
            self.assertAlmostEqual(
                calculus.average_solve(d).answers[0][1],
                expected_answers("average-log", d)[0],
                places=8,
            )

    def test_financial_cashflow_and_zero_interest(self):
        for principal, rate, periods in ((10000, 0.01, 24), (10000, 0, 10)):
            rows = finance.amortization_rows(principal, rate, periods)
            self.assertAlmostEqual(rows[-1][-1], 0, places=7)
            self.assertAlmostEqual(sum(row[4] for row in rows), principal, places=7)
            self.assertAlmostEqual(
                sum(row[3] / (1 + rate) ** row[0] for row in rows), principal, places=7
            )
        with self.assertRaises(ValueError):
            finance.loan_payment(100, -0.1, 12)

    def test_known_statistical_tail_and_degrees_of_freedom(self):
        d = dict(mu=0, sigma=1, n=100, mean=0.2, alpha=0.05, tail="right")
        self.assertAlmostEqual(
            CATALOG["normal-right"].solve(d).answers[1][1], 0.022750131948, places=10
        )
        d["tail"] = "left"
        self.assertAlmostEqual(
            CATALOG["normal-left"].solve(d).answers[1][1], 0.977249868052, places=10
        )
        chi = CATALOG["chi-square"].solve(
            dict(observed=[[30, 10, 20], [10, 30, 20]], alpha=0.05)
        )
        self.assertAlmostEqual(chi.answers[0][1], 20)
        self.assertAlmostEqual(chi.answers[1][1], math.exp(-10))
        self.assertEqual(chi.answers[2][1], "rechaza")


if __name__ == "__main__":
    unittest.main()

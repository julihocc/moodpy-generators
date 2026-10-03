"""Small adapter between pure educational recipes and MoodPy's bank engine."""

import html
from dataclasses import dataclass
from typing import Any, Callable, Dict, Tuple, Union

import numpy as np
from moodpy import Generator, QuestionFamily
from moodpy.tools import NM, STxt

Inputs = Dict[str, Any]
Answer = Union[float, int, str]


@dataclass(frozen=True)
class Problem:
    prompt: str
    answers: Tuple[Tuple[str, Answer], ...]
    solution: str


@dataclass(frozen=True)
class Recipe:
    id: str
    title: str
    category: str
    sample: Callable[[np.random.Generator], Inputs]
    solve: Callable[[Inputs], Problem]
    accept: Callable[[Inputs], bool] = lambda _: True

    def family(self, count: int = 3) -> QuestionFamily:
        def factory(rng):
            gen = Generator()
            gen.lambdas = {"inputs": lambda _: self.sample(rng)}
            gen.requirements = [lambda: self.accept(gen.parameters["inputs"])]
            return gen

        def render(gen):
            problem = self.solve(gen.parameters["inputs"])
            fields = []
            solutions = []
            for label, answer in problem.answers:
                field = (
                    STxt(answer)
                    if isinstance(answer, str)
                    else NM(answer, round_zero=True)
                )
                fields.append("<p>{}: {}</p>".format(html.escape(label), field))
                solutions.append(
                    "<p>{}: {}</p>".format(html.escape(label), html.escape(str(answer)))
                )
            gen.set_exercise(problem.prompt + "".join(fields), template=False)
            gen.set_feedback(problem.solution + "".join(solutions), template=False)

        return QuestionFamily(
            self.id, self.title, self.category, count, factory, render, (self.id,)
        )


def integer(rng, low, high):
    """Sample inclusive integer bounds and return a JSON-native int."""
    return int(rng.integers(low, high + 1))


def nonzero(rng, bound=5):
    # A finite choice avoids a second, unbounded rejection loop inside sampling.
    return int(rng.choice(list(range(-bound, 0)) + list(range(1, bound + 1))))


def table(headers, rows):
    head = (
        "<tr>"
        + "".join("<th>{}</th>".format(html.escape(str(h))) for h in headers)
        + "</tr>"
    )
    body = "".join(
        "<tr>"
        + "".join("<td>{}</td>".format(html.escape(str(v))) for v in row)
        + "</tr>"
        for row in rows
    )
    return "<table>" + head + body + "</table>"

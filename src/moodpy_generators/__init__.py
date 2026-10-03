"""Reviewed replacements for the legacy MoodPy notebook topics."""

from . import algebra, calculus, differential_equations, finance, laplace, statistics
from .common import Problem, Recipe

__version__ = "0.1.0"
RECIPES = (
    algebra.RECIPES
    + finance.RECIPES
    + differential_equations.RECIPES
    + calculus.RECIPES
    + laplace.RECIPES
    + statistics.RECIPES
)
CATALOG = {recipe.id: recipe for recipe in RECIPES}


def make_families(ids=None, count=3):
    """Select stable family IDs; None selects every migrated topic."""
    selected = list(CATALOG) if ids is None else list(ids)
    if not selected:
        raise ValueError("select at least one recipe")
    if len(set(selected)) != len(selected):
        raise ValueError("recipe IDs must be distinct")
    unknown = set(selected) - set(CATALOG)
    if unknown:
        raise ValueError("unknown recipe IDs: " + ", ".join(sorted(unknown)))
    return [CATALOG[recipe_id].family(count) for recipe_id in selected]


__all__ = ["CATALOG", "RECIPES", "Problem", "Recipe", "make_families"]

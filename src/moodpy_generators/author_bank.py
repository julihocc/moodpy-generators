"""Portable entry point; also runs from a bundle's flat sources directory."""

import importlib.util
import sys
from pathlib import Path


def main():
    # MoodPy copies source files by basename. Load those preserved modules as a
    # package so regeneration uses the exported recipes, even without installing
    # moodpy-generators separately. MoodPy, NumPy, SciPy and SymPy are still needed.
    directory = Path(__file__).resolve().parent
    spec = importlib.util.spec_from_file_location(
        "moodpy_generators",
        directory / "__init__.py",
        submodule_search_locations=[str(directory)],
    )
    package = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = package
    spec.loader.exec_module(package)
    from moodpy_generators.cli import main as run

    run()


if __name__ == "__main__":
    main()

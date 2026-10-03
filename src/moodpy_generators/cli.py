"""Generate a reviewable bank from migrated notebook recipes."""

import argparse
import json
import platform
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np
import scipy
import sympy
from moodpy import build_bank

from . import CATALOG, __version__, make_families


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="list verified recipe IDs")
    parser.add_argument("--families", nargs="+", help="stable recipe IDs; default: all")
    parser.add_argument(
        "--count", type=int, default=None, help="variants per family; default: 3"
    )
    parser.add_argument("--seed", type=int, default=None, help="bank seed; default: 42")
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--manifest", type=Path, help="restore an exported bank configuration"
    )
    parser.add_argument("--brief", type=Path, help="educator's reviewed quiz brief")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if args.list:
        for recipe in CATALOG.values():
            print("{}\t{}\t{}".format(recipe.id, recipe.title, recipe.category))
        return
    if args.output is None:
        parser.error("--output is required when generating a bank")
    title, seed, attempts = "Generadores docentes migrados", 42, 10000
    try:
        if args.manifest:
            manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
            if manifest.get("format") != "moodpy-bank-v1":
                parser.error("manifest must be a MoodPy bank manifest")
            families = [
                replace(CATALOG[f["id"]].family(), count=f["count"])
                for f in manifest["families"]
            ]
            title, seed, attempts = (
                manifest["title"],
                manifest["seed"],
                manifest["max_attempts"],
            )
            if args.families:
                families = make_families(args.families, args.count or 3)
        else:
            families = make_families(
                args.families, args.count if args.count is not None else 3
            )
        if args.count is not None:
            families = [replace(family, count=args.count) for family in families]
        if args.seed is not None:
            seed = args.seed
        brief = args.brief
        if brief is not None and not brief.is_file():
            parser.error("--brief must refer to an existing file")
        bank = build_bank(families, title=title, seed=seed, max_attempts=attempts)
        source_dir = Path(__file__).resolve().parent
        versions = {
            "python": platform.python_version(),
            "moodpy_generators": __version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "sympy": sympy.__version__,
        }
        wrapper = source_dir / "author_bank.py"
        brief = brief or source_dir / "brief.md"
        with tempfile.TemporaryDirectory() as temporary:
            runtime = Path(temporary) / "recipe-runtime.json"
            runtime.write_text(json.dumps(versions, indent=2) + "\n", encoding="utf-8")
            sources = [
                wrapper,
                *sorted(p for p in source_dir.glob("*.py") if p != wrapper),
                brief,
                runtime,
            ]
            if brief.name != "brief.md":
                canonical_brief = Path(temporary) / "brief.md"
                canonical_brief.write_bytes(brief.read_bytes())
                sources.append(canonical_brief)
            paths = bank.export_bundle(
                args.output, source_files=sources, overwrite=args.overwrite
            )
    except (ValueError, KeyError, OSError) as error:
        parser.error(str(error))
    print("{} preguntas; semilla {}.".format(len(bank.questions), bank.seed))
    print(
        "XML: {}\nVista docente: {}\nZIP: {}".format(
            paths.xml, paths.preview, paths.archive
        )
    )
    print(
        "Versiones: Python {}; generadores {}; NumPy {}; SciPy {}; SymPy {}.".format(
            platform.python_version(),
            __version__,
            np.__version__,
            scipy.__version__,
            sympy.__version__,
        )
    )
    print(
        "Validación local completada. La importación en Moodle requiere una prueba real."
    )


if __name__ == "__main__":
    main()

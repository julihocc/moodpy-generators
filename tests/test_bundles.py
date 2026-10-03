"""Exercise the public bank API, portable CLI, and source regeneration."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

from moodpy import BankValidationError, Generator, build_bank
from moodpy.bank import parse_answers
from moodpy_generators import CATALOG, make_families


class BundleTests(unittest.TestCase):
    def test_import_has_no_authoring_side_effects(self):
        with tempfile.TemporaryDirectory() as temporary:
            result = subprocess.run(
                [sys.executable, "-c", "import moodpy_generators"],
                cwd=temporary,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "")
            self.assertEqual(list(Path(temporary).iterdir()), [])

    def test_all_topics_reproduce_and_share_preview_snapshots(self):
        families = make_families(count=2)
        bank = build_bank(families, title="Todos los temas", seed=47)
        self.assertTrue(bank.validate().valid)
        self.assertEqual(
            bank.questions, build_bank(families, title=bank.title, seed=47).questions
        )
        xml = ET.fromstring(bank.to_xml())
        questions = xml.findall("./question[@type='cloze']")
        self.assertEqual(len(questions), 2 * len(CATALOG))
        self.assertEqual(
            len(xml.findall("./question[@type='category']")),
            len(set(q.category for q in bank.questions)),
        )
        preview = bank.to_preview()
        self.assertEqual(
            preview.count('class="blank"'),
            sum(len(parse_answers(q.text)) for q in bank.questions),
        )
        for saved, exported in zip(bank.questions, questions):
            self.assertEqual(exported.findtext("name/text"), saved.title)
            self.assertEqual(
                exported.findtext("questiontext/text").strip(), saved.text.strip()
            )
            self.assertEqual(
                exported.findtext("generalfeedback/text").strip(),
                saved.feedback.strip(),
            )
            self.assertIn(saved.feedback, preview)
        self.assertEqual(
            bank.questions, build_bank(families, title=bank.title, seed=47).questions
        )

    def test_family_order_counts_and_global_rng_are_independent(self):
        families = make_families(
            ["cramer-3", "normal-left", "laplace-poly-exp"], count=3
        )
        before = np.random.get_state()
        original = build_bank(families, title="Independencia", seed=21)
        after = np.random.get_state()
        np.testing.assert_array_equal(before[1], after[1])
        self.assertEqual(before[2:], after[2:])
        changed = [replace(families[2], count=5), families[1], families[0]]
        expanded = build_bank(changed, title="Independencia", seed=21)
        by_id = {q.id: q for q in expanded.questions}
        for question in original.questions:
            self.assertEqual(question, by_id[question.id])

    def test_cli_sources_regenerate_without_installed_generator_package(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            brief = folder / "educator-brief.md"
            brief.write_text(
                "# Decisiones\nIdioma: español; revisión representativa pendiente.\n",
                encoding="utf-8",
            )
            output, regenerated = folder / "bank", folder / "regenerated"
            command = [
                sys.executable,
                "-m",
                "moodpy_generators",
                "--seed",
                "99",
                "--count",
                "2",
                "--families",
                "ode-exponential",
                "normal-left",
                "cramer-3",
                "--brief",
                str(brief),
                "--output",
                str(output),
            ]
            result = subprocess.run(
                command,
                cwd=folder,
                env=os.environ.copy(),
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                (output / "sources" / brief.name).read_bytes(), brief.read_bytes()
            )
            manifest = json.loads((output / "manifest.json").read_text())
            self.assertEqual(len(manifest["questions"]), 6)
            self.assertIn(
                "sympy",
                json.loads((output / "sources" / "recipe-runtime.json").read_text()),
            )
            self.assertIn("sources/author_bank.py", (output / "README.md").read_text())
            # The wrapper explicitly imports the copied source package, regardless
            # of whether another moodpy-generators installation is on sys.path.
            source_init = output / "sources" / "__init__.py"
            source_init.write_text(
                source_init.read_text()
                + "\nassert __file__.startswith("
                + repr(str(output / "sources"))
                + ")\n"
            )
            regen = [
                sys.executable,
                str(output / "sources" / "author_bank.py"),
                "--manifest",
                str(output / "manifest.json"),
                "--output",
                str(regenerated),
            ]
            result = subprocess.run(regen, cwd=folder, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                (output / "bank.xml").read_bytes(),
                (regenerated / "bank.xml").read_bytes(),
            )
            self.assertEqual(
                (output / "preview.html").read_bytes(),
                (regenerated / "preview.html").read_bytes(),
            )
            result = subprocess.run(command, cwd=folder, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("exist", result.stderr)
            ET.parse(output / "bank.xml")

    def test_cli_unknown_family_does_not_write_partial_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "bad"
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "moodpy_generators",
                    "--families",
                    "missing-family",
                    "--output",
                    str(output),
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("unknown recipe", result.stderr)
            self.assertFalse(output.exists())

    def test_constraints_and_duplicates_have_bounded_contextual_errors(self):
        original = CATALOG["cramer-2"].family()

        def factory(rng):
            gen = Generator()
            gen.lambdas = {
                "inputs": lambda _: {"matrix": [[1, 2], [2, 4]], "rhs": [1, 2]}
            }
            gen.requirements = [lambda: False]
            return gen

        with self.assertRaisesRegex(BankValidationError, "cramer-2.*variant 1"):
            build_bank(
                [replace(original, generator_factory=factory)],
                title="Rejected",
                seed=0,
                max_attempts=3,
            )
        single = replace(
            CATALOG["recurrence"], sample=lambda _: dict(initial=9, a=4, b=3, n=6)
        ).family(2)
        with self.assertRaisesRegex(BankValidationError, "recurrence.*variant 2"):
            build_bank([single], title="Repeated", seed=0, max_attempts=3)

    def test_selection_validation(self):
        for ids in ([], ["recurrence", "recurrence"], ["does-not-exist"]):
            with self.assertRaises(ValueError):
                make_families(ids)


if __name__ == "__main__":
    unittest.main()

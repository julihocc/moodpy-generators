"""Audit every preserved notebook without executing legacy code."""

import hashlib
import json
import unittest
from pathlib import Path

import nbformat

from moodpy_generators import CATALOG

ROOT = Path(__file__).resolve().parents[1]


class ArchiveTests(unittest.TestCase):
    def test_inventory_is_complete_and_original_content_is_preserved(self):
        catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        entries = catalog["entries"]
        self.assertEqual(len(entries), 88)  # 87 notebooks and the original README.
        self.assertEqual(len({e["original"] for e in entries}), len(entries))
        expected_paths = {e["path"] for e in entries}
        actual_paths = {
            p.relative_to(ROOT).as_posix()
            for p in (ROOT / "archive").rglob("*")
            if p.is_file()
        }
        self.assertEqual(actual_paths, expected_paths)
        recipes = set()
        source_by_path = {}
        for entry in entries:
            with self.subTest(path=entry["path"]):
                path = ROOT / entry["path"]
                normalized = path.read_bytes().replace(b"\r\n", b"\n")
                self.assertEqual(
                    hashlib.sha256(normalized).hexdigest(), entry["normalized_sha256"]
                )
                self.assertIn(
                    entry["status"], ("migrated", "scratch", "scaffold", "metadata")
                )
                for recipe_id in entry["recipes"]:
                    self.assertIn(recipe_id, CATALOG)
                    recipes.add(recipe_id)
                if entry["status"] == "migrated":
                    self.assertTrue(entry["recipes"])
                self.assertTrue(entry["reason"])
                if path.suffix == ".ipynb":
                    notebook = nbformat.read(path, as_version=4)
                    nbformat.validate(notebook)
                    source_by_path[entry["path"]] = "\n\n".join(
                        cell.source
                        for cell in notebook.cells
                        if cell.cell_type == "code"
                    )
        self.assertEqual(
            recipes,
            set(CATALOG),
            "Every migrated topic must have a traceable original.",
        )
        for entry in entries:
            if "duplicate_code_of" in entry:
                self.assertEqual(
                    source_by_path[entry["path"]],
                    source_by_path[entry["duplicate_code_of"]],
                )


if __name__ == "__main__":
    unittest.main()

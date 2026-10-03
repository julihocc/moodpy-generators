# Working on the generator recipes

Read README.md, CATALOG.md, and catalog.json first. Use the Python recipes under
src/moodpy_generators for current authoring. Read archived notebooks as historical
sources; do not execute them automatically.

When integrated into MoodPy, follow ../AGENTS.md and ../docs/authoring-guide.md for
collaborative authoring. Record decisions in brief.md, review representative
questions, preserve stable family IDs, and increase counts only after review.

For maintenance:

- Keep sampling, mathematical solving, and rendering separate. Use only the
  injected NumPy generator; no global seeds or unbounded inner retry loops.
- Preserve the archive's original bytes and filenames, including local edits.
  catalog.json is the provenance inventory; CATALOG.md is its readable index.
- Add an independent mathematical oracle when adding a recipe. XML parsing alone
  cannot verify an answer. Verify exported fields and student-facing input values.
- Run the unittest suite and the portable CLI against an installed wheel. Check
  source regeneration from outside the checkout and archive completeness.
- Regenerate CATALOG.md with tools/build_catalog.py after catalog changes.
- Distinguish local mathematical/XML validation from a real Moodle import.

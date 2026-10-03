# MoodPy generators

Python recipes for the question topics in the original teaching notebooks. There
are **31 runnable families** covering proportions, Cramer's rule, recurrences,
equilibrium, investments, loans, differential equations, integration, partial
fractions, inverse Laplace transforms, and statistics.

The [catalog](CATALOG.md) maps all **87 original notebooks** to their replacements
or identifies them as scratch work or unfinished templates. Originals remain in
`archive/`, including notebook outputs and duplicate checkpoints. The machine
inventory in `catalog.json` records original paths, provenance hashes, and reasons
for each disposition. Archived notebooks require historical environments and are
not the runnable interface.

## Install and check the environment

From the containing MoodPy repository, with Python 3.8 or later:

```bash
python -m venv .venv
# Linux/macOS/WSL; on Windows use .venv\Scripts\activate
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install . './generators[test]'
python -c "from moodpy import build_bank, QuestionFamily; import moodpy_generators"
python -m moodpy_generators --list
```

Install this checkout of MoodPy first: older packages named 3.0.1 may predate the
bank API. For a standalone clone of this generator repository, install the current
MoodPy checkout separately, then run `python -m pip install '.[test]'` here.
SymPy and SciPy supply symbolic mathematics and statistical distributions; Sage,
notebook execution, obsolete MoodPy modules, and machine-specific paths are not
required. Importing the package produces no bank or filesystem output.

## Author and review a quiz

Use MoodPy's [canonical authoring workflow](../docs/authoring-guide.md) when this
repository is checked out under MoodPy. Establish the learning objectives, learner
level, language, selected topics, counts, parameter bounds, tolerances, and feedback
expectations. Save those decisions in a `brief.md` and review representative
questions together before increasing counts. The included default brief explicitly
marks educator review as pending.

```bash
python -m moodpy_generators --seed 42 --count 3 \
  --families cramer-2 logistic normal-left --brief path/to/brief.md \
  --output reviewed-bank
python -m moodpy_generators --seed 42 --count 30 \
  --families cramer-2 logistic normal-left --brief path/to/brief.md \
  --output final-bank
```

Keeping family IDs and the seed preserves the reviewed first variants when counts
increase. Without `--families`, every migrated topic is included. Every family uses
its injected NumPy RNG. Singular matrices, invalid normalization, and unsuitable
chi-square tables are rejected by MoodPy's bounded constraint engine. Duplicate
rendered questions count toward the retry limit. Small finite parameter spaces can
be exhausted; choose reasonable counts or widen the recipe's bounds explicitly.

For Python composition:

```python
from moodpy import build_bank
from moodpy_generators import make_families

bank = build_bank(make_families(["cramer-3", "partial-quadratic"], count=10),
                  title="Álgebra", seed=42)
bank.validate().raise_for_errors()
```

Each topic module separates sampling, mathematical solution, and rendering. Adapt
the `sample` function's explicit bounds and the `solve` function's educational text,
keeping the recipe ID stable. The shared adapter handles answer fields, feedback,
and literal mathematical braces. Default prompts are Spanish. Numerical answers
use 0.1% relative tolerance, with absolute 0.00001 near zero; short answers are
case insensitive. Financial questions use nominal annual rates, periodic
compounding, and payments at period end without intermediate rounding.

## Deliver and regenerate

The CLI exports `bank.xml`, a teacher `preview.html`, `manifest.json`, all Python
recipe modules, the brief, runtime dependency versions, import instructions, and
`bundle.zip`. Custom-named briefs are preserved and also copied as `brief.md`.
Exports refuse overwrites; `--overwrite` replaces only managed bundle files.

From the delivered bank directory, in an environment with the recorded MoodPy,
NumPy, SciPy, and SymPy versions:

```bash
python sources/author_bank.py --manifest manifest.json --output regenerated-bank
```

The portable entry point loads the copied recipe modules. A separate installation
of `moodpy-generators` is unnecessary for regeneration. Unchanged sources and
dependencies reproduce the same XML and preview. The manifest records family IDs,
counts, input snapshots, seed, and source hashes; `sources/recipe-runtime.json`
adds SymPy, SciPy, and generator-package versions.

## Verification

From the containing MoodPy checkout:

```bash
python -m unittest discover -s generators/tests -v
python -m moodpy_generators --seed 42 --count 3 --output /tmp/generator-review
```

From this standalone repository, use `python -m unittest discover -s tests -v`.
The tests check all topics against independent mathematical algorithms across
multiple seeds, exact counts, rendered-answer parsing, preview/XML agreement,
reproducibility, RNG independence, exhausted generation, overwrite protection,
source preservation, exported-source regeneration, and every notebook's schema.
There are explicit regressions for all homogeneous-ODE discriminants, forced-ODE
resonance, zero-interest loans, chi-square degrees of freedom, and normal tails.
The containing repository's generator CI builds and tests an installed wheel on
Python 3.8–3.14; it does not depend on executing archived notebooks.

Python tests and XML parsing do **not** establish a successful Moodle import. Follow the
containing repository's [Moodle import checklist](../docs/moodle-import-checklist.md)
for actual grading and interface checks. The containing repository's Moodle matrix
is configured to test the four core recipes and all 31 migrated families on Moodle
4.5 LTS and 5.0–5.2. [Recorded local Moodle tests](../docs/moodle-compat-results/2026-10-03/README.md)
passed on all four branch snapshots with every migrated family: 101 questions and
266 fields per version including the core recipes. Exact commits, runtime versions,
and PHPUnit reports are retained. Browser import and visual checks remain manual;
publishing also requires the compatibility CI jobs to pass.

## Migration decisions

- Historical multiple-choice exercises now use numerical or short-answer Cloze
  fields for the same question topics, compatible with the current bank API.
- Duplicate checkpoints share one implementation. Misleading filenames are mapped
  by actual content: P105 contains logistic code; the `ColaDerecha` test copies
  state left-tail alternatives; the correlation notebook also contains a copied
  contingency generator. The catalog explains each case.
- Chi-square independence uses (rows−1)(columns−1) degrees of freedom and expected
  counts of at least five. A nonsignificant hypothesis result is "no se rechaza".
- Integral intervals stay in real domains, tangent/secant intervals avoid poles,
  and financial schedules reach a zero final balance. Feedback uses current inputs.
- The correlation helper becomes an explicit Pearson-correlation matrix recipe.
  The two fixed recurrence calculations become one parameterized recurrence family.
- Empty finance/Laplace templates and exploratory notebooks stay classified as
  unfinished or scratch references. Their filenames do not imply implemented
  question content. Historical plots and external video embeds remain archived;
  migrated questions provide mathematical prompts and worked teacher feedback.

Mathematical APIs follow the [SymPy integral documentation](https://docs.sympy.org/latest/modules/integrals/integrals.html)
and [SciPy chi-square documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.chi2_contingency.html).

# Tests

Run everything from the repository root with `PYTHONPATH=src`. Install the test tools with `uv sync --all-extras` (the versions `uv.lock` pins; `tests/webapp_api` needs the `webapp` extra).

## Test directories

"CI" is `.github/workflows/ci-pipeline.yml`, which runs on every pull request to master. "pre-push" is the `core-tests` step in `hk.pkl`.

| Directory | Covers | Run by |
| --- | --- | --- |
| `tests/unit/data` | Reading and phrase data policy: defaults, kept and removed readings, `phrases.txt` format, generated tables in `outputs/` and `docs/DUOYINZI_DICTIONARY.md` up to date | CI, pre-push, release |
| `tests/unit/generation`, `font`, `tables` | Font builder, pinyin glyph placement and scale, cmap and GSUB table generation | CI, pre-push, release |
| `tests/unit/cli`, `config`, `utils`, `scripts`, `tools` | CLI arguments and console script, font config, pinyin and shell utilities, `scripts/check_pr_title.py`, `tools/make_duoyinzi_dictionary.py` | CI, pre-push, release |
| `tests/security` | Shell command execution and path validation reject injection | CI, pre-push |
| `tests/performance` | `pytest-benchmark` baselines | CI (`--benchmark-only`) |
| `tests/integration/test_built_font_gsub.py` | GSUB of the built fonts parses and `aalt` covers every homograph | CI and release, through `scripts/check-built-fonts.sh` |
| `tests/integration/test_complete_pipeline.py` | Pipeline runs with external tools mocked | Not run by CI |
| `tests/webapp_api` | Font Studio backend: API routes, project store, glyph catalog, preview parity | CI, in the test job |

"release" is the unit test step in `.github/workflows/release.yml`. `tests/conftest.py` and `tests/fixtures/` hold shared fixtures.

## Commands

```bash
# Unit tests (what CLAUDE.md and the release workflow run)
PYTHONPATH=src python -m pytest tests/unit -q

# Unit tests with coverage, as CI runs them
PYTHONPATH=src python -m pytest tests/unit/ --cov=src/mengshen --cov-fail-under=62

# One file, or one test by name
PYTHONPATH=src python -m pytest tests/unit/cli/test_main.py -q
PYTHONPATH=src python -m pytest tests/unit/data -k unattested -q

# Security tests
PYTHONPATH=src python -m pytest tests/security/ -v

# What the pre-push hook runs
PYTHONPATH=src python -m pytest tests/unit/ tests/security/ -x --tb=short
```

The coverage floor is set only in CI, not in `pytest.ini`, so a run of one file does not fail on coverage.

## Integration tests

`pytest.ini` points pytest at the whole `tests` folder, so a bare `python -m pytest` also runs `tests/integration`.
`tests/integration` writes the tracked `tmp/json/alphabet_for_pinyin_han_serif.json` again. Run `git status` afterwards and, if it changed, restore it with `git checkout -- tmp/json`.

`tests/integration/test_built_font_gsub.py` needs built fonts in `outputs/` (or `MENGSHEN_FONT_DIR`) and skips without them.
Run it through `scripts/check-built-fonts.sh [han_serif|handwritten]`, which treats a missing font or a skipped test as a failure and also runs yomilint.

## Data-policy tests

The tests in `tests/unit/data` pin the reading policy for `overwrite.txt` and `phrases.txt`. Three fixtures record decisions with a reason per line: `aligned_defaults.tsv` and `kept_added_defaults.tsv` (read by `test_unattested_defaults.py`) and `unattested_kept_readings.tsv` (read by `test_unattested_readings.py`).
The rule table in the root `CLAUDE.md` says which rule each test enforces.

## Markers

`pytest.ini` runs with `--strict-markers` and defines `unit`, `integration`, `security`, `performance`, `characterization`, `slow` and `requires_external_tools`. Select with `-m`, for example `-m "not slow"`.

## yomilint

`tools/yomilint` has its own tests and workflow (`.github/workflows/yomilint.yml`); see [tools/yomilint/README.md](../tools/yomilint/README.md).

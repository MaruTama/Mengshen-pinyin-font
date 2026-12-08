# How to make pinyin-font

What the font covers, its base fonts and its format constraints are in [FONT_SPEC.md](../spec/FONT_SPEC.md).

Run every command from the repository root unless a step says otherwise.

## Environment Requirements

### Tools (mise)

[mise](https://mise.jdx.dev/) 2026.12.4 or later installs the tools `.mise.toml` lists: Python (the version in `.python-version`), uv, hk, Node.js, cspell and markdownlint-cli. CI installs the same versions from the same file with [jdx/mise-action](https://github.com/jdx/mise-action).

```bash
mise install
```

Older mise releases fail to verify the GitHub attestation of the uv release, and `min_version` in `.mise.toml` stops them. Update mise first (`brew upgrade mise` or `mise self-update`).

Two things stay outside mise:

- Python packages, including Ruff, ty, pytest, actionlint, shellcheck and zizmor: `uv.lock` (Setup step 2).
- otfcc-rs: `scripts/otfcc-rs.sh` (below).

mise points uv at the Python it installed (`UV_PYTHON`) and activates `.venv` in this directory once it exists.

### External Tool Installation

#### otfcc (otfcc-rs)

The font is dumped to JSON and rebuilt with the otfcc-compatible `otfccdump` / `otfccbuild` CLI.
[caryll/otfcc](https://github.com/caryll/otfcc) v0.10.4 corrupts large GSUB alternate lookups (aalt) when writing the table ([MaruTama/otfcc-rs#5](https://github.com/MaruTama/otfcc-rs/pull/5)), so the build uses the fixed Rust port [otfcc-rs](https://github.com/MaruTama/otfcc-rs) at a pinned release. Its CLI is the same as caryll otfcc v0.10.4.

`scripts/otfcc-rs.sh` prints the directory that holds the two tools. The first time, it downloads the pinned release (Linux x64 or macOS arm64) into `~/.cache/mengshen/otfcc-rs/` and checks the archive against the SHA-256 recorded in the script. `scripts/build-fonts.sh` calls it, and CI and the release workflow build the fonts with that script. To run a build step by hand, put the tools on `PATH`:

```shell
export PATH="$(scripts/otfcc-rs.sh):$PATH"
otfccbuild --version    # version 0.10.5
```

To move to another release, change `TAG` and the two SHA-256 values in `scripts/otfcc-rs.sh`. A new release can change the fonts, so compare the built fonts before and after.

On other platforms (an Intel Mac, Linux on arm64), build the same release from source and point `OTFCC_BIN` at it. Install Rust with [rustup](https://rustup.rs/); otfcc-rs's `rust-toolchain.toml` selects the toolchain. On Linux, `cc` is needed as the linker (on debian/ubuntu: `sudo apt-get install -y build-essential git`).

```shell
git clone https://github.com/MaruTama/otfcc-rs.git ~/otfcc-rs
cd ~/otfcc-rs
git checkout v0.10.5    # the tag scripts/otfcc-rs.sh --tag prints
cargo build --release --locked
export OTFCC_BIN="$HOME/otfcc-rs/target/release"
```

Homebrew's `otfcc-mac64` is caryll otfcc v0.10.4: do not build the fonts with it.

## Setup

### 1. Readings submodule

The readings come from the `res/pinyin-data` submodule. The build reads `res/pinyin-data/pinyin.txt`, and some tests read other files at the top of that folder. Fetch it after cloning:

```bash
git submodule update --init res/pinyin-data
```

pinyin-data has submodules of its own (`tools/phrase-pinyin-data`, `tools/python-pinyin`). Neither the build nor the tests read them, so `--recursive` is not needed. CI checks out with `submodules: recursive`, which fetches them as well.

### 2. Python dependencies and git hooks

```bash
mise run setup    # uv sync --all-extras, then hk install
```

`uv sync --all-extras` creates `.venv` with the versions `uv.lock` pins, the same ones CI installs (`uv sync --locked`). The extras are `dev` (test, lint and type-check tools), `webapp` (Font Studio) and `font-check` (what `scripts/check-built-fonts.sh` and `tools/yomilint` need). After changing a dependency in `pyproject.toml`, run `uv lock` and commit `uv.lock`; CI fails when the two disagree. release-please bumps the project's own version in `uv.lock` together with `pyproject.toml`.

### 3. Git hooks (hk)

`hk install` (run by `mise run setup`) installs the hooks. They use hk, cspell and markdownlint-cli from mise, and the Python tools from `.venv`.

A clone that used Lefthook before: run `lefthook uninstall` first. It removes Lefthook's scripts from `.git/hooks/`. Left in place they run on every commit, find no `lefthook.yml`, say so and check nothing.

The hooks are defined in [`hk.pkl`](../../hk.pkl), for [hk](https://hk.jdx.dev) 2.15 or later:

- pre-commit, on staged files: `lint-python` (Ruff: fixes, formats and restages, then stops on what is left), `type-check` and `type-check-yomilint` (ty), `workflow-lint` (actionlint and zizmor, when a workflow is staged), `shell-lint` (shellcheck, when a `*.sh` is staged), `spell-check` (cspell), `markdown-lint` (markdownlint, fixes and restages).
- pre-push: `core-tests` (`pytest tests/unit/ tests/security/`), `lint` (Ruff on the repository) and `security` (bandit).

Run a hook by hand with `hk run pre-commit` (add `--all` for every file, `--check` to change nothing), or one step with `hk run pre-push --step core-tests`. `HK=0 git commit` skips the hooks once; `hk validate` checks `hk.pkl`.

## Build

### With the build script

`scripts/build-fonts.sh` regenerates the mapping and pattern tables, dumps the base fonts and builds the fonts into `outputs/`. CI and the release workflow run the same script.

```bash
scripts/build-fonts.sh                # both styles
scripts/build-fonts.sh han_serif      # one style (or handwritten)
```

The dump of each base font is kept in `tmp/json/template_<style>/` (ignored by git, about 300 MB). The next build of the same font skips the dump and writes only the glyphs that changed. Delete the directory to start from a new dump.

### Step by step

These are the steps the script runs. Put otfcc-rs on `PATH` first (`export PATH="$(scripts/otfcc-rs.sh):$PATH"`).

#### 1. Regenerate the tables

`outputs/merged-mapping-table.txt`, the three `outputs/duoyinzi_*` tables and `docs/DUOYINZI_DICTIONARY.md` are generated and committed. Regenerate them after changing `overwrite.txt`, `phrases.txt` or `res/pinyin-data`, in this order (each step reads the output of the one before it):

```bash
# Readings: outputs/merged-mapping-table.txt (runs from its own folder)
(cd res/phonics/unicode_mapping_table && python make_unicode_pinyin_map_table.py)
# Phrase tables: outputs/duoyinzi_single.txt, duoyinzi_multi.json, duoyinzi_overlap.json
python res/phonics/duo_yin_zi/scripts/make_pattern_table.py
# docs/DUOYINZI_DICTIONARY.md (--check only reports whether it is stale)
python tools/make_duoyinzi_dictionary.py
```

After editing `phrases.txt`, also run `python res/phonics/duo_yin_zi/scripts/format_phrases.py` (`--check` only reports). The unit tests fail when a committed output is stale or `phrases.txt` is not formatted. Details: [unicode_mapping_table](../../res/phonics/unicode_mapping_table/README.md), [duo_yin_zi](../../res/phonics/duo_yin_zi/README.md).

#### 2. Dump the base fonts to JSON

Dumps each base font into `tmp/json/template_<style>/` with `otfccdump --format v2`: one JSON for the font and one file per glyph. It does nothing while the directory holds a dump of the same font by the same otfccdump, so it is safe to run before every build.

```bash
PYTHONPATH=src python -m mengshen.scripts.make_template_jsons --style han_serif
PYTHONPATH=src python -m mengshen.scripts.make_template_jsons --style handwritten
```

#### 3. Extract the letters for the pinyin

Only a fixed-width Latin font can be used for the pinyin.

```bash
PYTHONPATH=src python -m mengshen.scripts.retrieve_latin_alphabet --style han_serif
PYTHONPATH=src python -m mengshen.scripts.retrieve_latin_alphabet --style handwritten
```

#### 4. Build the fonts

```bash
PYTHONPATH=src python -m mengshen.cli.main -t han_serif     # outputs/Mengshen-HanSerif.ttf
PYTHONPATH=src python -m mengshen.cli.main -t handwritten   # outputs/Mengshen-Handwritten.ttf
```

`scripts/check-built-fonts.sh` checks the built fonts (the GSUB parses and every reading shows). CI runs it on each pull request and before a release.

## Tests

```bash
# Unit tests
PYTHONPATH=src python -m pytest tests/unit -q

# What CI runs (.github/workflows/ci-pipeline.yml)
PYTHONPATH=src python -m pytest tests/unit/ --cov=src/mengshen --cov-fail-under=62
PYTHONPATH=src python -m pytest tests/security/ -v
```

Changes to `overwrite.txt`, `phrases.txt` and `src/` start with a test that fails.

`tests/integration` writes the tracked `tmp/json/alphabet_for_pinyin_han_serif.json` again. After running it (or a bare `pytest`, which includes it), run `git status` and, if it changed, restore it with `git checkout -- tmp/json`.

## Code quality

- [Ruff](https://docs.astral.sh/ruff/) lints and formats the Python of the repository (everything but the `res/pinyin-data` submodule). It is configured in `pyproject.toml` (`[tool.ruff]`: pycodestyle, pyflakes, mccabe and isort rules) and pinned in the `dev` extra. `scripts/check-lint.sh` runs the lint and the format check; the hooks and CI call the same script. `scripts/check-types.sh` type-checks the Python of the repository (`src/mengshen/`, `tests/`, `tools/`, `scripts/`, `webapp/backend/`, `res/phonics/`; it needs `uv sync --all-extras`) with [ty](https://docs.astral.sh/ty/) (configured under `[tool.ty]` in `pyproject.toml`, version pinned in the dev dependencies); the pre-commit hook and CI both call it. `scripts/check-types.sh --project tools/yomilint` checks yomilint with `tools/yomilint/ty.toml`. `scripts/check-security.sh` runs bandit on `src/mengshen/` and pip-audit on the installed dependencies (`--no-audit` skips the audit, which needs the network). The other commands CI runs are in `.github/workflows/code-quality.yml`.
- Workflows: `scripts/check-workflows.sh` runs [actionlint](https://github.com/rhysd/actionlint) and [zizmor](https://docs.zizmor.sh/) on `.github/workflows/`. Every action is pinned to a commit with its version in a comment (`uses: owner/action@<sha> # vX.Y.Z`); to update one, replace both. An exception to a zizmor rule goes on the offending line as `# zizmor: ignore[rule]` with its reason.
- Spell check: cspell with `cspell.json`. CI checks `src/mengshen/**/*.py`, `tests/**/*.py`, `*.md`, `docs/**/*.md`, `.claude/**/*.md` and `.agents/**/*.md`. The pre-commit hook checks staged `*.py` and `*.md` files, skipping the paths in `cspell.json`'s `ignorePaths`. Add new words to `cspell.json`.
- Markdown: markdownlint with `.markdownlint.json`.
- VS Code: the recommended extensions are in `.vscode/extensions.json` and the workspace settings in `.vscode/settings.json`.

```bash
scripts/check-lint.sh          # report
scripts/check-lint.sh --fix    # apply the safe fixes and format
```

## README images

The two introduction images in the README (`imgs/explain_han_serif.png` and `imgs/explain_handwritten.png`) are drawn from the built fonts. Build both fonts, then run:

```bash
python tools/make_intro_images.py
```

- The script lays each image out as an HTML page, loads the font from `outputs/` and captures the page with headless Chrome, so the pinyin and the homograph readings in the image are what the font produces.
- The character-list counts are counted from the font's cmap: characters that have a glyph, with or without pinyin.
- Chrome or Chromium is required. Set `CHROME` to the binary when it is not found. `--fonts` and `--out` change the input and output folders.
- CI does not run the script. Run it after a change to a reading or a glyph that the images show, and look at the result before committing: the pixels can differ a little between Chrome versions.
- To change the text or the look, edit the HTML and CSS in the script.

## Releases

A release happens only when the release pull request is merged, not on every merge ([release.yml](../../.github/workflows/release.yml)):

- Pull requests are squash-merged, so the PR title becomes the commit on master. The title must be `type(scope): subject`; `.github/workflows/pr-title.yml` checks it with `scripts/check_pr_title.py`. The type decides the changelog section (`release-please-config.json`); a title without a known type is left out of the changelog and the version bump.
- release-please keeps one `chore(master): release X.Y.Z` pull request up to date with the version in `pyproject.toml` and `CHANGELOG.md`.
- Merging it tags `vX.Y.Z` and opens a draft release. The workflow then runs the unit tests at that tag, builds both fonts with `scripts/build-fonts.sh`, runs `scripts/check-built-fonts.sh`, attaches the fonts and publishes the release. If a step fails, the release stays a draft without fonts.
- The font shows the version as `major.NNN` (name ID 5): release 2.0.1 is font version 2.001 (`font_version` in `src/mengshen/utils/version_utils.py`).

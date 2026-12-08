---
name: verify
description: Build the Mengshen pinyin fonts (han_serif, handwritten) from this checkout and prove what a reader sees by shaping text with HarfBuzz — default readings, phrase readings, IVS alternates, glyph budget and GSUB integrity — plus the Font Studio webapp. Use to prove a change to readings data, phrases, or src/ on the built fonts, to compare a branch with origin/master, or whenever asked to run, check, or show the fonts or Font Studio.
---

<!-- cspell:words uharfbuzz maxp otfcc yomilint rclt worktree worktrees -->

# verify

The product is a pair of TTF fonts. A reader types Chinese and sees pinyin above each character; `rclt` rules change the reading inside known words, and a variation selector picks a reading by number. Proof means building both styles from the checkout and shaping real text with HarfBuzz, never reading the data files alone. Font Studio (`webapp/`) is a secondary surface: a local FastAPI + React app.

The feature map in [`features/README.md`](features/README.md) is the recipe for each behavior. This file says how to get a build worth driving, check it, capture proof, and clean up. Run every command from the repository root (the worktree root when in `.claude/worktrees/*`).

## Launch

Fonts. One run lives in `RUN`; builds take about a minute for base and head together.

```bash
export PATH="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin:$PATH"
export OTFCC_BIN="$(scripts/otfcc-rs.sh)"
export LC_ALL=en_US.UTF-8
RUN=$PWD/.claude/tmp/verify/$(date +%Y%m%d-%H%M%S); mkdir -p "$RUN/evidence"
TEMPLATES=~/.cache/mengshen-verify/templates-$(git rev-parse HEAD:res/fonts | cut -c1-12)-$(scripts/otfcc-rs.sh --tag)
git fetch -q origin master
python .claude/skills/reading-triage/scripts/phrase_check.py all \
  --base "$(git merge-base HEAD origin/master)" --head . \
  --work "$RUN/build" --template-cache "$TEMPLATES" | tee "$RUN/evidence/phrase_check.txt"
```

- The first line puts the main checkout's `.venv` on `PATH` (worktrees have none). `scripts/otfcc-rs.sh` prints the bin dir of the otfcc-rs release it pins, downloading it into `~/.cache/mengshen/otfcc-rs/` the first time. `TEMPLATES` names the base fonts and the otfcc-rs release, because a template is a dump of a base font by that otfcc-rs.
- `--head .` builds the working tree, uncommitted edits included. `--base <ref>` builds that commit in a temporary git worktree under `$RUN/build/base/wt` and removes it.
- Ready: each style prints `rc=0`, and `$RUN/build/{base,head}/{han_serif,handwritten}.ttf` exist. The last line is `RESULT: OK` (exit 0) or `RESULT: CHECK FAILED` (exit 1, a newly broken phrase or a glyph count change; see [phrase readings](features/phrase-readings.md)).
- Head only: `python .claude/skills/reading-triage/scripts/phrase_check.py build . --out "$RUN/build/head" --template-cache "$TEMPLATES"`.
- `regenerate first` means `overwrite.txt` changed without regenerating `outputs/`. Run the regeneration commands in `CLAUDE.md`, then launch again.

Font Studio: see [`features/font-studio.md`](features/font-studio.md). It starts on port 8765 so it never shares the user's instance on 8000 (`.claude/launch.json`).

## Doctor

```bash
python .claude/skills/verify/scripts/doctor.py --fonts "$RUN/build/head" --fonts "$RUN/build/base"
```

Read-only. One line per check, `RESULT: OK` with exit 0 when the run is worth driving. It checks Python 3.14 or later, that HarfBuzz is not 12.3.0 to 14.5.0 (those mis-shape fonts over 32,768 glyphs, MaruTama/Mengshen-pinyin-font#93; the fix is printed), fontTools, `OTFCC_BIN`, that `outputs/merged-mapping-table.txt` matches `overwrite.txt`, and for each build dir: the commit it was built from (`info.json`), glyph count against 65,535, that fontTools parses GSUB, and that 银行 shapes to yín/háng. Without `--fonts` it checks only the toolchain, and a missing `OTFCC_BIN` is a FAIL.

## Drive

Shape text the way a reader types it and compare readings:

```bash
python .claude/skills/verify/scripts/shape.py --font "$RUN/build/head/han_serif.ttf" \
  --font "$RUN/build/head/handwritten.ttf" \
  --expect 银行=yín/háng --expect "行{U+E01E2}=háng" --out "$RUN/evidence/shape.json"
```

Each `--expect TEXT=r1/r2/...` prints `PASS` or `FAIL` per font on stderr and the script exits 1 on any FAIL. Plain `TEXT` arguments are shaped and printed without a verdict. Every cluster is compared, single-reading characters included, so copy expectations from `res/phonics/duo_yin_zi/phrases.txt` or `outputs/merged-mapping-table.txt`, not from memory.

Per feature:

- [Default readings](features/default-readings.md): one character alone.
- [Phrase readings](features/phrase-readings.md): base-versus-head over every phrase, plus single, multi and overlap examples.
- [IVS alternates](features/ivs-alternates.md): `{U+E01E0}` to `{U+E01E0+n}`.
- [Glyph budget and integrity](features/glyph-budget-integrity.md): glyph count, GSUB parse, yomilint.
- [Font Studio](features/font-studio.md): launch and the read-only home journey.

## Evidence

Everything a proof needs goes in `$RUN/evidence/` and stays there after cleanup (`.claude/tmp/` is gitignored).

- `phrase_check.txt`: the launch output, with commits, glyph counts, and the newly broken / fixed / failing-in-both lists.
- `shape.json` (from `--out`) and the `PASS`/`FAIL` lines: save stderr too, for example `2> "$RUN/evidence/shape.txt"`.
- `doctor.txt`: `doctor.py ... | tee "$RUN/evidence/doctor.txt"`.
- Feature-specific files named in each feature file (yomilint output, glyph sheets, webapp responses and page snapshots).

Proof standards:

- Shape the built TTF. A data diff, `where.py`, `sim_regress.py`, or the webapp's GSUB simulator predicts a reading. None of them shows one.
- Prove a change against a base build of `git merge-base HEAD origin/master` with `phrase_check.py`, and name both commits from the `build ... (<sha>)` lines.
- Shape both styles. They are separate fonts with separate glyph orders.
- Record the HarfBuzz version from the doctor output with the proof.

## Cleanup

```bash
[ -f "$RUN/uvicorn.pid" ] && kill "$(cat "$RUN/uvicorn.pid")"   # Font Studio, if launched
rm -f "$RUN"/build/base/*.ttf "$RUN"/build/head/*.ttf
git worktree list | grep "$RUN" || echo "no stray build worktree"
git status --short
git checkout -- tmp/json   # only if git status lists tracked tmp/json files
ls "$RUN/evidence"
```

- A build that crashed can leave `$RUN/build/*/wt` registered. Remove it with `git worktree remove --force <that path>` (the path from `git worktree list`).
- The fonts are scratch (35 MB per build). The template cache under `~/.cache/mengshen-verify/` is shared on purpose; leave it. It holds the dumped base fonts, and each build writes its glyphs into them: one build at a time uses a dump, and a second one waits for it.
- `phrase_check.py` builds base and head with the same otfcc-rs and the same templates, so it shows no difference for a change of the otfcc-rs release. For that change, build each side with `scripts/build-fonts.sh` (it dumps the base font again when the otfcc-rs release differs), or compare the `font-<style>` artifacts of the two CI runs.
- `phrase_check.py build .` dumps the base fonts into `tmp/json/template_<style>/` of the checkout (ignored by git, about 300 MB per style) when they are not there.
- Kill only the PID this run wrote. Never `pkill uvicorn`: the user may be running Font Studio on port 8000.
- The last command must list the evidence files.

## Helpers

All take `--help`.

- `scripts/otfcc-rs.sh` (in the repository's `scripts/`, not this skill's): prints the pinned otfcc-rs bin dir, downloading the release once. Homebrew `otfccbuild` (caryll 0.10.4) writes a GSUB fontTools cannot parse, so it is never used.
- `scripts/doctor.py [--otfcc-bin DIR] [--fonts DIR ...]`: the Doctor above.
- `scripts/shape.py --font F [--font G] [TEXT ...] [--expect TEXT=r/r ...] [--out FILE]`: HarfBuzz shaping to JSON rows (`text`, `glyphs`, `reading`; `null` for no pinyin). `{U+XXXXX}` in TEXT is a code point.
- Reused from the neighbor skills, not copied: `.claude/skills/reading-triage/scripts/phrase_check.py` (build and base/head compare; `shape.py` and `doctor.py` import its `Shaper`), `.claude/skills/phrase-pattern/scripts/where.py` (which table a phrase belongs to), `.claude/skills/font-glyph-view/render_glyphs.py` (PNG sheets), `tools/yomilint`.

Keep the map honest as the fonts change with `/maintain-verification-skill`.

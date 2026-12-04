# Mengshen verification map

This directory is the maintained source for verifying what a reader of the Mengshen fonts sees, and the Font Studio webapp. Read this index, launch and doctor per [`../SKILL.md`](../SKILL.md), then use the matching feature file as the recipe.

## Baseline preconditions

- `RUN`, `PATH`, `OTFCC_BIN` and `LC_ALL` are set as in the skill's Launch section, in the shell that drives.
- `$RUN/build/head/{han_serif,handwritten}.ttf` are built from the working tree, and `$RUN/build/base/` from `git merge-base HEAD origin/master`, by `phrase_check.py all`.
- `python .claude/skills/verify/scripts/doctor.py --fonts "$RUN/build/head" --fonts "$RUN/build/base"` prints `RESULT: OK`.
- Never drive fonts another run built, or a Font Studio instance this run did not start.

## Driving conventions

- Shape built TTFs with `.claude/skills/verify/scripts/shape.py`. It reports, per cluster, the reading decoded from the glyph's `py_alphabet_*` components, which is the pinyin a reader sees.
- Take expected readings from the source tables, never from memory: `outputs/merged-mapping-table.txt` (first reading is the default, n-th is selector `U+E01E0+n`) and `res/phonics/duo_yin_zi/phrases.txt` (`word: r1/r2/...`).
- Write a variation selector as `{U+E01E2}` in shape.py text.
- Shape both styles unless a feature says otherwise.
- yomilint runs from `tools/yomilint` (its spec paths are relative), inside parentheses: `(cd tools/yomilint && python -m yomilint ...)`. `RUN` is absolute, so `$RUN/...` paths work there.

## Proof and skip reporting

- Font proof is the shaped reading per font: the `PASS`/`FAIL` lines and the `shape.json` rows, or `phrase_check.txt` for whole-table comparisons.
- Record the feature ID, both commits (`build ... (<sha>)` lines), and the HarfBuzz version from the doctor with every artifact.
- Put every artifact under `$RUN/evidence/`. Cleanup keeps that directory.
- Report an unreachable path with the command tried and the unmet precondition. Do not report a style you did not shape as verified through the other one.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph describing the user-visible behavior. It then uses exactly four H2 sections in this order: `Sub-features`, `How to get to it (user POV)`, `Driving it with <harness>`, `Gotchas`.

## Features

- [Default readings](./default-readings.md): a character set alone shows its first reading.
- [Phrase readings](./phrase-readings.md): a polyphone inside a known word shows the word's reading, through the single, multi and overlap rule tables.
- [IVS alternates](./ivs-alternates.md): a variation selector picks the n-th reading, or no pinyin.
- [Glyph budget and integrity](./glyph-budget-integrity.md): glyph count against the cap, GSUB that parses, yomilint findings.
- [Font Studio](./font-studio.md): launching the webapp and its read-only home page.

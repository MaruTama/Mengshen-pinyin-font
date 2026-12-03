# Default readings

A character typed alone, with no selector and no word around it, shows its default pinyin: the first reading in its `outputs/merged-mapping-table.txt` row. A single-reading character shows that reading. No `rclt` rule fires without context.

## Sub-features

- `default-poly` shows the first reading for a character with several readings.
- `default-mono` shows the only reading for a character with one.
- `default-changed` covers every character whose default or reading set differs from the base build.
- `default-all` covers every annotated character in the font's cmap.

## How to get to it (user POV)

- Type one character in any app using Mengshen-HanSerif or Mengshen-Handwritten.
- Type a character next to characters that form no known phrase with it.

## Driving it with shape.py

Preconditions:

- Baseline preconditions in `README.md` hold.
- `grep -E '^U\+884C:|^U\+4F60:|^U\+5730:' outputs/merged-mapping-table.txt` prints `xíng,háng,...`, `nǐ` and `dì,de,di` as first readings. If a row changed, use its new first reading below.

- **Polyphone alone.** Type 行 and 地. Run `python .claude/skills/verify/scripts/shape.py --font "$RUN/build/head/han_serif.ttf" --font "$RUN/build/head/handwritten.ttf" --expect 行=xíng --expect 地=dì --expect 你=nǐ --out "$RUN/evidence/default.json" 2> "$RUN/evidence/default.txt"`. Exit 0, and six `PASS` lines in `default.txt`.
- **Changed defaults.** Compare base and head standalone. The `standalone:` line of each style in `$RUN/evidence/phrase_check.txt` reads `newly broken 0`. It checks every character whose first reading or reading set changed, plus any passed with `--chars`.
- **Whole cmap.** Run `(cd tools/yomilint && python -m yomilint diff "$RUN/build/base/han_serif.ttf" "$RUN/build/head/han_serif.ttf" --spec mengshen.toml) > "$RUN/evidence/yomilint-diff-han_serif.txt"`, then the same for `handwritten`. The `default readings:` line lists only the characters the change meant to move, and is `0 changed, 0 added, 0 removed` for a change that should move none.
- **Isolated rule check.** Run `(cd tools/yomilint && python -m yomilint check "$RUN/build/head/han_serif.ttf" --spec mengshen.toml --select context/isolated-default)`. It prints `0 errors, 0 warnings`. For handwritten see Gotchas.

## Gotchas

- `shape.py` compares every cluster, single-reading characters included. A wrong expectation fails as loudly as a wrong font.
- `--select` takes one id prefix. Repeat the command for each check group instead of passing `--select` twice.
- Handwritten shows no pinyin on the compatibility ideographs 兀 U+FA0C and 嗀 U+FA0D (glyphs `uniFA0C`, `uniFA0D`), so yomilint reports 2 findings each in `coverage/charset-has-reading`, `coverage/all-readings-reachable`, `context/isolated-default` and `select/*` on handwritten. Observed on the merge-base 4263601 build. han_serif maps them to the shared glyphs and reads wù and hù. Compare handwritten against the base build, not against zero.
- A stale `outputs/merged-mapping-table.txt` makes expectations and fonts agree on the wrong data. The doctor's `mapping table` line must be `PASS`.

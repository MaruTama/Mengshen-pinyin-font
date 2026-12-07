# IVS alternates

A reader who wants a specific reading types a variation selector after the character: `U+E01E0` shows the character with no pinyin, and `U+E01E0+n` shows its n-th reading in `outputs/merged-mapping-table.txt` order (`U+E01E1` is the default). The choice holds inside words that would otherwise change the reading. The font maps these pairs in its cmap format 14 table.

## Sub-features

- `ivs-none` shows no pinyin for `U+E01E0`.
- `ivs-nth` shows the n-th reading for `U+E01E0+n`, every n up to the reading count.
- `ivs-over-context` keeps the selected reading inside a word whose rule would change it.
- `ivs-out-of-range` shows the default reading for a selector past the last reading.

## How to get to it (user POV)

- Type a character followed by an ideographic variation selector, for example through an IME or app that inserts IVS sequences.
- Paste text that already contains selectors.

## Driving it with shape.py

Preconditions:

- Baseline preconditions in `README.md` hold.
- `grep '^U+884C:' outputs/merged-mapping-table.txt` prints `xíng,háng,héng,xìng,hàng`. If the row changed, renumber the expectations below from it.

- **Each selector.** Run `python .claude/skills/verify/scripts/shape.py --font "$RUN/build/head/han_serif.ttf" --font "$RUN/build/head/handwritten.ttf" --expect "行{U+E01E0}=-" --expect "行{U+E01E1}=xíng" --expect "行{U+E01E2}=háng" --expect "行{U+E01E5}=hàng" --expect "行{U+E01E6}=xíng" --expect "银行{U+E01E1}=yín/xíng" --out "$RUN/evidence/ivs.json" 2> "$RUN/evidence/ivs.txt"`. Exit 0 and twelve `PASS` lines. `-` means the glyph shows no pinyin (`reading: null` in the JSON).
- **Selected glyph.** In `ivs.json`, the `行{U+E01E2}` row's `glyphs` is a single `.ss02` glyph (`cid37503.ss02` in han_serif at 4263601), so the selector is consumed, not drawn.
- **Picture.** Run `uv run --no-project --with pillow --with fonttools python .claude/skills/font-glyph-view/render_glyphs.py "$RUN/build/head/han_serif.ttf" "$RUN/build/head/handwritten.ttf" --chars 行着 --out "$RUN/evidence/ivs-sheet.png"`, then read the PNG. Each row shows the default, a bare character for `U+E01E0`, then one pinyin per selector in table order.
- **Whole font.** Run `(cd tools/yomilint && python -m yomilint check "$RUN/build/head/han_serif.ttf" --spec mengshen.toml --select select/)`. It prints `0 errors, 0 warnings` for han_serif. For handwritten see Gotchas.

## Gotchas

- Run render_glyphs.py with `uv run --no-project`. Plain `uv run` creates a `.venv/` and `uv.lock` in the checkout, and the git hooks then use that `.venv` and fail.
- render_glyphs.py labels each cell with the selector, not the reading. Read the pinyin from the picture and match it to the table row.
- Handwritten has no selectors for 兀 U+FA0C and 嗀 U+FA0D, so `select/ivs-order`, `select/ivs-none` and `select/aalt-covers-readings` report them there (observed at 4263601, the same on the base build).
- Reordering a row's readings renumbers every selector for that character, which breaks documents that already chose one. `phrase_check.py`'s `standalone` list and `yomilint diff` both show the move.

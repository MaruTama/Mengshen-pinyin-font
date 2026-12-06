# Glyph budget and integrity

Every reading of every character is a glyph, and a TrueType font can hold at most 65,535 (`maxp.numGlyphs` is a 16-bit count). A change that adds readings must still fit, and the font a reader installs must have a GSUB table that applications can parse, or no phrase reading and no `aalt` alternate works at all. This feature proves the count, the table, and the font-wide lint.

## Sub-features

- `budget-count` reports each style's glyph count and spare against 65,535, and any change from the base.
- `budget-cap` states which cap the build enforces.
- `gsub-parse` proves fontTools parses GSUB and its `aalt` alternates cover every polyphone.
- `yomilint-check` finds no new findings against the base build.

## How to get to it (user POV)

- Install the TTF in any app: a font with a broken GSUB shows only default readings, and a font over the cap does not build.
- Use the app's alternates picker (`aalt`) on a polyphone.

## Driving it with doctor.py, pytest and yomilint

Preconditions:

- Baseline preconditions in `README.md` hold, with both base and head built.

- **Count.** Run `python .claude/skills/verify/scripts/doctor.py --fonts "$RUN/build/head" --fonts "$RUN/build/base" | tee "$RUN/evidence/doctor.txt"`. Each `glyphs:` line is `PASS` with the count and spare. At 4263601: han_serif 57248 (spare 8287), handwritten 59306 (spare 6229). The `numGlyphs base ... / head ...` lines in `phrase_check.txt` give the change.
- **Cap.** No command. The build raises when the glyf table holds more than `FontConstants.MAX_GLYPHS` (65,535) glyphs (`FontBuilder._check_glyph_limit` in `src/refactored/generation/font_builder.py`). `phrase_check.py` (`GLYPH_LIMIT`), yomilint (`MAX_GLYPHS` in `tools/yomilint/yomilint/checks.py`) and `doctor.py` count against the same 65,535, the most `maxp.numGlyphs` can hold.
- **GSUB parses.** The doctor's `GSUB:` lines read `17 lookups parse` at 4263601. For the `aalt` coverage test, link the names it expects and run it: `ln -sf han_serif.ttf "$RUN/build/head/Mengshen-HanSerif.ttf"`, `ln -sf handwritten.ttf "$RUN/build/head/Mengshen-Handwritten.ttf"`, then `MENGSHEN_FONT_DIR="$RUN/build/head" PYTHONPATH=src python -m pytest tests/integration/test_built_font_gsub.py -q --no-cov | tee "$RUN/evidence/gsub-test.txt"`. It prints `4 passed`. `skipped` means the links are missing.
- **Shaping works.** The doctor's `银行:` lines read `yín/háng`. A GSUB that parses but does not apply fails here.
- **yomilint, both builds.** Run `(cd tools/yomilint && python -m yomilint check "$RUN/build/head/han_serif.ttf" --spec mengshen.toml --baseline baselines/Mengshen-HanSerif.json) > "$RUN/evidence/yomilint-han_serif.txt"`. The last line is `0 errors, 0 warnings, 118 known` at 4263601. For handwritten use `baselines/Mengshen-Handwritten.json` and run it on base and head. The two summary lines must match.

## Gotchas

- The build's check lets a 65,536-entry `glyf` through, one more than `maxp.numGlyphs` can count. Treat 65,535 as the cap, as `phrase_check.py` and yomilint do.
- yomilint's `format/glyph-count` warns once the spare drops under `glyph_headroom = 500` (`tools/yomilint/mengshen.toml`).
- Both styles read `0 errors, 0 warnings` with their baselines (the geometry class `no-overlap` is in the baseline, `advance-matches-base` is not; the gate is `scripts/check-built-fonts.sh`). Any error is new: a build without pinyin on U+FA0C and U+FA0D reads `10 errors, 4 warnings`.
- yomilint exits 1 on any ERROR. Inside `$( )` or a pipe, check the summary line, not the pipeline status.
- Homebrew `otfccbuild` (caryll 0.10.4) builds a font whose GSUB fontTools cannot parse, with no error. `OTFCC_BIN` from `scripts/otfcc-rs.sh` avoids it; the doctor's `GSUB:` line catches it.
- `tests/integration/test_built_font_gsub.py` skips, not fails, when the font files are missing. Read the count in its output.

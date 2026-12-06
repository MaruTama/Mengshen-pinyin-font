# yomilint

A tool that checks fonts that annotate base characters with their readings (pinyin, zhuyin,
furigana, and so on). It looks only at the finished font file and the spec file, and checks
that the right reading is shown.

The design is in [docs/spec/ANNOTATION_FONT_LINT_DESIGN.md](../../docs/spec/ANNOTATION_FONT_LINT_DESIGN.md).
`yomilint` is a working name.

## Usage

It needs `fonttools` and `uharfbuzz` (0.56.3 or later), on Python 3.14 or later. HarfBuzz 12.3.0 to 14.5.0
(uharfbuzz 0.53.2 to 0.56.2) gives unstable results on fonts with more than 32768 glyphs,
so yomilint stops with an error when given such a font. With `opentype-sanitizer`
installed, the `format/ots` check also runs.

```bash
cd tools/yomilint
python -m yomilint check ../../outputs/Mengshen-HanSerif.ttf --spec mengshen.toml
python -m yomilint check FONT --spec SPEC --format json
python -m yomilint check FONT --spec SPEC --select context/
python -m yomilint check FONT --spec SPEC --fail-on warn
```

The exit code is 1 if there is at least one ERROR, and 2 if the spec file or the data cannot be read.

### HTML report

```bash
python -m yomilint check FONT --spec SPEC --format html > report.html
python -m yomilint check FONT --spec SPEC --format html --baseline known.json --limit 200
```

It writes a self-contained HTML file to standard output (one font only. It loads no external
resources, follows both the light and the dark color scheme, and does not overflow sideways at
smartphone width). At the top is a summary (the font path, the count for each check, errors /
warnings / known). Below it are the findings of each check. For a phrase that fails
`context/phrase`, the **expected** and **actual** renderings are drawn side by side.

- **Actual**: the glyph sequence the check got by shaping the phrase.
- **Expected**: for each character of the phrase, a glyph that shows the expected reading. It is
  the first of the character's default glyph, the glyph IVS selects, and the glyphs `aalt` offers
  that the resolver reads as the expected reading. A character with no such glyph in the font
  gets a dashed box and `no glyph for this reading`.
- Positions where the expected and actual readings differ are marked with a red box, the text
  `differs`, and the reading in bold (it does not rely on color alone). Each glyph has its
  reading and glyph name under it.
- When the number of glyphs differs from the number of characters in the phrase, the actual
  glyph sequence is drawn as is, and positions are not compared.

The drawings are outline `<path>` elements made with fontTools' `SVGPathPen`. Each glyph is
defined once in `<defs>` and reused with `<use>`, so the file stays small even for a font of
62,000 glyphs (about 600 KB for 58 phrases drawn from HanSerif), and the font is not embedded.
A glyph whose outline cannot be read is not drawn; only its text is shown. All strings from
the font and the dictionary go through `html.escape`, and glyph names are not used as ids
(glyph numbers are).

`--limit N` is the number of findings shown for each check (default: 10 in the terminal, 100 in HTML;
the rest are shown only as a count). `--format json` is never cut short. `diff` has no HTML output.

### Diff between releases

Reads two fonts with the same spec file and reports what changed. It is a report, not a
check, so the exit code is 0 even when there are differences.

```bash
python -m yomilint diff OLD.ttf NEW.ttf --spec mengshen.toml
python -m yomilint diff OLD.ttf NEW.ttf --spec mengshen.toml --format json
python -m yomilint diff OLD.ttf NEW.ttf --spec mengshen.toml --limit 50 --exit-code
```

- **Default readings**: characters whose reading changed when each cmap character is shaped on its own.
  Characters that only one of the fonts has are split into added and removed.
- **Phrases**: phrases in the spec's phrase table whose shaped reading changed. They are split,
  by whether they match the expected reading, into `pass->fail`, `fail->pass` and `fail->fail`
  (still failing, with a changed reading).
- **Glyphs**: the glyph count, the names added and removed, and the number of GSUB lookups.

`--limit N` is the number of items shown in each list in the terminal (default 20; the rest as a count).
`--format json` is never cut short. With `--exit-code`, the exit code is 1 when there are differences.
It is 2 if a font or the spec file cannot be read. Phrases are compared the same way as in
`context/phrase`, which assumes that one character becomes one glyph. A phrase with a character
that only one of the two fonts has counts as failing, with the reading on that side taken as
"none".

### Ignoring known problems

A font that still has old problems can fail only on the new ones.

```bash
python -m yomilint baseline FONT --spec SPEC -o known.json
python -m yomilint check FONT --spec SPEC --baseline known.json
```

Findings listed in `known.json` (pairs of a check ID and a subject) are not counted. A listed
finding that no longer appears is shown as "known but no longer found"; remove it from the list.
The list can also be set as `[ignore] path` in the spec file.

The list does not record the font's name, so keep a separate file for each font. If you check
two fonts against one list, a finding that only one of them has is shown as "no longer found"
for the other.

With `--select`, only the findings of that check are listed. It can be given more than once.

```bash
python -m yomilint baseline FONT --spec SPEC \
  --select geometry/centered --select geometry/line-gap \
  --select geometry/no-overlap -o known.json
```

The Mengshen releases register three kinds of findings in `baselines/`: `geometry/centered`
(letter placement beyond the 0.01 em tolerance), `geometry/line-gap` (the gap to characters that
hardly ever appear in horizontal body text: U+3031 in HanSerif, U+0326 in Handwritten), and
`geometry/no-overlap` (4 characters in Handwritten (謗・谤・轰・𬒈) where the box around the bottom
of the pinyin overlaps the box of a tall character; the strokes do not touch). None of these is a
defect that keeps a reading from showing, so they are registered. Missing readings (`coverage/`),
phrases (`context/`), GSUB that cannot be read (`format/`), and advance width mismatches
(`geometry/advance-matches-base`) are left in, so they fail.
The two typefaces share one spec file, so the baseline is passed with `--baseline`, not `[ignore] path`.

```bash
python -m yomilint check FONT --spec mengshen.toml --baseline baselines/Mengshen-HanSerif.json
python -m yomilint check FONT --spec mengshen.toml --baseline baselines/Mengshen-Handwritten.json
```

`baseline` without `--select` would hide real defects too, so it is not used. When a rebuilt font
changes the findings, rebuild the baseline with the `baseline` command with `--select` above.
For built fonts, `scripts/check-built-fonts.sh` runs these two `check` commands and the GSUB tests
together (`ci-pipeline.yml` and `release.yml` call it).

`line-gap` measures with the `glyf` bbox, so it reports nothing for a CFF font (which has no
`glyf`).

## Current checks

| ID | Severity | What it checks |
| --- | --- | --- |
| `coverage/charset-has-glyph` | ERROR | Every character in the dictionary is in the font |
| `coverage/charset-has-reading` | ERROR | The default glyph has an annotation |
| `coverage/default-reading` | ERROR | The default reading matches the first reading in the dictionary |
| `coverage/all-readings-reachable` | ERROR | Every reading in the dictionary has a glyph that switching can reach |
| `context/phrase` | ERROR | Shaping a phrase gives the expected readings |
| `context/phrase-in-sentence` | ERROR | The readings do not change when other characters are placed before and after the phrase |
| `context/isolated-default` | ERROR | A polyphonic character placed on its own shows its default reading |
| `context/rule-conflict` | WARN | No two lookups of the same feature have rules that make different substitutions in exactly the same context |
| `context/unreachable-rule` | WARN | No rule never fires because an earlier rule of the same lookup matches everywhere it matches |
| `context/feature-always-on` | WARN | The lookups that choose a reading by context are reachable from the features on by default (`[context] default_features`) |
| `select/ivs-order` | ERROR | The nth variation selector shows the nth reading in the dictionary |
| `select/ivs-none` | WARN | There is a selector that chooses no annotation |
| `select/aalt-covers-readings` | ERROR | The `aalt` alternates list no annotation and every reading, in dictionary order |
| `resolve/methods-agree` | WARN | The reading found from the components matches the reading found from the glyph name |
| `geometry/no-clipping` | ERROR | Annotations fit within usWinAscent and usWinDescent |
| `geometry/no-overlap` | ERROR | Annotations do not overlap the base character and are at least `[geometry] min_gap` away from it |
| `geometry/advance-matches-base` | ERROR | Switching the reading does not change the advance width |
| `geometry/annotation-within-advance` | WARN | Annotations do not extend past the advance width |
| `geometry/centered` | WARN | The center of the annotation is within `[geometry] center_tolerance` (a fraction of the em, default 0.01) of the center of the advance width |
| `geometry/baseline-aligned` | WARN | The annotation baseline is the same across glyphs (tolerance `baseline_tolerance`, a fraction of the em, default 0.001) |
| `geometry/min-scale` | WARN | Long readings are scaled to at least `[geometry] min_scale` (default 0.6) (relative to the most common size) |
| `geometry/line-gap` | WARN | At the hhea line spacing, annotations are at least `min_gap` away from every glyph of the font on the adjacent line (including the parts of Latin letters below the baseline) |
| `format/glyph-count` | WARN | The glyph count has headroom |
| `format/tables-parse` | ERROR | fontTools can read every table |
| `format/no-circular-reference` | ERROR | No composite glyph has a circular reference |
| `format/ots` | ERROR | The font passes OpenType Sanitizer (does not run if it is not installed) |

The geometry checks (`geometry/`) measure by splitting the components of a composite glyph into
the base character and the annotation. In a font whose spec file has no `[resolver.letters]` and
whose annotation letters are not in the cmap either, they cannot split them and report nothing.
A letter that is a composite glyph, such as a base letter and a tone mark, is still treated as one
letter. `centered`, `baseline-aligned` and `line-gap` look only at annotations above or below the
base character (`position` is `top` or `bottom`). `center_tolerance` and
`baseline_tolerance` are fractions of the em (at least 0 and less than 1); a value out of range is
a spec file error.
Each check is defined in section 5 of the design document.

The static rule analysis (`context/rule-conflict`, `unreachable-rule`, `feature-always-on`)
reads the GSUB contextual rules (lookup types 5 and 6) without shaping. Its definitions, and what
it does not detect, are in section 5 of the design document. The findings of `unreachable-rule`
and `rule-conflict` take "feature: rule context" as their subject, not the rule's position, so the
baseline does not change when rules move (the position appears in the message as the ttx index).
The features that `feature-always-on` treats as "on by default" can be changed with
`[context] default_features = ["rclt", "calt"]` in the spec file (when it is omitted:
ccmp locl rvrn rlig calt clig liga rclt vert vrt2 ltra ltrm rtla rtlm).

When a check stops on an exception, it reports "the check could not run" as a finding of that
check, and the other checks go on. Even with one broken table, you get the rest of the results.

That is all of the checks of the design document's minimum version, the geometry checks
(`geometry/`), and the static rule analysis (the three `context/` checks). The diff between
releases is the `diff` command, and the HTML report is `--format html`. What does not exist yet,
such as the diff against the source font (`source/`), is listed at the start of the design document.

## Development

The tests use small test fonts built with fontTools (`tests/fontmaker.py`).
For each check there is a font that passes and a font broken so that only that check fails.

```bash
cd tools/yomilint
python -m pytest
```

The tests run with the settings in `tools/yomilint/pytest.ini`, not the `pytest.ini` at the
repository root. yomilint and `src/` do not import each other.

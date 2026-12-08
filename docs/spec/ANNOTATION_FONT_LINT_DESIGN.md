# Annotation font lint design

> [!NOTE]
> **Implementation status (2026-12-04, checked against `tools/yomilint/yomilint/*.py`)**
>
> - **Implemented**: the 26 checks in `checks.py` (those marked "○" and "✓ implemented" in the tables of section 5), the resolvers
>   `components` (letters by reverse cmap lookup and glyph-name rules) and `names`, the reader of the `mengshen` format,
>   the profiles `generic` and `pinyin`, the 3 commands `check`, `baseline` and `diff`, and the report formats `text`, `json` and `html`.
> - **Not implemented**: the checks `coverage/valid-reading`, `coverage/annotation-letters`, `select/ivs-after-context`,
>   `format/maxp-composite`, `format/derived-values`, `source/base-outline` and `source/other-glyphs`.
>   The resolver `sidecar`, the letter table (`table`) and outline matching (`reference_font`). The readers `tsv`, `json` and `unihan`.
>   The profiles `zhuyin`, `jyutping` and `furigana`. The Markdown report format and GitHub Actions annotations.
>   The spec file's `[annotation] script` and `none_label`, `[dictionary] charset` and `[selectors] order` are not read.
>
> What follows is the design, including the parts not yet implemented. Usage is in [tools/yomilint/README.md](../../tools/yomilint/README.md).

This is the design of a tool that checks fonts that annotate characters with their readings (pinyin, zhuyin, jyutping,
furigana and so on) by looking only at the finished font file. The goal is to publish it as an external tool, like
fontbakery. It grows inside this repository first.

The provisional name is `yomilint` (a lint for "yomi", readings). The name will be decided again before publishing.

## 1. Aim and principles

- **Aim**: check mechanically that "when this string is displayed, the correct reading is attached to it, in a readable
  form".
- **Principle 1: check behavior, not structure.** Shape the string with HarfBuzz and compare the readings that the
  resulting glyphs show with the expected ones. Do not simulate GSUB ourselves. The same checks pass whether the font
  implements this with `rclt`, `calt` or ligatures.
- **Principle 2: the only inputs are the font binary and the spec file.** Do not depend on the template
  JSON of the build, the glyph naming rules or the generation scripts.
- **Principle 3: make the parts that differ between fonts pluggable.** Only two things differ: how to work out "which
  reading a glyph shows" (section 4), and the rules of each kind of annotation (section 7).

### Relation to the existing checks

| Existing check | Matching check |
| --- | --- |
| `tests/integration/test_built_font_gsub.py` (whether aalt covers the polyphonic characters) | `select/aalt-covers-readings` |
| `webapp/backend/services/gsub_checker.py` (checks phrases by simulating rclt) | `context/phrase` (run with HarfBuzz) |
| `res/phonics/duo_yin_zi/scripts/validate_phrase.py` (static checks of the phrase list) | Kept as a check on the data side. Out of scope, because it does not look at the font |
| `tools/find_circular_reference_gid.py` (deleted; it read the template JSON) | `format/no-circular-reference` |

The first two have not been replaced and are still in use. `scripts/check-built-fonts.sh` runs `test_built_font_gsub.py`
alongside yomilint, and the polyphonic-character screen of the webapp (`webapp/backend/api/duoyinzi.py`) uses `gsub_checker.py`.

## 2. Overall structure

```text
tools/yomilint/
  yomilint/
    __main__.py     started with python -m yomilint (there is no console script)
    cli.py          arguments of check / baseline / diff
    font.py         loading the font (fontTools), shaping (uharfbuzz)
    resolve.py      how to get glyph → reading (section 4)
    spec.py         loading and validating the spec file (section 3)
    readers.py      readers of dictionaries and phrase lists
    checks.py       the checks. 1 check = 1 function. Each has an ID, a severity and a reason (section 5)
    gsub.py         static analysis of the GSUB contextual rules
    runner.py       running the checks, and --select
    profiles.py     the rules of each kind of annotation (section 7)
    baseline.py     known findings
    report.py       terminal and JSON reports (section 6)
    html_report.py  HTML report
    diff.py         differences between releases
  tests/
  mengshen.toml     the spec file of Mengshen
  baselines/        known findings of the 2 Mengshen typefaces
```

- The language is Python (3.14 or later). The dependencies are fontTools, uharfbuzz and, optionally, opentype-sanitizer.
  uharfbuzz must be 0.56.3 or later (HarfBuzz 14.6). With HarfBuzz 12.3.0 to 14.5.0, in a font with more than 32768
  glyphs, the result depends on what was shaped before (a cache confuses glyph n with
  n + 32768). Loading such a font with a version in this range is an error.
- In this repository the tool lives in `tools/yomilint/`, and it does not import the build code in
  `src/` (nor does that code import it). This lets it move to a separate repository as it is when it is
  split out.
- Its tests also live in `tools/yomilint/tests/` and run with their own `tools/yomilint/pytest.ini`.
  They are kept apart from the `pytest.ini` at the repository root and from the coverage condition of CI (`--cov=src/refactored --cov-fail-under=62`).
- At the publishing stage, a thin layer is added so that fontbakery can call it as an external profile.

## 3. Spec file (`yomilint.toml`)

```toml
[font]
profile = "pinyin"            # generic / pinyin / zhuyin / jyutping / furigana

[annotation]
position = "top"              # top / bottom / right / left (position relative to the base character)
script = "Latn"               # script of the characters used in annotations (Bopo for zhuyin, Hira for furigana)
none_label = "ss00"           # what to call the form with no annotation (optional; for reports)

[resolver]                    # how to get glyph → reading (section 4)
kind = "components"           # components / names / sidecar
# when kind = "names":
# pattern = '^(?P<base>.+)\.ss(?P<index>\d{2})$'   # index 0 is no annotation

[resolver.letters]            # how to get annotation part → letter (for components)
# A part in the cmap maps straight back to its character. A dedicated glyph not in the cmap maps back by its name or by a table.
pattern = '^py_alphabet_(?P<letter>.+)$'
encoding = "tone-number"      # how the letter is written in the name. The profile decodes it (a1 → ā, v3 → ǚ)
# table = "letters.json"      # a table for when the name does not decide (glyph name → letter)
# reference_font = "x.ttf"    # when there are no names, the font whose outlines are matched against

[dictionary]                  # character → list of readings (the first is the default reading)
path = "outputs/merged-mapping-table.txt"
format = "mengshen"           # mengshen / tsv / json / unihan
charset = "dictionary"        # the target character set. dictionary (every character of the dictionary) or a separate file

[[phrases]]                   # phrase → expected readings
path = "res/phonics/duo_yin_zi/phrases.txt"
format = "mengshen"           # "phrase: reading/reading/…"

[selectors]                   # variation selectors that switch the reading manually
base = 0xE01E0                # base + n is the n-th (0 is no annotation)
order = "dictionary"          # what n-th means. dictionary = the order of the readings in the dictionary

[geometry]                    # tolerances of the geometry. Defaults apply when omitted. The unit differs by key
min_gap = 0                   # smallest gap between the base character and the annotation (font units)
center_tolerance = 0.01       # offset of the annotation's center from the center of the advance width (ratio to the em; 0 or more, less than 1)
baseline_tolerance = 0.001    # offset of the annotation's baseline from the most common value (ratio to the em; 0 or more, less than 1)
min_scale = 0.6               # lower limit when a long reading is shrunk (ratio to the most common size; more than 0, at most 1)

[context]                     # static analysis of the rules (context/feature-always-on)
# GSUB features on by default. When omitted: ccmp locl rvrn rlig calt clig liga rclt vert vrt2 ltra ltrm rtla rtlm
# default_features = ["rclt", "calt"]

[limits]
glyph_headroom = 500          # glyphs to keep in reserve below 65,535

[ignore]                      # known findings. Only new ones fail
path = "yomilint-baseline.json"
```

- Dictionaries and phrases have a pluggable reader for each format. The `mengshen` format
  reads this repository's `merged-mapping-table.txt` and `phrases.txt` as they are.
- Readings are compared as "the string shown as the annotation" (`zhuó` for pinyin, `ㄓㄨㄛˊ` for zhuyin,
  `たく` for furigana). The profile decides the normalization (NFC, how tone marks are written).

## 4. From glyphs to readings (resolver)

Shaping gives a sequence of glyphs, so the reading that each glyph shows has to be worked
out. There are 3 methods, chosen in the spec file.

| Method | How it works | Suited to |
| --- | --- | --- |
| `components` | Expands composite glyphs recursively down to simple glyphs, maps the parts in the annotation area back to letters, and orders them by position | Fonts that hold the base character and the annotation letters as parts (Mengshen) |
| `names` | Splits the glyph name with a regular expression and maps the index onto the dictionary's list of readings | Fonts with a fixed naming rule |
| `sidecar` | Reads a JSON of glyph name → reading | Fonts without parts (outlines baked in) |

- `components` is the default. The annotation area is decided from `annotation.position` and the bbox of
  the base character's part.
- Parts are mapped back to letters by trying these in order (`[resolver.letters]`).
  1. Reverse cmap lookup. This decides it when the annotation letters are glyphs of the font's own characters.
  2. A glyph-name rule or a table. Mengshen's letters are dedicated glyphs that are not in the cmap
     (`py_alphabet_a1`, `py_alphabet_v3` and so on), so this method is used.
     Even when a table is needed, it only has as many entries as there are letters (a few dozen for pinyin).
  3. Outline matching. For fonts without glyph names, the outlines, brought to the same scale, are compared with the
     glyphs of the characters of a given font.
- Mengshen's composite glyphs are nested (default glyph → `.ss01` →
  letters and `.ss00`). Expansion recurses up to the depth limit in `maxp`, and a cycle is
  treated as a failure of `format/no-circular-reference`.
- Method 2 and `names` rely on glyph names. They cannot be used with fonts that drop glyph names (`post`
  version 3), so those fonts use 1, 3 or `sidecar`.
- When both methods can be used (Mengshen), the tool also checks that their results agree
  (`resolve/methods-agree`). This finds mismatches in naming or numbering.
- For fonts in which 1 phrase becomes 1 ligature glyph (expected for furigana), readings are grouped by HarfBuzz
  cluster and compared.

## 5. Checks

The severities are ERROR (wrong reading, broken display), WARN (quality problem) and INFO (for reference).
The checks marked ○ under "Minimal" are built first (- means a later stage).

### Coverage and dictionary (`coverage/`)

| ID | Severity | Minimal | What it checks |
| --- | --- | --- | --- |
| `coverage/charset-has-glyph` | ERROR | ○ | Every target character is in the cmap |
| `coverage/charset-has-reading` | ERROR | ○ | The default glyph of every target character has an annotation |
| `coverage/default-reading` | ERROR | ○ | The default reading matches the first reading in the dictionary |
| `coverage/all-readings-reachable` | ERROR | ○ | Every reading in the dictionary has a glyph that switching can reach |
| `coverage/valid-reading` | ERROR | - | The shown reading is well formed (defined by the profile) |
| `coverage/annotation-letters` | ERROR | - | The font has every letter that the annotations need (ǚ, ḿ, ê̄ and so on for pinyin) |

### Reading by context (`context/`)

| ID | Severity | Minimal | What it checks |
| --- | --- | --- | --- |
| `context/phrase` | ERROR | ○ | Shaping a phrase gives the expected readings. Overlapping phrases ("着手" and "背着手") are read from the same line of the phrase list as separate phrases, so this check covers both |
| `context/phrase-in-sentence` | ERROR | ○ | The result does not change when other characters are placed before and after the phrase. The characters placed are ones that appear in no phrase test |
| `context/isolated-default` | ERROR | ○ | A polyphonic character on its own gets its default reading |
| `context/rule-conflict` | WARN | ✓ implemented | No rules give different results for the same context (static analysis of GSUB) |
| `context/unreachable-rule` | WARN | ✓ implemented | No rule is hidden by an earlier rule so that it never fires |
| `context/feature-always-on` | WARN | ✓ implemented | Reading selection by context is in a feature that is on by default (`rclt`, `calt` and so on) |

The 3 static analyses of `context/` do not shape the font. They read the GSUB contextual rules
(lookup types 5 and 6, formats 1, 2 and 3, including those wrapped in Extension).
They look for problems in how rules relate to each other, which phrase tests cannot see. The implementation
fixed their definitions as follows. The definitions are kept narrow to avoid false positives.

How OpenType applies rules (the basis of the definitions): at each position of the glyph sequence, a lookup tries its
subtables in order, and the rules in each subtable in order. Only the first rule whose context matches acts.
`ignore sub` is a rule with no action, and when it matches it wins first in the same way. The lookups of a feature run
one at a time in LookupList order, each on the output of the previous lookup.

- The context of a rule is a sequence of glyph sets: backtrack (nearest to the input first), input and lookahead.
  Class 0 (all glyphs not listed in the class definition) becomes the set "all glyphs except the listed
  ones", and a listed set does not contain it (the glyph count of the font is not used).
- `context/unreachable-rule` (hidden rule): within the lookups that a feature reaches, when an earlier rule
  A matches everywhere a later rule B matches, B never acts. A "covers" B when
  the inputs have the same length, A's set contains B's set at each position, A's backtrack and
  lookahead are no longer than B's, and A's sets contain B's in the same way where they overlap (A asks for less).
  Only A and B in the same lookup (possibly in different subtables) are compared.
  It is reported whether A and B act the same or differently (the message states the difference).
  Example: first `ignore sub 背 着' 手;`, later `sub 背 着' lookup X 手;` with the same context.
  This is the state of Mengshen when the `ignore` of 着手 and the rule of 背着手 stood side by side with the same context.
- `context/rule-conflict` (conflict): two rules in different lookups of the same feature whose
  contexts (the sequences of backtrack, input and lookahead sets) are exactly the same and whose actions differ. Actions
  are compared at each input position where both rules call a lookup. A rule that calls several lookups at
  one position is judged by the final result of applying them in order, each on the previous output (a lookup a→a.alt and
  a lookup a.alt→c.alt give a→c.alt). When all the lookups called at the position are single, multiple or
  alternate substitutions, the final results are compared for each input glyph at that position (a side that does not
  substitute keeps the original glyph), and any difference is a conflict. When either side calls a lookup that
  cannot be expressed as a substitution per glyph, such as a ligature or a contextual rule, the sequences of called lookup indices are compared.
  When one side calls nothing at the position (`ignore`), it is not a conflict. When the substitutes are the same, it is not
  a conflict. The lookup with the smaller index runs first, and usually the later
  rule no longer matches the same input, so the later rule either does not act or overwrites the earlier result.
  The same context within the same lookup is not a conflict, because the earlier rule wins. `unreachable-rule` reports it instead.
- The subject of a finding (the baseline key) is not the position but the context of the rule and the feature that runs
  its lookup (example: `rclt: 背 着' 手`). This is because positions shift when rules are added to or removed from the lookup. The position
  is kept in the message as indices that can be found in ttx (`lookup 8 subtable 0 set 3 rule 1`. For formats 1 and 2,
  the index of the ChainSubRuleSet / ChainSubClassSet and the index of the rule in it. Format 3 has no set).
  When a set is long and the shown context is shortened, a short digest of the whole is added to tell them apart.
- `context/feature-always-on`: a lookup that selects a reading by context must be reachable from a feature that is
  on by default. A "lookup that selects a reading" is one that a contextual rule calls at one input position (single
  substitution, multiple substitution or alternate substitution; if there are several, the final result of applying them in order) and that turns the input glyph at that position
  into a glyph that the resolver reads as a different reading. If the reading changes on the way but is the same at the end, the lookup does not select. The features on
  by default are `[context] default_features` (when omitted: ccmp locl rvrn rlig calt clig liga rclt vert
  vrt2 ltra ltrm rtla rtlm; the common, horizontal and vertical features of HarfBuzz, and the OpenType recommendations).
  Reachable means that the feature holds the lookup directly, or that a rule of a reachable lookup calls it. The
  lookups of a feature include the lookups of the features that a FeatureTableSubstitution in FeatureVariations
  swaps in (conditions are ignored; they count as reachable under any condition).
  The check reports lookups that are only in manual features such as `ss01`, or that no feature uses at all.
  Single substitutions without context (the candidates of `aalt`, `salt` and `ssXX`) are for manual
  switching, so they are not reported.

Not detected:

- Coverage by a combination of rules (A and C together covering B, and so on), hiding by rules whose inputs have
  different lengths, and changes of context from lookup flags (ignoring marks and so on).
- Conflicts between rules that only overlap and do not share the same context. Conflicts between lookups of different features.
  Deciding whether the design is an overwrite chain (a later lookup matching a glyph that an earlier lookup output)
  (the same context with different actions is reported).
- The contents of a nested lookup that is a contextual rule, the combined result of several lookups
  applied in succession, type 8 (reverse chaining) and type 4 (ligature).
- The conditions of FeatureVariations (at which axis values a lookup is reached).
- Selection of features by script and language (feature records that are in no `LangSys` are
  counted as present too).
- Judgments that assume the annotation position or 1 syllable per character. Reading differences are judged by the resolver,
  and the check has no knowledge of pinyin.

### Manual selection (`select/`)

| ID | Severity | Minimal | What it checks |
| --- | --- | --- | --- |
| `select/ivs-order` | ERROR | ○ | For a character with several readings, the n-th variation selector shows the n-th reading of the dictionary. There are as many selectors as the dictionary has readings |
| `select/ivs-none` | WARN | ○ | Every target character (including those with 1 reading) has a selector that chooses no annotation, and it gives a form without an annotation |
| `select/aalt-covers-readings` | ERROR | ○ | The candidates of `aalt` list no annotation and all readings, in dictionary order |
| `select/ivs-after-context` | WARN | - | A character with a selector takes priority over reading selection by context |

### Annotation geometry (`geometry/`)

| ID | Severity | Minimal | What it checks |
| --- | --- | --- | --- |
| `geometry/no-clipping` | ERROR | ○ | Annotations fit within usWinAscent and usWinDescent (not clipped on Windows). The hhea ascender sets the line spacing and exceeding it does not clip, so it is not checked |
| `geometry/no-overlap` | ERROR | ○ | The bbox of the annotation and the bbox of the base character do not overlap and are at least `min_gap` apart |
| `geometry/advance-matches-base` | ERROR | ○ | An annotated glyph has the same advance width as the one without an annotation |
| `geometry/annotation-within-advance` | WARN | ○ | The annotation does not stick out of the advance width |
| `geometry/centered` | WARN | ✓ implemented | The center of the annotation is at the center of the advance width (within `center_tolerance`) |
| `geometry/baseline-aligned` | WARN | ✓ implemented | The baselines of the annotations line up across glyphs |
| `geometry/min-scale` | WARN | ✓ implemented | The shrink ratio of long readings is at least `min_scale` |
| `geometry/line-gap` | WARN | ✓ implemented | With the specified line spacing, the annotations and base characters of adjacent lines do not collide |

The implementation fixed the definitions of `centered`, `baseline-aligned`, `min-scale` and `line-gap` as follows.
`centered`, `baseline-aligned` and `line-gap` are checks for annotations above or below the base character (`position` is
`top` or `bottom`). For annotations at the side they report nothing (the same as
`annotation-within-advance`). `min-scale` looks only at the size of the letters, so it runs for any position.
When the spec file is loaded, `center_tolerance` and `baseline_tolerance` reject values out of
range (0 or more, less than 1) and values that are not numbers. This is so that a value in the old unit (such as `20`)
is not used as it is.

- `centered`: the difference between the center of the bbox of the annotation's outlines and the center of the advance width of the base character's default glyph.
  It is reported when the difference exceeds `center_tolerance` (a ratio to the em: the value divided by UPM). It was decided to
  measure with the bbox of the outlines (differences in the left and right side bearings of letters also count toward the "visible center"). Glyphs with a different advance width are
  checked by `advance-matches-base`, so the reference is the advance width of the default glyph, and the same problem is not
  reported twice.
- `baseline-aligned`: the y at which each letter (each top-level letter component) is placed (its origin; letter shapes are
  assumed to be drawn with the baseline as origin) is counted over all annotation letters, and the most common value is taken as "the
  baseline of the font". When a letter is a composite of a body and a tone mark or similar, it is still counted once per
  letter, not once per part inside it. Glyphs with a letter that differs from that value by more than `baseline_tolerance` (a ratio to the em)
  are reported.
- `min-scale`: the scale at which a letter is drawn (the smaller of the horizontal and vertical scales of the transform) is represented, for each glyph,
  by its smallest letter. The most common scale across all glyphs (rounded to 3 decimal places) is taken as "the usual size",
  and glyphs whose ratio to it is below `min_scale` are reported. When 1 reading is drawn
  larger, the others are still not reported.
- `line-gap`: the line spacing is hhea `ascender - descender + lineGap`. For `top`, the check reports when the gap between
  the top of the annotations on the lower line (the maximum over all annotated glyphs) and the bottom of any character
  that can be on the upper line (the minimum over all glyphs in the cmap, including the parts of Latin letters that go
  below the baseline) is less than `[geometry] min_gap`. For `bottom`, up and down are swapped. The top and bottom of
  glyphs are measured by the `glyf` bbox.
  Only the single worst combination is reported. Line spacing from the usWin values that Windows uses, or from the
  typo values chosen by `USE_TYPO_METRICS`, is not checked.

### Resolving readings (`resolve/`)

| ID | Severity | Minimal | What it checks |
| --- | --- | --- | --- |
| `resolve/methods-agree` | WARN | ○ | The reading resolved from the parts matches the reading resolved from the glyph name (only for fonts where both methods can be used) |

### Format limits and soundness (`format/`)

| ID | Severity | Minimal | What it checks |
| --- | --- | --- | --- |
| `format/glyph-count` | WARN | ○ | At least `glyph_headroom` glyphs are left below the limit of 65,535 glyphs |
| `format/ots` | ERROR | ○ | The font passes OpenType Sanitizer (skipped when it is not installed) |
| `format/tables-parse` | ERROR | ○ | fontTools can read every table (finds a broken GSUB) |
| `format/no-circular-reference` | ERROR | ○ | No composite glyph has a circular reference |
| `format/maxp-composite` | WARN | - | The depth and the number of components of composite glyphs are within the `maxp` values |
| `format/derived-values` | WARN | - | Computed values such as the bbox match the values derived from the outlines |

### Differences from the source font (`source/`, only when the source font is given)

| ID | Severity | Minimal | What it checks |
| --- | --- | --- | --- |
| `source/base-outline` | ERROR | - | The outline of the base character is the same as in the source font |
| `source/other-glyphs` | WARN | - | Glyphs unrelated to annotations (kana, symbols and so on) have not changed |

### Differences between releases (`yomilint diff OLD NEW`)

A report, not a check. It lists the characters whose default reading changed, the phrases whose result changed, and the
glyphs that were added or removed. Both fonts are read with the same spec file.

- **Default readings**: each cmap character is shaped on its own, and the resulting sequence of readings (the glyphs turned into
  readings by the resolver) is compared for the characters that are in the cmap of both fonts. Characters that only one font has are
  listed separately as "added" or "removed".
- **Phrases**: each phrase of the spec's phrase list is shaped with both fonts, and the phrases whose sequences of readings differ are listed.
  By whether they match the expected readings, they are split into `pass->fail` (regression), `fail->pass` (fix) and
  `fail->fail` (still failing, with a changed reading). When one font lacks a character of the
  phrase, the reading on that side is "none" and counts as a failure.
- **Glyphs**: the glyph count, the added names, the removed names, and the number of GSUB lookups (none when there is no GSUB).
- The exit code is 0 even when there are differences. With `--exit-code`, it is 1 when there are differences
  (as with git diff). It is 2 when a font or the spec cannot be read.
- The terminal output shows the first `--limit` items (default 20) of each list, and a count of the rest.
  `--format json` is not cut short.

`format/derived-values` and `source/` are checks that apply to font assembly in general, so their
implementation follows the same approach as otfcc-rs (its mechanism that compares a rebuilt font with the source font),
and the parts that can be shared are grown in the otfcc-rs repository.

## 6. Running and reports

```bash
cd tools/yomilint
python -m yomilint check ../../outputs/Mengshen-HanSerif.ttf --spec mengshen.toml
python -m yomilint check FONT --spec SPEC --format json > report.json
python -m yomilint check FONT --spec SPEC --format html > report.html
python -m yomilint check FONT --spec SPEC --select context/ --fail-on warn
python -m yomilint baseline FONT --spec SPEC -o known.json   # save the current failures as known findings
python -m yomilint diff OLD.ttf NEW.ttf --spec SPEC
```

- `--select` is a prefix match on check IDs (`context/` selects the checks that start with `context/`). It is not a glob.

- Exit code: 1 when there is at least 1 ERROR. `--fail-on warn` makes WARN fail too.
- Each result holds "check ID, severity, subject (character, phrase, glyph), expected value, actual value".
  When one cause produces a large number of failures, they are summarized for each check as a count and the first few.
- The HTML report attaches images of the failed phrases as actually drawn (expected and actual side by side).
  It is implemented in `yomilint/html_report.py`: a single self-contained file, in which the outlines of glyphs are taken with
  fontTools' `SVGPathPen` and made into inline SVG (each glyph once in `<defs>`).
  For the expected side, it picks, among the character's default glyph, its IVS glyphs and its `aalt` glyphs, one that the resolver reads
  as the expected reading. If there is none, it shows "no glyph for this reading". What it draws is the shaping result that the check
  saw when it failed. It is not shaped again at report time (the report shows exactly what the check judged).
- Failures listed in the known findings (baseline) are not counted, and the ones that have been "resolved" are reported.

## 7. Profiles

A profile holds "the rules for normalizing and validating readings" and "the set of checks to use".

| Profile | Form of the reading | Specific rules | Default position |
| --- | --- | --- | --- |
| `generic` | Any string | None | top |
| `pinyin` | Syllable with tone marks (`zhuó`). The neutral tone has no mark | Is in the syllable table. Position of the tone mark. Handling of `ü` | top |
| `zhuyin` | Zhuyin symbols and tone (`ㄓㄨㄛˊ`) | Order of initial, medial and final. Position of the tone mark (the neutral tone goes first) | right |
| `jyutping` | Syllable and tone digit (`zoek6`) | Is in the syllable table | top |
| `furigana` | Kana (`たく`). Readings per phrase exist | Kana only. Okurigana are not part of the annotation | top |

Not all 4 kinds are built from the start. Only the following points are kept from the start.

- Do not assume the annotation position (above, below, left or right). The geometry checks are written in terms of "the direction relative to the base character".
- Do not assume that the unit of reading is "1 character = 1 syllable". Furigana has readings per phrase (jukujikun),
  so the unit of comparison is the HarfBuzz cluster.
- Keep the validity of readings inside the profile, and put no knowledge of pinyin in the core.

## 8. Plan

1. **Minimal version** (`tools/yomilint/` in this repository)
   - The `components` resolver (letters by reverse cmap lookup and glyph-name rules only) and the `names`
     resolver, and the reader of the `mengshen` format.
   - The checks marked "Minimal ○" in section 5, terminal and JSON reports, and the baseline.
   - Run it on the 2 Mengshen typefaces (`scripts/check-built-fonts.sh`). Replacing `test_built_font_gsub.py` and
     `gsub_checker.py` was planned but has not been done (section 1).
   - Development is TDD. Small test fonts are built with fontTools' FontBuilder, and each check gets
     a "font that passes" and a "font that fails".
2. **Extension**: static analysis of the rules, the remaining geometry checks, the HTML report, `diff`, and
   the `source/` checks.
3. **Publishing**: splitting out into a separate repository, settling the name, PyPI, documentation, a GitHub Action,
   a fontbakery external profile, and the `zhuyin` and `furigana` profiles.

## 9. Open questions

- The units of the geometry keys. `center_tolerance` and `baseline_tolerance` became ratios to the em, but
  existing keys such as `min_gap` are still in font units. Making them consistent would be a separate change.
- The name of the tool (`yomilint` is provisional).
- Whether to optionally take in large public data for phrase tests (CC-CEDICT and so on). Its license is
  CC BY-SA, so it would be downloaded, not bundled.
- Whether to check the annotation position in vertical writing (`vert`, `vmtx`).
- How far to handle differences from shapers other than HarfBuzz (DirectWrite, CoreText).
  CI only has HarfBuzz.

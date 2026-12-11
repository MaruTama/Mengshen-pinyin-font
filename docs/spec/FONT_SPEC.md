# Font specification

## Requirements

- Display pinyin for both Simplified and Traditional Chinese
- The scope of Simplified Chinese characters is based on the *[Table of General Standard Chinese Characters](https://en.wikipedia.org/wiki/Table_of_General_Standard_Chinese_Characters)* ([通用规范汉字表](https://blogs.adobe.com/CCJKType/2014/03/china-8105.html))
- The scope of Traditional Chinese characters is based on the *[Big-5-2003](https://en.wikipedia.org/wiki/Big5)* ([五大碼-2003](https://moztw.org/docs/big5/))
- The scope of Japanese Kanji is based on the *[Jōyō_kanji](https://en.wikipedia.org/wiki/J%C5%8Dy%C5%8D_kanji)* ([常用漢字表（平成22年内閣告示第2号）](https://www.bunka.go.jp/kokugo_nihongo/sisaku/joho/joho/kijun/naikaku/kanji/))
- Hiragana (e.g.:あ) and katakana (e.g.:ア) are available

`outputs/merged-mapping-table.txt` lists the 16,029 code points that get pinyin, one line each. In serif the base font maps U+FA0C and U+FA0D to the glyphs of U+5140 and U+55C0, so it draws them with 16,027 glyphs; handwritten has a glyph for each of the 16,029.

### Base Fonts

#### serif

The base is `res/fonts/serif/SourceHanSerifCN-Regular.ttf`, Source Han Serif CN 1.001 with TrueType (glyf) outlines, from [Source-Han-TrueType](https://github.com/Pal3love/Source-Han-TrueType). Source Han Sans is not used. All required Chinese characters are included.
[M+ M Type-1's mplus-1m-medium.ttf](https://mplus-fonts.osdn.jp/about.html) is used for the pinyin part of this font.

#### handwritten

The font used here is based on [小赖字体/Xiaolai Font](https://github.com/lxgw/kose-font).
And remove Hangul characters(a960 #ꥠ ~ d7fb #ퟻ) from this font to reduce glyphs.
[SetoFontSP](https://ja.osdn.net/projects/setofont/releases/p14368) is used for the pinyin part of this font.

## Technical Notes

### How to set the canvas size of the pinyin display area

![Pinyin display area size configuration diagram](../../imgs/outline.png)

The values are set per style in `STYLES` in [src/mengshen/config/styles.py](../../src/mengshen/config/styles.py):

| Value | serif | handwritten | Meaning |
| --- | ---: | ---: | --- |
| `pinyin_canvas.width` | 850 | 800 | Width of the pinyin area |
| `pinyin_canvas.height` | 283.3 | 300 | Height of the pinyin area |
| `pinyin_canvas.base_line` | 935 | 895 | Height of the pinyin letters' baseline above the font's baseline (y = 0) of the Chinese character |
| `pinyin_canvas.tracking` | 22.145 | 5 | Spacing between the pinyin letters |
| `hanzi_canvas.width` | 1000 | 1000 | Expected width of the Chinese character canvas |
| `hanzi_canvas.height` | 1000 | 1000 | Expected height of the Chinese character canvas |

The values are in units of the 1000 × 1000 expected canvas. The builder scales them by the advance width and height of the base font's 一 divided by 1000 (`generate_pronunciation_glyphs` in [src/mengshen/generation/pinyin_glyphs.py](../../src/mengshen/generation/pinyin_glyphs.py)).

### Componentization of the glyfs

glyf can be componentized and referenced.
You can reduce the volume by reusing them, and since they are placed by affine transformation, you can easily set their size and position.

A Chinese character with pinyin is a composite glyph: one reference per pinyin letter (`py_alphabet_*`, moved to its place on the pinyin canvas and scaled) plus a reference to the character without pinyin (`.ss00`). Its shape in serif, for 齑 jī (U+9F51):

```text
"cid48219": {
  "advanceWidth": 2048,
  "advanceHeight": 2628.2,
  "verticalOrigin": ...,
  "references": [
    { "glyph": "py_alphabet_j", "x": ..., "y": ..., "a": ..., "b": 0, "c": 0, "d": ... },
    { "glyph": "py_alphabet_i1", "x": ..., "y": ..., "a": ..., "b": 0, "c": 0, "d": ... },
    { "glyph": "cid48219.ss00", "x": 0, "y": 0, "a": 1, "b": 0, "c": 0, "d": 1 }
  ]
},
```

[Apple-The 'glyf' table](https://developer.apple.com/fonts/TrueType-Reference-Manual/RM06/Chap6glyf.html)
> The transformation entries determine the values of an affine transformation applied to the component prior to its being incorporated into the parent glyph. Given the component matrix [a b c d e f], the transformation applied to the component is:

In the reference, a-d is the value of the affine transformation.
In this tool, using a,d (scale) and x,y (move).

```math
\begin{align*}
  \begin{pmatrix}
    x' \\
    y' \\
  \end{pmatrix}
    =
  \begin{pmatrix}
    a & c & e \\
    b & d & f \\
  \end{pmatrix}
  \begin{pmatrix}
    x \\
    y \\
    1 \\
  \end{pmatrix}
\end{align*}
 ```

<!-- Ref.[extract rotation, scale values from 2d transformation matrix](https://stackoverflow.com/questions/4361242/extract-rotation-scale-values-from-2d-transformation-matrix)
Matrix can calculate the scale, rotation, and shift at one time by raising the dimension.   -->

> [!NOTE]
> Older notes claimed that otfccbuild or the OpenType specification makes glyphs disappear when `a` and `d` have the same value, which led to an offset (`DELTA_4_REFLECTION = 0.001`) being added to `d`. This could not be reproduced with otfcc v0.9.6 or v0.10.4: a full `serif` build with `a == d` kept the same glyph count, emptied no glyphs, and rendered all pinyin correctly with FreeType. The offset has therefore been removed and pinyin letters are scaled uniformly. It has not been checked with CoreText, DirectWrite or Android; if glyphs disappear there, please open an issue.

### feature tag

The GSUB table has two features, `aalt` and `rclt` ([src/mengshen/tables/gsub_table_generator.py](../../src/mengshen/tables/gsub_table_generator.py)).

`aalt` lists the alternate glyphs of a character:

- `lookup_aalt_0` (`gsub_single`): characters with one reading, to `.ss00` (the character without pinyin).
- `lookup_aalt_1` (`gsub_alternate`): characters with two or more readings, to `.ss00` through `.ssNN` (one per reading).

`rclt` switches readings by context (chaining contextual substitution): `lookup_rclt_0` for single substitution, `lookup_rclt_1` for multi substitution and `lookup_rclt_2` for overlapping phrases. The three phrase groups, their output files and the per-character lookups they call are described in [res/phonics/duo_yin_zi/README.md](../../res/phonics/duo_yin_zi/README.md).

Both features are registered for two scripts, the default (`DFLT`) and `hani` (CJK ideographs), as `aalt_00000` / `rclt_00000` and `aalt_00001` / `rclt_00001`. The two of a kind call the same lookups. In early development `calt` and `rclt` stopped taking effect when the font had many features. The notes suspected a limit on the number of features and did not confirm one; the generator keeps to these four.

The table that the generator hands to otfccbuild has this shape (`lookupOrder` lists `lookup_aalt_*`, then `lookup_single_*`, then `lookup_rclt_*`):

```text
"GSUB": {
  "languages": {
    "DFLT_DFLT": { "features": ["aalt_00000", "rclt_00000"] },
    "hani_DFLT": { "features": ["aalt_00001", "rclt_00001"] }
  },
  "features": {
    "aalt_00000": ["lookup_aalt_0", "lookup_aalt_1"],
    "rclt_00000": ["lookup_rclt_0", "lookup_rclt_1", "lookup_rclt_2"],
    ...
  },
  "lookups": {
    "lookup_aalt_0": {
      "type": "gsub_single",
      "subtables": [{ "uni4E01": "uni4E01.ss00", "uni4E03": "uni4E03.ss00", ... }]
    },
    "lookup_aalt_1": {
      "type": "gsub_alternate",
      "subtables": [{ "uni4E00": ["uni4E00.ss00", "uni4E00.ss01", "uni4E00.ss02"], ... }]
    },
    "lookup_single_2": {
      "type": "gsub_single",
      "subtables": [{ "uni884C": "uni884C.ss02", ... }]
    },
    "lookup_rclt_0": {
      "type": "gsub_chaining",
      "subtables": [
        { "match": [["uni94F6"], ["uni884C"]], "apply": [{ "at": 1, "lookup": "lookup_single_2" }], "inputBegins": 1, "inputEnds": 2 },
        ...
      ]
    },
    ...
  }
}
```

`lookup_single_N` holds the N-th reading of each character in `outputs/duoyinzi_single.txt`. For example, 行 has háng as its second reading with the patterns `[~当|发~|银~|…]`, so `lookup_single_2` maps 行 to `.ss02` and `lookup_rclt_0` gets one rule per pattern, with `~` as the changed position. The glyph names here are for illustration; serif names its glyphs `cidNNNNN`.

`lookup_aalt_1` has thousands of entries. caryll otfcc 0.10.4 wrote it broken, which disabled the whole GSUB table; the build uses otfcc-rs for that reason ([docs/dev/BUILD.md](../dev/BUILD.md)).

## Specifications (Constraints)

- This font assumes horizontal writing only
- A font holds at most 65,535 glyphs (`maxp.numGlyphs` is a uint16). The builder stops with an error when the glyf table has more (`FontConstants.MAX_GLYPHS` in `font_config.py`)
- The glyf table is large, so the template step writes it to its own JSON file
- Duplicately defined Chinese characters share one pinyin glyph when the base font's cmap points them at the same glyph. In serif, 兀 U+FA0C and 嗀 U+FA0D share the glyphs of U+5140 and U+55C0. In handwritten each has its own glyph and gets its own pinyin. ⺎ U+2E8E is not in the reading table; in serif's cmap it points at the same glyph as U+5140
- The pinyin letters must come from a fixed-width Latin font
- The json of the standard python library becomes bloated and slow when converted to dict, so use [orjson](https://github.com/ijl/orjson)
    Refer to [Choosing a faster JSON library for Python](https://pythonspeed.com/articles/faster-json-library/),
    [PythonのJSONパーサのメモリ使用量と処理時間を比較してみる](https://postd.cc/memory-use-and-speed-of-json-parsers/)
- `.ssNN` is a glyph-name suffix, not an OpenType `ss01`–`ss20` feature: the font registers only `aalt` and `rclt`. [src/mengshen/variant_glyphs.py](../../src/mengshen/variant_glyphs.py) owns the naming rule; the builder, the phrase tables and Font Studio import it. NN runs from 00 to the number of readings. The most readings in `outputs/merged-mapping-table.txt` is 10 (誒 U+8A92), so the highest is `.ss10`. The builder accepts at most 10 variant-reading slots in `outputs/duoyinzi_single.txt` (`_make_rclt0_feature`)
- A pinyin letter glyph is named by the letter without its tone mark plus the tone number (ī → `py_alphabet_i1`; `simplification_pronunciation` in `src/mengshen/utils/pinyin_utils.py`)
- Pinyin letters without a precomposed Unicode code point (e.g. 呣 m̀, 嘸 m̄, 欸 ê̄) are included in the readings. Letters the pinyin font lacks come from the bundled composed glyphs in [res/fonts/custom_pinyin_glyphs/](/res/fonts/custom_pinyin_glyphs) (regenerate with `python tools/make_bundled_pinyin_glyphs.py`)
- The pinyin letter a is always the single-story ɑ, as taught in Chinese schools (a ā á ǎ à, both styles). The `overrides` section of the same bundles replaces the fonts' own double-story glyphs: serif uses mplus's ɑ plus its tone marks; handwritten uses the body of the Seto font's ǎ plus the other tone marks

- [overwrite.txt](/res/phonics/unicode_mapping_table/overwrite.txt) overrides the readings from pinyin-data (`res/pinyin-data/pinyin.txt`) for these purposes
    1. Register readings of characters that pinyin.txt does not have
    2. Adjust the priority of pronunciation
    3. Add the pronunciation of the "儿" as "r"
    4. Add light tone(轻声), Integrate pronounce of the duplicate Chinese characters

- IVS responds as follows (`build_cmap_uvs` in `src/mengshen/tables/hanzi_variants.py`):

| code | Pinyin glyf |
| ---: | :--- |
| 0xE01E0 | `.ss00`: none, Chinese character only |
| 0xE01E1 | `.ss01`: the standard pronunciation (characters with two or more readings) |
| 0xE01E0 + N | `.ssNN`: the N-th reading in `outputs/merged-mapping-table.txt` |

- A character with one reading has only 0xE01E0.

- The correspondence between ssNN and Pinyin is as follows:

    -> If you don't put the standard pronunciation in ssNN, GSUB will immediately return to the original state when reverting to the standard reading in cmap_uvs.
       Therefore, prepare a glyph for reverting to the standard pronunciation in ss01.

| Naming Rules | glyf type |
| :--- | :--- |
| hanzi_glyf | Chinese character glyf with the standard pronunciation. For a character with two or more readings it is a reference to hanzi_glyf.ss01 |
| hanzi_glyf.ss00 | Chinese character glyf without Pinyin. Pinyin can be changed by simply changing the IVS code. |
| hanzi_glyf.ss01 | (When Chinese character has the variational pronunciation) Chinese character glyf with the standard pronunciation. IVS 0xE01E1 selects it; the rclt rules match hanzi_glyf, not .ss01, so a phrase rule does not change it |
| hanzi_glyf.ss02 | (When Chinese character has the variational pronunciation) After that, Chinese character glyf with the variational pronunciation |

## Design decisions

These are carried over from the early-development notes [NOTE.md](../archive/note2myself/NOTE.md) and [REFERENCE.md](../archive/note2myself/REFERENCE.md).

### Why phrase readings use `rclt`

The notes compared the features that could carry contextual substitution:

- `salt`: does not take effect on Mac.
- `aalt`: shows alternate characters to the user, so it is for a different purpose.
- `calt`: takes effect on Mac. It is contextual alternates, so it is close, and it is also close in that its purpose is not ligatures. It uses [GSUB LookupType 6] chaining contextual substitution, which is the only notation that can express these rules. The feature registry says of `calt` "Script/language sensitivity: Not applicable to ideographic scripts", but Wikipedia says "Chinese is often erroneously said to be ideographic", so the notes conclude it should still be usable for Chinese. This is reasoning in the notes, not a test.
- `ccmp`: takes effect and is supported in many environments, but its purpose is glyph composition and decomposition, so it does not fit.
- `rclt`: similar to `calt`. It was made for Arabic script but applies to any script, and it cannot be turned off.

![can-apply-calt-for-hanzi](../../imgs/can_apply_calt_for_hanzi.png)

Glyphs can write afdko's [chaining contextual substitution](http://adobe-type-tools.github.io/afdko/OpenTypeFeatureFileSpecification.html#5f-gsub-lookuptype-6-chaining-contextual-substitution) syntax. The notes tried this out with Sawarabi Mincho, which has kanji, is small, and uses Unicode-based glyph names. Example:

```text
lookup lookup_0 {
 sub uni884C by uni8846;
 sub C by P;
} lookup_0;
lookup lookup_1 {
 sub A by X;
} lookup_1;
lookup lookup_2 {
 sub A by Y;
} lookup_2;

lookup rclt0 {
 sub [uni4E0D uni9280] uni884C' lookup lookup_0 ;
} rclt0;
lookup rclt1 {
 sub A' lookup lookup_1 A' lookup lookup_2 F;
} rclt1;
lookup rclt2 {
 ignore sub uni80CC uni7740' uni624B;
 sub uni7740' uni624B by d;
} rclt2;
```

### What otfcc's `inputBegins` and `inputEnds` mean

The chaining subtables in otfcc's JSON dump carry `inputBegins` and `inputEnds`. No documentation for them was found, so the notes worked them out from dumps. ttx shows `rclt` as Chaining Context Substitution Format 3 (coverage-based glyph contexts). `match` is the backtrack (prefix), input and lookahead (suffix) sequences in one list, and `inputBegins` / `inputEnds` mark where the input sequence starts and ends in it:

- `inputBegins = min(at)`
- `inputEnds = max(at) + 1`
- For an `ignore` rule, compute both from the marked (`'`) position first, then drop the `at` (the rule applies no lookup).

Method: write the rules in Glyphs, export the font, dump it with otfcc:

```bash
otfccdump -o Sawarabi.json --pretty SawarabiMincho-Regular.otf
cat Sawarabi.json | jq '.GSUB' > Sawarabi_GSUB.json
```

The dump is [tmp/json/Sawarabi_GSUB.json](../../tmp/json/Sawarabi_GSUB.json). Some of the results:

| Rule | `at` | `inputBegins` | `inputEnds` |
| --- | --- | --- | --- |
| `sub [uni4E0D uni9280] uni884C' lookup lookup_0 ;` | 1 | 1 | 2 |
| `sub uni884C' lookup lookup_0 [uni4F1A uni8A71];` | 0 | 0 | 1 |
| `sub A' lookup lookup_1 A' lookup lookup_2 F;` | 0, 1 | 0 | 2 |
| `sub [A B C] D A' lookup lookup_1 A' lookup lookup_2;` | 2, 3 | 2 | 4 |
| `sub [A B C] A' lookup lookup_1 D' A' lookup lookup_2;` | 1, 3 | 1 | 4 |
| `ignore sub uni80CC uni7740' uni624B;` | none | 1 | 2 |

The generator in [src/mengshen/tables/gsub_table_generator.py](../../src/mengshen/tables/gsub_table_generator.py) writes only rules whose input is one glyph: `inputBegins` is the changed position and `inputEnds` is that position + 1. A single-substitution rule changes its one character. A multi-substitution or overlapping phrase gets one rule per character it changes (`_phrase_rules`), with the rest of the phrase as backtrack and lookahead. A context position of such a rule matches the original glyph and the glyph of the reading the phrase gives that character, so a character that an agreeing phrase already changed still counts as context. The input matches only the original glyph, so a reading chosen with an IVS selector is never replaced. An `ignore` rule sets the marked position and position + 1 with an empty `apply`. With one-glyph inputs a rule never hides a rule that starts on a later character, which a rule with a longer input does (`sub A' lookup lookup_1 A' lookup lookup_2 F;` consumes both `A`).

### Font names under the OFL

Source Han Serif is under the SIL Open Font License. The notes quote a rule of that license: a modified font may not include the original font's name in its own name ([源ノ明朝をいろいろなフォントと縦組みで比較してみた](https://silight.hatenablog.jp/entry/2017/04/04/170908)).

## Terminology Used

```mermaid
flowchart TD
    phrase["<b>phrase</b><br/>学校"]
    hanzi["<b>character</b> (hanzi)<br/>校"]
    pinyin["<b>pinyin</b><br/>校 = [xiào, jiào, jiǎo, qiāo]"]
    normal["<b>normal pronunciation</b><br/>xiào"]
    variational["<b>variational pronunciation</b><br/>jiào, jiǎo, qiāo"]
    pron["<b>pronunciation</b><br/>xiào"]
    latin["<b>Latin alphabet</b><br/>à"]

    phrase -- "is a run of" --> hanzi
    hanzi -- "has" --> pinyin
    pinyin -- "first entry" --> normal
    pinyin -- "every other entry" --> variational
    normal -- "is a" --> pron
    variational -- "is a" --> pron
    pron -- "is written with" --> latin
```

| Term | Meaning | Example |
| --- | --- | --- |
| phrase | A run of characters | 学校 |
| character (hanzi) | One Chinese character | 校 |
| pinyin | The readings that belong to a character, as a list | 校 = [xiào, jiào, jiǎo, qiāo] |
| normal pronunciation | The first reading in the list; the one shown by default | xiào (as in 学校) |
| variational pronunciation | Any other reading in the list | jiào (as in 校对), jiǎo, qiāo |
| pronunciation | One reading | xiào |
| Latin alphabet | One letter of a reading | à |

"pinyin" means almost the same as "pronunciation". This document uses "pinyin" for the concept of the readings that correspond to a character.

## References

## Heteronyms ([多音字](https://zh.wikipedia.org/wiki/%E5%A4%9A%E9%9F%B3%E5%AD%97))

- [中国語の多音字辞典（Chinese Duoyinzi Dictionary）](https://dokochina.com/duoyinzi.htm)
- [ユーウェン中国語講座 - 多音字](https://yuwen.zaich.com/intermediate/duoyinzi)
- [常用多音字表](http://xh.5156edu.com/page/18317.html)
- [104个汉字多音字一句话总结](http://news.sina.com.cn/c/2017-03-19/doc-ifycnikk1155875.shtml)

## Dictionary Sites

- [baidu汉语](https://hanyu.baidu.com/)
- [汉典](https://www.zdic.net/)

## Opentype Specification

- [OpenType™ Feature File Specification](http://adobe-type-tools.github.io/afdko/OpenTypeFeatureFileSpecification.html#5f-gsub-lookuptype-6-chaining-contextual-substitution)
- [西暦表記を元号による表記にするフォント](http://mottainaidtp.seesaa.net/article/425166883.html)
- [IVD/IVSとは](https://mojikiban.ipa.go.jp/1292.html)
- [OpenType フォント・フォーマット](https://aznote.jakou.com/prog/opentype/index.html)

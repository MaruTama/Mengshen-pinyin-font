# Font specification

## Requirements

- Display pinyin for both Simplified and Traditional Chinese
- The scope of Simplified Chinese characters is based on the *[Table of General Standard Chinese Characters](https://en.wikipedia.org/wiki/Table_of_General_Standard_Chinese_Characters)* ([通用规范汉字表](https://blogs.adobe.com/CCJKType/2014/03/china-8105.html))
- The scope of Traditional Chinese characters is based on the *[Big-5-2003](https://en.wikipedia.org/wiki/Big5)* ([五大碼-2003](https://moztw.org/docs/big5/))
- The scope of Japanese Kanji is based on the *[Jōyō_kanji](https://en.wikipedia.org/wiki/J%C5%8Dy%C5%8D_kanji)* ([常用漢字表（平成22年内閣告示第2号）](https://www.bunka.go.jp/kokugo_nihongo/sisaku/joho/joho/kijun/naikaku/kanji/))
- Hiragana (e.g.:あ) and katakana (e.g.:ア) are available

There are 16,026 characters targeted for pinyin display.

### Base Fonts

#### han-serif

The font used here is based on [Source-Han-TrueType](https://github.com/Pal3love/Source-Han-TrueType).
This is a TTF version of [Source Han Sans](https://github.com/adobe-fonts/source-han-sans)/[Source Han Serif](https://github.com/adobe-fonts/source-han-serif) with reduced file size. All required Chinese characters are included.
[M+ M Type-1's mplus-1m-medium.ttf](https://mplus-fonts.osdn.jp/about.html) is used for the pinyin part of this font.

#### handwritten

The font used here is based on [小赖字体/Xiaolai Font](https://github.com/lxgw/kose-font).
And remove Hangul characters(a960 #ꥠ ~ d7fb #ퟻ) from this font to reduce glyphs.
[SetoFontSP](https://ja.osdn.net/projects/setofont/releases/p14368) is used for the pinyin part of this font.

## Technical Notes

### How to set the canvas size of the pinyin display area

![Pinyin display area size configuration diagram](../../imgs/outline.png)

```json
    # han_serif
    METADATA_FOR_PINYIN = {
        "pinyin_canvas":{
            "width"    : 850,   # The width of the canvas.
            "height"   : 283.3, # The height of the canvas.
            "base_line": 935,   # The height from the bottom of the Chinese character canvas to pinyin canvas.
            "tracking" : 22.145 # Character spacing in the pinyin display area (Tracking is about uniform spacing across a text selection).
        },
        "expected_hanzi_canvas":{
            "width" : 1000, # Expected Width of the Chinese character canvas.
            "height": 1000, # Expected height of the Chinese character canvas.
        }
    }
```

```json
    # handwritten
    METADATA_FOR_PINYIN = {
        "pinyin_canvas":{
            "width"    : 800,   # The width of the canvas.
            "height"   : 300,   # The height of the canvas.
            "base_line": 895,   # The height from the bottom of the Chinese character canvas to pinyin canvas.
            "tracking" : 5      # Character spacing in the pinyin display area (Tracking is about uniform spacing across a text selection).
        },
        "expected_hanzi_canvas":{
            "width" : 1000, # Expected Width of the Chinese character canvas.
            "height": 1000, # Expected height of the Chinese character canvas.
        }
    }
```

refer to [pinyin_glyph.py](https://github.com/MaruTama/Mengshen-pinyin-font/blob/e5d6e9e1770d849d6c17016683faf7c04d028473/src/pinyin_glyph.py#L10-L13), [config.py](https://github.com/MaruTama/Mengshen-pinyin-font/blob/e5d6e9e1770d849d6c17016683faf7c04d028473/src/config.py#L11-L41)

### Componentization of the glyfs

glyf can be componentized and referenced.
You can reduce the volume by reusing them, and since they are placed by affine transformation, you can easily set their size and position.

Reference usage examples:

```json
"cid48219": {
  "advanceWidth": 2048,
  "advanceHeight": 2628.2,
  "verticalOrigin": 1803,
  "references": [
    {
      "glyph": "arranged_ji1", "x": 0, "y": 0, "a": 1, "b": 0, "c": 0, "d": 1
    },
    {
      "glyph": "cid48219.ss00", "x": 0, "y": 0, "a": 1, "b": 0, "c": 0, "d": 1
    }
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
> Older notes claimed that otfccbuild or the OpenType specification makes glyphs disappear when `a` and `d` have the same value, which led to an offset (`DELTA_4_REFLECTION = 0.001`) being added to `d`. This could not be reproduced with otfcc v0.9.6 or v0.10.4: a full `han_serif` build with `a == d` kept the same glyph count, emptied no glyphs, and rendered all pinyin correctly with FreeType. The offset has therefore been removed and pinyin letters are scaled uniformly. It has not been checked with CoreText, DirectWrite or Android; if glyphs disappear there, please open an issue.

### feature tag

`aalt` is set to display the alternative characters.

- `aalt_0` is set to "gsub_single". In use case, a symbol character and when the pronunciation changes only one Chinese character.
- `aalt_1` is set to `gsub_alternate`. In use case, When the pronunciation changes two or more Chinese characters.

`rclt` is used for homograph substitution.
This feature is used for chaining contextual substitution

- Single substitution (`single`) is phrases where the pronunciation changes for 0 or 1 Chinese character.
- Multi substitution (`multi`) is phrases where the pronunciation changes for 2 or more Chinese characters.
- Overlapping phrases (`overlap`) is phrases that contain one another with conflicting readings, or where the longer phrase needs a substitution the shorter one does not make.
  [to details](../../res/phonics/duo_yin_zi/README.md)

The output files and GSUB lookup names are:

| Name | Output file | rclt lookup | Per-character lookup |
| --- | --- | --- | --- |
| Single substitution | `outputs/duoyinzi_single.txt` | `lookup_rclt_0` | `lookup_single_N` |
| Multi substitution | `outputs/duoyinzi_multi.json` | `lookup_rclt_1` | `lookup_multi_N` |
| Overlapping phrases | `outputs/duoyinzi_overlap.json` | `lookup_rclt_2` | `lookup_overlap_N` |

## Specifications (Constraints)

- This font assumes horizontal writing only
- The glyf table can only store up to 65536
- The glyf table is large, save it as another json
- Duplicately defined Chinese characters (⺎:U+2E8E, 兀:U+5140, 兀:U+FA0C and 嗀:U+55C0, 嗀:U+FA0D) share one pinyin glyph when the base font's cmap points them at the same glyph (han_serif). Where the base font has a separate glyph for each (U+FA0C and U+FA0D in handwritten), each one gets its own pinyin.
- The only font that can be used as a glyf is Fixed-width latin alphabet only
- The json of the standard python library becomes bloated and slow when converted to dict, so use [orjson](https://github.com/ijl/orjson)
    Refer to [Choosing a faster JSON library for Python](https://pythonspeed.com/articles/faster-json-library/),
    [PythonのJSONパーサのメモリ使用量と処理時間を比較してみる](https://postd.cc/memory-use-and-speed-of-json-parsers/)
- ssNN range from ss00 - 20
    Refer to [Tag: 'ss01' - 'ss20'](https://docs.microsoft.com/en-us/typography/opentype/spec/features_pt#-tag-ss01---ss20)
- Chinese Pinyin is simplified in the glyf table (yī -> yi1)
- Pinyin letters without a precomposed Unicode code point (e.g. 呣 m̀, 嘸 m̄, 欸 ê̄) are included in the readings. Letters the pinyin font lacks come from the bundled composed glyphs in [res/fonts/custom_pinyin_glyphs/](/res/fonts/custom_pinyin_glyphs) (regenerate with `python tools/make_bundled_pinyin_glyphs.py`)
- The pinyin letter a is always the single-story ɑ, as taught in Chinese schools (a ā á ǎ à, both styles). The `overrides` section of the same bundles replaces the fonts' own double-story glyphs: han_serif uses mplus's ɑ plus its tone marks; handwritten uses the body of the Seto font's ǎ plus the other tone marks

- [overwrite.txt](/res/phonics/unicode_mapping_table/overwrite.txt) has been added phrase for various purposes
    1. Register Pinyin that can not be acquired by pypinyin
    2. Adjust the priority of pronunciation
    3. Add the pronunciation of the "儿" as "r"
    4. Add light tone(轻声), Integrate pronounce of the duplicate Chinese characters

- IVS responds as follows:

| code | Pinyin glyf |
| ---: | :--- |
| 0xE01E0 | None. Chinese character only |
| 0xE01E1 | With the standard pronunciation |
| 0xE01E2 | With the variational pronunciation |

- The correspondence between ssNN and Pinyin is as follows:

    -> If you don't put the standard pronunciation in ssNN, GSUB will immediately return to the original state when reverting to the standard reading in cmap_uvs.
       Therefore, prepare a glyph for reverting to the standard pronunciation in ss01.

| Naming Rules | glyf type |
| :--- | :--- |
| hanzi_glyf | Chinese character glyf with the standard pronunciation |
| hanzi_glyf.ss00 | Chinese character glyf without Pinyin. Pinyin can be changed by simply changing the IVS code. |
| hanzi_glyf.ss01 | (When Chinese character has the variational pronunciation) Chinese character glyf with the standard pronunciation (duplicates with hanzi_glyf, but replaces it by overriding GSUB replacements) |
| hanzi_glyf.ss02 | (When Chinese character has the variational pronunciation) After that, Chinese character glyf with the variational pronunciation |

- The name of the lookup table is free, but it obeys the following rules to reveal the reference source

| lookup table name | reference source |
| ---: | :--- |
| lookup_single_N | single substitution (N is the reading number, starting at 2) |
| lookup_multi_N | multi substitution |
| lookup_overlap_N | overlapping phrases |

- The order of 1~n in [duoyinzi_single.txt](../../outputs/duoyinzi_single.txt) follows [merged-mapping-table.txt](../../outputs/merged-mapping-table.txt). Number 1 is the standard reading, and the order matches ss0N.

e.g.:

```csv
U+5F3A: qiáng,qiǎng,jiàng  #强
```

```csv
1, 强, qiáng, [~调|~暴|~度|~占|~攻|加~|~奸|~健|~项|~行|~硬|~壮|~盗|~权|~制|~盛|~烈|~化|~大|~劲]
2, 强, qiǎng, [~求|~人|~迫|~辩|~词夺理|~颜欢笑]
3, 强, jiàng, [~嘴|倔~]
```

- lookup rclt summarizes the reading pattern by. `lookup_rclt_0` is single substitution. `lookup_rclt_1` is multi substitution. `lookup_rclt_2` is overlapping phrases.
- [duoyinzi_multi.json](../../outputs/duoyinzi_multi.json) and [duoyinzi_overlap.json](../../outputs/duoyinzi_overlap.json) a notation similar to [Glyphs](https://glyphsapp.com/) and [OpenType™ Feature File](http://adobe-type-tools.github.io/afdko/OpenTypeFeatureFileSpecification.html#5.f)
- ignore tag specifies the phrase to be affected. And attach a single quote to a specific character that is affected.
    Refer to ignore tag in [duoyinzi_overlap.json](../../outputs/duoyinzi_overlap.json).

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

The generator follows these rules in [src/refactored/tables/gsub_table_generator.py](../../src/refactored/tables/gsub_table_generator.py): single substitution sets `at_pos` and `at_pos + 1` (lines 391-392), multi substitution and overlapping phrases set `min(ats)` and `max(ats) + 1` (lines 458-459 and 559-560), and an `ignore` rule sets the marked position and position + 1 with an empty `apply` (lines 530-532).

### Font names under the OFL

Source Han Serif is under the SIL Open Font License. The notes quote a rule of that license: a modified font may not include the original font's name in its own name ([源ノ明朝をいろいろなフォントと縦組みで比較してみた](https://silight.hatenablog.jp/entry/2017/04/04/170908)).

## Terminology Used

![Typography terminology diagram](../../imgs/terminology.png)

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

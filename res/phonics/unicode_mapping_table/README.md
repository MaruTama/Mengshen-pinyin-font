# About Pinyin table

The script is `src/mengshen/phonics/make_unicode_pinyin_map_table.py`. Its paths are from the repository root, so it can be run from any directory:

```bash
python -m mengshen.phonics.make_unicode_pinyin_map_table
```

## Creation procedure of Pinyin table

1. Read the code points of the target characters from the two tables in `res/download_unicode_tables/`: [Simplified Chinese](http://hanzidb.org/TGSCC-Unicode.txt) (`TGSCC-Unicode.txt`) and [Traditional Chinese](https://moztw.org/docs/big5/table/big5_2003-u2b.txt) (`big5_2003-u2b.txt`). The script uses these committed copies; it does not download them
2. Look up the readings of each character in `res/pinyin-data/pinyin.txt` and write `TGSCC-mapping-table.txt` and `BIG5-mapping-table.txt`. A character pinyin.txt does not have gets `unknown`. Without pinyin.txt (the submodule is not checked out) the script stops. Big5 code points in U+00A7–U+33D5, U+E000–U+F6B0 and U+FE30–U+FFE5 (letters, symbols, kana, private use, vertical, half-width and full-width forms) are dropped
3. Merge the two with the lines of [overwrite.txt](overwrite.txt) and write [outputs/merged-mapping-table.txt](../../../outputs/merged-mapping-table.txt) in code point order. An overwrite.txt line replaces the readings of the same code point; a code point the two tables do not have is added, as U+8BF6 is

After this, regenerate the phrase tables and the dictionary in order: see [Build](../../../docs/dev/BUILD.md#1-regenerate-the-tables).

## Source of readings (pinyin-data)

Readings come from the `res/pinyin-data` submodule, which points to [u21d4e/pinyin-data](https://github.com/u21d4e/pinyin-data), a fork of [mozillazg/pinyin-data](https://github.com/mozillazg/pinyin-data).

- The goal is for pinyin-data alone to be the source of readings, with overwrite.txt limited to small project-specific fixes.
- Reading errors are fixed in the fork first (so they can be used right away) and sent upstream as PRs. Once upstream adopts a fix, the matching overwrite.txt line is removed.
- The inventory of overwrite.txt is tracked in [#75](https://github.com/u21d4e/Mengshen-pinyin-font/issues/75).

## Outputs

The format of the unicode table conforms to [pinyin-data](https://github.com/mozillazg/pinyin-data/blob/master/pinyin.txt).
overwrite.txt is used for the following purposes.

- Add readings for characters that pinyin.txt does not have
- Adjust pronunciation priority
- Add the `儿's 'r'`
- Add a light tone, And unify the pronunciation of duplicate hanzi
- Readings whose letters have no precomposed Unicode code point (e.g. `呣/m̀`, `嘸/m̄`, `欸/ê̄`) are kept. Their pinyin glyphs come from the pinyin font, or from the bundled composed glyphs in [res/fonts/custom_pinyin_glyphs/](../../fonts/custom_pinyin_glyphs) when the font lacks them. Capitalized forms (e.g. Ḿ, Ế, Ề) are not used.

### File directories

```text
outputs
   └── merged-mapping-table.txt -> integrated unicode table of traditional and simplified chinese unicode tables (overwrite.txt was reflected)
```

```text
res/download_unicode_tables
         ├── big5_2003-u2b.txt -> Scope of traditional Chinese
         └── TGSCC-Unicode.txt -> Scope of Simplified Chinese
```

```text
.
├── BIG5-mapping-table.txt           -> Traditional Chinese target scope unicode table
├── README.md
├── TGSCC-mapping-table.txt          -> Simplified Chinese target scope unicode table
├── joyokanjihyo_20101130.txt        -> Jōyō kanji list (read only by tools/count_character.py)
├── make_unicode_pinyin_map_table.py -> script for creation unicode table
└── overwrite.txt                    -> Table for modification. Overwrite merged-mapping-table.txt. (Editable)
```

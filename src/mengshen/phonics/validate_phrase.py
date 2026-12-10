"""phrases.txt を検査し、語句の振り分けを表示する（outputs は書かない）。

    python -m mengshen.phonics.validate_phrase [--source PATH] [--mapping PATH]

止める誤り（終了コード 1）:

- 書式（`語句: 読み/読み`、音節の数 = 字数）
- 同じ語句が 2 回以上ある
- merged-mapping-table.txt に無い字、その字の読みに無い読み
- 同じ読みで含み合い、含む語句が何も足さない（1 字置換どうしは、含まれる語句が
  置き換えをしない場合も。短い方だけ残す）

含み合って読みが食い違う語句は誤りではなく、重なり語句になる。同じ読みの
含み合いで含む語句にだけ必要な置き換えがある語句も誤りではなく、1 字置換か
複数字置換になる。
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import phrase_source


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=phrase_source.SOURCE_FILE)
    parser.add_argument(
        "--mapping", type=Path, default=phrase_source.MAPPING_TABLE_FILE
    )
    args = parser.parse_args(argv)

    table = phrase_source.load_reading_table(args.mapping)
    try:
        phrases = phrase_source.load_phrases(args.source)
        errors = phrase_source.check_entries(phrases, table)
        if not errors:
            analysis = phrase_source.analyze(phrases, table)
            errors = phrase_source.check_containments(analysis, table)
    except phrase_source.PhraseSourceError as error:
        errors = [str(error)]
    if errors:
        print(f"Error: {args.source}")
        for error in errors:
            print("  " + error)
        return 1

    result = analysis.classification
    print("success!")
    print(f"single substitution: {len(result.single)} phrases")
    print(f"multi substitution: {len(result.multi)} phrases")
    for family in result.overlap:
        print("overlapping phrases: " + ", ".join(p.text for p in family))
    return 0


if __name__ == "__main__":
    sys.exit(main())

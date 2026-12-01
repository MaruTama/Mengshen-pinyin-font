#!/usr/bin/env python
"""phrases.txt を検査し、語句の振り分けを表示する（outputs は書かない）。

    python validate_phrase.py [--source PATH] [--mapping PATH]

止める誤り（終了コード 1）:

- 書式（`語句: 読み/読み`、音節の数 = 字数）
- 同じ語句が 2 回以上ある
- merged-mapping-table.txt に無い字、その字の読みに無い読み
- 1 字置換の語句どうしが同じ読みで含み合う（短い方だけ残す）

含み合って読みが食い違う語句は誤りではなく、重なり語句になる。
"""

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

import phrase_source


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=phrase_source.SOURCE_FILE)
    parser.add_argument(
        "--mapping", type=Path, default=phrase_source.MAPPING_TABLE_FILE
    )
    args = parser.parse_args(argv)

    table = phrase_source.load_reading_table(args.mapping)
    try:
        phrases = phrase_source.load_phrases(args.source)
        errors = phrase_source.check(phrases, table)
    except phrase_source.PhraseSourceError as error:
        errors = [str(error)]
    if errors:
        print("Error: {}".format(args.source))
        for error in errors:
            print("  " + error)
        return 1

    result = phrase_source.classify(phrases, table)
    print("success!")
    print("single substitution: {} phrases".format(len(result.pattern_one)))
    print("multi substitution: {} phrases".format(len(result.pattern_two)))
    for family in result.exceptional:
        print("overlapping phrases: " + ", ".join(p.text for p in family))
    return 0


if __name__ == "__main__":
    sys.exit(main())

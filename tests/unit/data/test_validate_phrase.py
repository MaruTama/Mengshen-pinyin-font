# -*- coding: utf-8 -*-
"""validate_phrase.py（語句表の検証スクリプト）の特性化テスト。

入力には res/phonics/duo_yin_zi/phrase_testcase.txt を使う。このファイルは
「validate_phrase.py が有効的に働くかどうかの確認に使ったテストケース」で、
節ごとに「何を確かめたいか」が見出しコメントに書かれている。

phrase_testcase.txt はそのまま検査関数へ渡せない（コメント行・読みのない行・
字の注釈行があり、各行を ``split(': ')`` で 2 つに分ける関数が例外になる）。
そこでテスト側で見出しの文字列から節を探し、読みの付いた行だけを tmp_path の
一時ファイルへ書き出して渡す。行番号は使わない。

依存するもの（既存の test_pattern_table_consistency.py と同じ流儀）:
- outputs/merged-mapping-table.txt: validate_phrase が import 時に既定の読みを
  引く。tests の外で生成済みの tracked ファイルを読むだけで、書き換えない。
- カレントディレクトリ: pinyin_getter が相対パス（../../../../outputs）で読むため、
  スクリプトのディレクトリへ cwd を切り替えて import する。
- res/phonics/duo_yin_zi/phrase_of_pattern_{one,two}.txt: 「問題のない入力」。

このテストは今の既定の読み（merged-mapping-table.txt の先頭の読み）に追従する。
既定の読みを変えたら、phrase_testcase.txt の注釈（`字: 前 -> 後` の「前」）も
合わせて直すこと。食い違うと TestAnnotationsMatchDefaults が、どの字の注釈を
どの値に直せばよいかを表示して落ちる。
"""

import importlib
import os
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
DUO_YIN_ZI_DIR = PROJECT_ROOT / "res" / "phonics" / "duo_yin_zi"
SCRIPTS_DIR = DUO_YIN_ZI_DIR / "scripts"
TESTCASE_FILE = DUO_YIN_ZI_DIR / "phrase_testcase.txt"
PATTERN_ONE_FILE = DUO_YIN_ZI_DIR / "phrase_of_pattern_one.txt"
PATTERN_TWO_FILE = DUO_YIN_ZI_DIR / "phrase_of_pattern_two.txt"

# phrase_testcase.txt の節の見出し（出現順）。見出しの行は '#' で始まり、
# この文字列を含む。節は次の見出しの行までとする。
HEADING_DUPLICATE = "# 単純な重複"
HEADING_AFFECT = "# 他のパターンに影響するテスト"
HEADING_REPEATED_CHAR = "# 単語中に複数の文字が存在するテスト"
HEADING_DUOYINZI = "# 多音字が複数あるテスト"
HEADING_DE = "# 地 の構造助詞 de"
HEADING_DATA = "以下、データ"
HEADINGS = [
    HEADING_DUPLICATE,
    HEADING_AFFECT,
    HEADING_REPEATED_CHAR,
    HEADING_DUOYINZI,
    HEADING_DE,
    HEADING_DATA,
]

IDEOGRAPHIC_SPACE = "　"  # 全角空白


# --------------------------------------------------------------------------
# phrase_testcase.txt を節ごとに取り出すヘルパー
# --------------------------------------------------------------------------
def _all_lines():
    return TESTCASE_FILE.read_text(encoding="utf-8").split("\n")


def _heading_index(lines, heading):
    found = [i for i, ln in enumerate(lines) if ln.startswith("#") and heading in ln]
    assert len(found) == 1, f"見出し {heading!r} が {len(found)} 箇所ある"
    return found[0]


def section(heading):
    """見出し ``heading`` の次の行から、次の見出しの行の手前までを返す。"""
    lines = _all_lines()
    start = _heading_index(lines, heading)
    pos = HEADINGS.index(heading)
    if pos + 1 < len(HEADINGS):
        end = _heading_index(lines, HEADINGS[pos + 1])
    else:
        end = len(lines)
    return lines[start + 1 : end]


def is_reading_line(line):
    """``語句: 読み/読み`` の行か（コメント・注釈・読みのない行を除く）。"""
    if line.startswith(("#", " ", IDEOGRAPHIC_SPACE)):
        return False
    return ": " in line


def is_annotation_line(line):
    """`` 字: 元の読み -> 置き換え後の読み`` の注釈行か（行頭が空白）。"""
    return line.startswith((" ", IDEOGRAPHIC_SPACE)) and " -> " in line


def reading_lines(lines):
    return [ln for ln in lines if is_reading_line(ln)]


def annotated_blocks(lines):
    """読みの行と、直後に続く注釈行を (行, [(字, 前, 後), ...]) にまとめる。"""
    blocks: list[tuple[str, list[tuple[str, str, str]]]] = []
    for ln in lines:
        if is_reading_line(ln):
            blocks.append((ln, []))
        elif is_annotation_line(ln) and blocks:
            hanzi, change = ln.strip().replace(IDEOGRAPHIC_SPACE, "").split(": ", 1)
            before, after = (s.strip() for s in change.split(" -> "))
            blocks[-1][1].append((hanzi, before, after))
    return blocks


def intended_changes(annotations):
    """注釈のうち「標準の読みから別の読みへ置き換わる」字の数。"""
    return sum(1 for _, before, after in annotations if before != after)


def write_phrase_file(tmp_path, lines, name="phrases.txt"):
    path = tmp_path / name
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(path)


def phrase_of(line):
    return line.rstrip("\n").split(": ")[0]


@pytest.fixture(scope="module")
def vp():
    """validate_phrase を import する（相対パス依存のため cwd を切り替える）。"""
    old_cwd = os.getcwd()
    os.chdir(SCRIPTS_DIR)
    sys.path.insert(0, str(SCRIPTS_DIR))
    try:
        yield importlib.import_module("validate_phrase")
    finally:
        sys.path.remove(str(SCRIPTS_DIR))
        os.chdir(old_cwd)


# --------------------------------------------------------------------------
# 期待どおりにならない語句は理由つきの strict xfail にする。
# 原因を直すと想定外に成功して落ちるので、そのとき xfail を外す。
# --------------------------------------------------------------------------
def stale(reason):
    return pytest.mark.xfail(reason=reason, strict=True)


# --------------------------------------------------------------------------
# 入力に使えない行があること（ファイル全体は渡せない）
# --------------------------------------------------------------------------
class TestWholeTestcaseFileIsNotValidInput:
    """phrase_testcase.txt をそのまま渡すと、行を 2 つに分けられず例外になる。"""

    @pytest.mark.parametrize(
        "func_name",
        [
            "get_duplicate_phrase",
            "get_duplicate_pattern_of_phrase",
            "get_multiple_replacement_by_duoyinzi",
            "get_phrase_dict",
        ],
    )
    def test_whole_file_raises_value_error(self, vp, func_name):
        """最初の行（# のコメント）に ': ' が無く、 ``[a, b] = split`` が落ちる。"""
        with pytest.raises(ValueError):
            getattr(vp, func_name)(str(TESTCASE_FILE))

    def test_annotation_line_is_split_but_char_is_unknown(self, vp, tmp_path):
        """注釈行（` 占: zhàn -> zhān`）は分けられるが、行頭の空白が語句に残り、
        標準の読みの表に無い字として KeyError になる。"""
        path = write_phrase_file(tmp_path, [" 占: zhàn -> zhān"])
        with pytest.raises(KeyError):
            vp.get_multiple_replacement_by_duoyinzi(path)


# --------------------------------------------------------------------------
# get_duplicate_phrase: 「単純な重複」
# --------------------------------------------------------------------------
class TestGetDuplicatePhrase:
    """同じ語句が 2 回以上書かれていれば、その語句を返す（単純な記述ミス）。"""

    def test_simple_duplicate_section_returns_odd_number(self, vp, tmp_path):
        """節「単純な重複」: 奇数 が 2 行ある → 奇数 が重複として返る。"""
        lines = reading_lines(section(HEADING_DUPLICATE))
        assert [phrase_of(ln) for ln in lines] == ["奇数", "奇数"]  # 入力の確認
        path = write_phrase_file(tmp_path, lines)

        assert vp.get_duplicate_phrase(path) == ["奇数"]

    def test_no_duplicate_returns_empty(self, vp, tmp_path):
        """重複のない入力（節「単純な重複」の 1 行だけ）では何も返らない。"""
        lines = reading_lines(section(HEADING_DUPLICATE))[:1]
        path = write_phrase_file(tmp_path, lines)

        assert vp.get_duplicate_phrase(path) == []

    def test_same_phrase_with_different_readings_is_duplicate(self, vp, tmp_path):
        """読みが違っても語句が同じなら重複（節「以下、データ」の 背弃）。

        データ節には 背弃: bēi/qì と 背弃: bèi/qì の 2 行がある。
        """
        lines = [
            ln for ln in reading_lines(section(HEADING_DATA)) if phrase_of(ln) == "背弃"
        ]
        assert len(lines) == 2 and lines[0] != lines[1]  # 入力の確認
        path = write_phrase_file(tmp_path, lines)

        assert vp.get_duplicate_phrase(path) == ["背弃"]

    @pytest.mark.parametrize("table_file", [PATTERN_ONE_FILE, PATTERN_TWO_FILE])
    def test_real_phrase_tables_have_no_duplicate(self, vp, table_file):
        """本体の語句表（pattern_one / pattern_two）には重複がない。"""
        assert vp.get_duplicate_phrase(str(table_file)) == []


# --------------------------------------------------------------------------
# get_duplicate_pattern_of_phrase: 「他のパターンに影響するテスト」
# --------------------------------------------------------------------------
# 節の見出し直下には、読みのない語句だけの行が並ぶ。これは「データ節にある
# この語句は、他の語句の一部になっているので検出されるはず」という覚え書き。
# 各語句について、データ節から「その語句を含む行」だけを集めて入力にする。
AFFECTING_PHRASES = [
    "阿谀",  # 胶阿谀・阿谀谄媚 の一部
    "萝卜",  # 胡萝卜
    "的确",  # 的确良
    "强人",  # 强人所难
    "空洞",  # 防空洞
    "空子",  # 钻空子
    "累累",  # 罪行累累（注釈: こっちを残す）
    "漂白",  # 漂白粉
    "漂亮",  # 漂亮话
    "扫帚",  # 扫帚星
    "高兴",  # （データ節には含む語句が残っていない。下の STALE_AFFECT）
    "要不",  # 要不然
    "着手",  # 背着手（注釈: 両方とも残す）
    "轴子",  # 大轴子・压轴子（注釈: 両方とも残す）
]
STALE_AFFECT = {
    "高兴": (
        "データ節にも本体の語句表（phrase_of_pattern_one/two）にも、高兴 を含む"
        "別の語句が無く（高兴 の 1 行だけ）、検出される材料が無い。含む語句を"
        "読み付きで足すまで xfail"
    ),
}
AFFECT_PARAMS = [
    pytest.param(p, marks=stale(STALE_AFFECT[p])) if p in STALE_AFFECT else p
    for p in AFFECTING_PHRASES
]


class TestGetDuplicatePatternOfPhrase:
    """他の語句の一部になっている語句（含み合う語句）を返す。"""

    def test_affect_section_lists_bare_phrases(self):
        """節の見出し直下の語句だけの行が、上のテスト対象と一致している。"""
        bare = [
            ln.split(" ")[0]
            for ln in section(HEADING_AFFECT)
            if ln and not ln.startswith("#")
        ]
        assert bare == AFFECTING_PHRASES

    @pytest.mark.parametrize("phrase", AFFECT_PARAMS)
    def test_phrase_contained_in_another_is_returned(self, vp, tmp_path, phrase):
        """データ節の、その語句を含む行だけを渡すと、その語句が返る。"""
        data = reading_lines(section(HEADING_DATA))
        lines = [ln for ln in data if phrase in phrase_of(ln)]
        assert any(phrase_of(ln) == phrase for ln in lines)  # 自身の行がある
        path = write_phrase_file(tmp_path, lines)

        assert vp.get_duplicate_pattern_of_phrase(path) == [phrase]

    def test_contained_phrase_is_returned_but_container_is_not(self, vp, tmp_path):
        """含まれる側（阿谀）だけが返り、含む側（胶阿谀・阿谀谄媚）は返らない。"""
        data = reading_lines(section(HEADING_DATA))
        lines = [ln for ln in data if "阿谀" in phrase_of(ln)]
        assert {phrase_of(ln) for ln in lines} == {"阿谀", "胶阿谀", "阿谀谄媚"}
        path = write_phrase_file(tmp_path, lines)

        assert vp.get_duplicate_pattern_of_phrase(path) == ["阿谀"]

    def test_identical_duplicates_count_as_containing_each_other(self, vp, tmp_path):
        """同じ語句の重複も「含み合う」として、重複した回数だけ返る。

        （検証の順序では get_duplicate_phrase が先に止めるので実害は無い。）
        """
        lines = reading_lines(section(HEADING_DUPLICATE))
        path = write_phrase_file(tmp_path, lines)

        assert vp.get_duplicate_pattern_of_phrase(path) == ["奇数", "奇数"]

    def test_unrelated_phrases_return_empty(self, vp, tmp_path):
        """含み合わない語句（節「多音字が複数あるテスト」の 参差 と 勾当）は空。"""
        lines = [
            ln
            for ln in reading_lines(section(HEADING_DUOYINZI))
            if phrase_of(ln) in ("参差", "勾当")
        ]
        assert len(lines) == 2
        path = write_phrase_file(tmp_path, lines)

        assert vp.get_duplicate_pattern_of_phrase(path) == []

    def test_real_pattern_one_has_no_containing_phrase(self, vp):
        """本体の phrase_of_pattern_one.txt には含み合う語句がない。"""
        assert vp.get_duplicate_pattern_of_phrase(str(PATTERN_ONE_FILE)) == []

    def test_real_pattern_two_has_no_containing_phrase(self, vp):
        """本体の phrase_of_pattern_two.txt にも含み合う語句がない。"""
        assert vp.get_duplicate_pattern_of_phrase(str(PATTERN_TWO_FILE)) == []


# --------------------------------------------------------------------------
# count_variational_pinyin / get_multiple_replacement_by_duoyinzi
#   「単語中に複数の文字が存在するテスト」「多音字が複数あるテスト」
# --------------------------------------------------------------------------
# 節「単語中に複数の文字が存在するテスト」: 同じ字が語句に複数回出る場合も、
# 字の位置ごとに標準の読みと比べて数える。期待値は 位置ごとの数え方:
#   颤颤巍巍 chàn/chàn/wēi/wēi : 巍 の標準は wéi → 巍 2 つが置き換わる = 2
#   间作离间 jiàn/zuò/lí/jiàn  : 间 の標準は jiān → 间 2 つが置き換わる = 2
#   兴兴头头 xīng/xìng/tou/tóu : 兴 の 2 つ目と 头 の 1 つ目が置き換わる = 2
#   無色無臭・一唱一和・累累・血淋淋 : 置き換わる字は 1 つ
#   臭烘烘・臭乎乎・乐呵呵・载歌载舞 : 全部標準の読みなので 0
REPEATED_CHAR_EXPECTED_COUNT = {
    "颤颤巍巍": 2,
    "臭烘烘": 0,
    "臭乎乎": 0,
    "无色无臭": 1,
    "一唱一和": 1,
    "间作离间": 2,
    "乐呵呵": 0,
    "累累": 1,
    "血淋淋": 1,
    "载歌载舞": 0,
    "兴兴头头": 2,
}


# 節「多音字が複数あるテスト」「地 の構造助詞 de」の各語句の期待。注釈
# （`字: 前 -> 後`）のうち 前 != 後 の数が、置き換わる字の数（= 意図）。
# 注釈の「前」は今の既定の読みに合わせてあるので（TestAnnotationsMatchDefaults
# が確かめる）、数えた結果は注釈の数と一致する。
# 既定の読みが変わって置き換わる字が 2 つ未満になった語句（刨子 など）は、
# 「2 つ以上置き換わる語句」の例としては成り立たない。そのまま 2 つ未満として
# 返らないことを確かめる（差し替えはオーナーが後で行う）。
def _annotated_cases(heading):
    return [
        (phrase_of(line), line, intended_changes(notes))
        for line, notes in annotated_blocks(section(heading))
    ]


def _case_params(heading):
    """(読みの行, 注釈から数えた置き換わる字の数) のパラメータ。"""
    return [
        pytest.param(line, expected, id=phrase)
        for phrase, line, expected in _annotated_cases(heading)
    ]


class TestAnnotationsMatchDefaults:
    """注釈（`字: 前 -> 後`）の「前」は、今の既定の読みと一致していること。"""

    @staticmethod
    def mismatches(vp, lines):
        found = []
        for line, notes in annotated_blocks(lines):
            for hanzi, before, _after in notes:
                default = vp.PINYIN_MAPPING_TABLE[hanzi][0]
                if before != default:
                    found.append(
                        f"{phrase_of(line)} の注釈 `{hanzi}: {before} -> ...` の"
                        f" 「{before}」を、今の既定の読み「{default}」に直す"
                    )
        return found

    def test_all_annotation_before_readings_are_current_defaults(self, vp):
        """全注釈の「前」が merged-mapping-table.txt の既定の読みと同じ。"""
        lines = section(HEADING_DUOYINZI) + section(HEADING_DE)
        assert len(list(annotated_blocks(lines))) >= 30  # 入力の確認

        found = self.mismatches(vp, lines)

        assert (
            found == []
        ), (
            "既定の読みが変わったので phrase_testcase.txt の注釈を直してください:\n"
            + "\n".join(found)
        )

    def test_mismatch_message_names_the_fix(self, vp):
        """食い違いがあれば、直す字と値を表示する（古い注釈を 1 つ渡して確認）。"""
        found = self.mismatches(vp, ["刨子: bào/zǐ", " 子: zi -> zǐ"])

        assert found == [
            "刨子 の注釈 `子: zi -> ...` の 「zi」を、今の既定の読み「zǐ」に直す"
        ]


class TestCountVariationalPinyin:
    """count_variational_pinyin: 標準の読みと違う字の数を数える。"""

    @pytest.mark.parametrize(
        "phrase,expected", list(REPEATED_CHAR_EXPECTED_COUNT.items())
    )
    def test_repeated_char_section_counts_each_position(self, vp, phrase, expected):
        """節「単語中に複数の文字が存在するテスト」: 字の位置ごとに数える。"""
        lines = reading_lines(section(HEADING_REPEATED_CHAR))
        reading = dict(ln.split(": ") for ln in lines)[phrase]

        assert vp.count_variational_pinyin(phrase, reading) == expected

    def test_repeated_char_section_covers_all_lines(self):
        """上の期待値の表が、節のすべての語句を覆っている。"""
        lines = reading_lines(section(HEADING_REPEATED_CHAR))
        assert [phrase_of(ln) for ln in lines] == list(REPEATED_CHAR_EXPECTED_COUNT)

    @pytest.mark.parametrize("line,expected", _case_params(HEADING_DUOYINZI))
    def test_duoyinzi_section_matches_annotation(self, vp, line, expected):
        """節「多音字が複数あるテスト」: 置き換わる字の数が注釈の数と一致する。"""
        phrase, reading = line.split(": ")

        assert vp.count_variational_pinyin(phrase, reading) == expected

    @pytest.mark.parametrize("line,expected", _case_params(HEADING_DE))
    def test_de_section_matches_annotation(self, vp, line, expected):
        """節「地 の構造助詞 de」: 置き換わる字の数が注釈の数と一致する。"""
        phrase, reading = line.split(": ")

        assert vp.count_variational_pinyin(phrase, reading) == expected

    def test_reading_with_wrong_syllable_count_raises_index_error(self, vp):
        """音節の数が字数と合わない読みは IndexError（節「以下、データ」の
        `累累` の読みにはスラッシュが無く、実際にこの形）。"""
        data = dict(ln.split(": ") for ln in reading_lines(section(HEADING_DATA)))
        assert "/" not in data["累累"]  # 入力の確認

        with pytest.raises(IndexError):
            vp.count_variational_pinyin("累累", data["累累"])

    def test_char_missing_from_mapping_table_raises_key_error(self, vp):
        """標準の読みの表に無い字は KeyError。"""
        with pytest.raises(KeyError):
            vp.count_variational_pinyin("a", "a")


class TestGetMultipleReplacementByDuoyinzi:
    """置き換わる字が 2 つ以上ある語句だけを返す（それ以外は pattern_one）。"""

    def test_repeated_char_section_returns_only_two_or_more(self, vp, tmp_path):
        """節「単語中に複数の文字が存在するテスト」: 位置ごとに数えて 2 つ以上の
        3 語句だけが、ファイルの順に返る。"""
        path = write_phrase_file(
            tmp_path, reading_lines(section(HEADING_REPEATED_CHAR))
        )

        assert vp.get_multiple_replacement_by_duoyinzi(path) == [
            "颤颤巍巍",
            "间作离间",
            "兴兴头头",
        ]

    @pytest.mark.parametrize("line,expected", _case_params(HEADING_DUOYINZI))
    def test_duoyinzi_section_phrase_is_returned_iff_two_or_more(
        self, vp, tmp_path, line, expected
    ):
        """節「多音字が複数あるテスト」: 注釈で 2 つ以上置き換わる語句は返り、
        1 つ以下の語句（地壳・种地 など）は返らない。"""
        path = write_phrase_file(tmp_path, [line])

        returned = vp.get_multiple_replacement_by_duoyinzi(path)

        assert returned == ([phrase_of(line)] if expected >= 2 else [])

    @pytest.mark.parametrize("line,expected", _case_params(HEADING_DE))
    def test_de_section_phrase_is_returned_iff_two_or_more(
        self, vp, tmp_path, line, expected
    ):
        """節「地 の構造助詞 de」: 地 だけを置き換える語句は返らず、服 も
        置き換える 舒服地 だけが返る。"""
        path = write_phrase_file(tmp_path, [line])

        returned = vp.get_multiple_replacement_by_duoyinzi(path)

        assert returned == ([phrase_of(line)] if expected >= 2 else [])

    def test_real_pattern_one_has_none(self, vp):
        """本体の phrase_of_pattern_one.txt には 2 つ以上置き換わる語句はない。"""
        assert vp.get_multiple_replacement_by_duoyinzi(str(PATTERN_ONE_FILE)) == []

    def test_real_pattern_two_has_every_phrase(self, vp):
        """本体の phrase_of_pattern_two.txt の全語句が 2 つ以上置き換わる。"""
        returned = vp.get_multiple_replacement_by_duoyinzi(str(PATTERN_TWO_FILE))

        assert returned == list(vp.get_phrase_dict(str(PATTERN_TWO_FILE)))


# --------------------------------------------------------------------------
# get_phrase_dict
# --------------------------------------------------------------------------
class TestGetPhraseDict:
    """語句 → 読み の辞書を返す。同じ語句は後の行が前の行を上書きする。"""

    def test_simple_lines(self, vp, tmp_path):
        """節「単純な重複」: 同じ 2 行は 1 つの項目になる。"""
        path = write_phrase_file(tmp_path, reading_lines(section(HEADING_DUPLICATE)))

        assert vp.get_phrase_dict(path) == {"奇数": "jī/shù"}

    def test_later_line_overwrites_earlier(self, vp, tmp_path):
        """読みが食い違う重複（背弃: bēi/qì と bèi/qì）は後の行が残る。
        食い違いは黙って消えるので、get_duplicate_phrase が先に止める必要がある。"""
        lines = [
            ln for ln in reading_lines(section(HEADING_DATA)) if phrase_of(ln) == "背弃"
        ]
        assert [ln.split(": ")[1] for ln in lines] == ["bēi/qì", "bèi/qì"]
        path = write_phrase_file(tmp_path, lines)

        assert vp.get_phrase_dict(path) == {"背弃": "bèi/qì"}

    @pytest.mark.parametrize("table_file", [PATTERN_ONE_FILE, PATTERN_TWO_FILE])
    def test_real_phrase_tables_keep_every_line(self, vp, table_file):
        """重複のない本体の語句表では、行の数と辞書の項目の数が同じ。"""
        n_lines = len(
            [ln for ln in table_file.read_text(encoding="utf-8").split("\n") if ln]
        )

        assert len(vp.get_phrase_dict(str(table_file))) == n_lines


# --------------------------------------------------------------------------
# pattern_one / pattern_two: 検査をまとめて実行し、問題があれば exit() する
# --------------------------------------------------------------------------
class TestPatternOne:
    """pattern_one: 重複 → 含み合う → 2 つ以上置き換わる、の順に検査する。"""

    def test_real_pattern_one_passes(self, vp, capsys):
        """本体の phrase_of_pattern_one.txt は止まらず 3 つの検査を通る。"""
        vp.pattern_one(str(PATTERN_ONE_FILE))

        out = capsys.readouterr().out
        assert out.count("success!") == 3
        assert "Error" not in out

    def test_duplicate_section_exits_with_duplicate_message(self, vp, tmp_path, capsys):
        """節「単純な重複」: 重複で止まり、奇数 を表示する。"""
        path = write_phrase_file(tmp_path, reading_lines(section(HEADING_DUPLICATE)))

        with pytest.raises(SystemExit):
            vp.pattern_one(path)

        out = capsys.readouterr().out
        assert "Duplicate phrase" in out and "奇数" in out
        # 重複の段で止まり、次の段（含み合う語句）の検査へは進まない。
        assert "affect other phrases" not in out

    def test_containing_phrases_exit_with_pattern_message(self, vp, tmp_path, capsys):
        """節「他のパターンに影響するテスト」: 阿谀 を含む 3 語句で止まる。"""
        data = reading_lines(section(HEADING_DATA))
        path = write_phrase_file(
            tmp_path, [ln for ln in data if "阿谀" in phrase_of(ln)]
        )

        with pytest.raises(SystemExit):
            vp.pattern_one(path)

        out = capsys.readouterr().out
        assert "There are duplicates that affect other phrases" in out
        assert "阿谀" in out
        # 含み合う語句の段で止まり、次の段（2 つ以上置き換わる語句）へは進まない。
        assert "phrase_of_pattern_two.txt" not in out

    def test_multiple_replacement_exits_with_move_message(self, vp, tmp_path, capsys):
        """節「多音字が複数あるテスト」: 参差 は pattern_two へ移す、と表示して止まる。"""
        lines = [
            ln
            for ln in reading_lines(section(HEADING_DUOYINZI))
            if phrase_of(ln) == "参差"
        ]
        path = write_phrase_file(tmp_path, lines)

        with pytest.raises(SystemExit):
            vp.pattern_one(path)

        out = capsys.readouterr().out
        assert "phrase_of_pattern_two.txt" in out and "参差" in out


class TestPatternTwo:
    """pattern_two: 重複 → 全語句が 2 つ以上置き換わる、の順に検査する。"""

    def test_real_pattern_two_passes(self, vp, capsys):
        """本体の phrase_of_pattern_two.txt は止まらず 2 つの検査を通る。"""
        vp.pattern_two(str(PATTERN_TWO_FILE))

        out = capsys.readouterr().out
        assert out.count("success!") == 2
        assert "Error" not in out

    def test_duplicate_section_exits_with_duplicate_message(self, vp, tmp_path, capsys):
        """節「単純な重複」: 重複で止まる。"""
        path = write_phrase_file(tmp_path, reading_lines(section(HEADING_DUPLICATE)))

        with pytest.raises(SystemExit):
            vp.pattern_two(path)

        out = capsys.readouterr().out
        assert "Duplicate phrase" in out
        # 重複の段で止まり、次の段（置き換わる字の数）の検査へは進まない。
        assert "less than one different reading" not in out

    def test_phrases_with_fewer_than_two_replacements_are_reported(
        self, vp, tmp_path, capsys
    ):
        """節「地 の構造助詞 de」: 置き換わる字が 0 つの 土地 は delete、1 つの
        慢慢地 は move と表示して止まる。2 つの 舒服地 は何も言われない。"""
        wanted = ("土地", "慢慢地", "舒服地")
        lines = [
            ln for ln in reading_lines(section(HEADING_DE)) if phrase_of(ln) in wanted
        ]
        assert len(lines) == 3
        path = write_phrase_file(tmp_path, lines)

        with pytest.raises(SystemExit):
            vp.pattern_two(path)

        out = capsys.readouterr().out
        assert "土地 <- delete it." in out
        assert "慢慢地 <- move it." in out
        assert "舒服地 <-" not in out

    def test_phrases_with_two_replacements_pass(self, vp, tmp_path, capsys):
        """節「多音字が複数あるテスト」の、注釈どおりに 2 つ置き換わる語句は通る。"""
        lines = [
            line
            for line, notes in annotated_blocks(section(HEADING_DUOYINZI))
            if intended_changes(notes) >= 2
        ]
        assert len(lines) >= 10
        path = write_phrase_file(tmp_path, lines)

        vp.pattern_two(path)

        assert "Error" not in capsys.readouterr().out

# -*- coding: utf-8 -*-
"""語句表の検査（phrase_source.check / classify と validate_phrase.py）のテスト。

入力には res/phonics/duo_yin_zi/phrase_testcase.txt を使う。このファイルは
「検査が有効的に働くかどうかの確認に使ったテストケース」で、節ごとに
「何を確かめたいか」が見出しコメントに書かれている。テスト側で見出しの文字列から
節を探し、読みの付いた行だけを取り出して渡す。行番号は使わない。

依存するもの:
- outputs/merged-mapping-table.txt: 既定の読み（先頭の読み）。tests の外で生成済みの
  tracked ファイルを読むだけで、書き換えない。
- res/phonics/duo_yin_zi/phrases.txt: 「問題のない入力」。

このテストは今の既定の読みに追従する。既定の読みを変えたら、phrase_testcase.txt の
注釈（`字: 前 -> 後` の「前」）も合わせて直すこと。食い違うと
TestAnnotationsMatchDefaults が、どの字の注釈をどの値に直せばよいかを表示して落ちる。
"""

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
DUO_YIN_ZI_DIR = PROJECT_ROOT / "res" / "phonics" / "duo_yin_zi"
SCRIPTS_DIR = DUO_YIN_ZI_DIR / "scripts"
TESTCASE_FILE = DUO_YIN_ZI_DIR / "phrase_testcase.txt"
SOURCE_FILE = DUO_YIN_ZI_DIR / "phrases.txt"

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


def phrase_of(line):
    return line.rstrip("\n").split(": ")[0]


@pytest.fixture(scope="module")
def ps():
    sys.path.insert(0, str(SCRIPTS_DIR))
    try:
        import phrase_source

        yield phrase_source
    finally:
        sys.path.remove(str(SCRIPTS_DIR))


@pytest.fixture(scope="module")
def vp(ps):
    sys.path.insert(0, str(SCRIPTS_DIR))
    try:
        import validate_phrase

        yield validate_phrase
    finally:
        sys.path.remove(str(SCRIPTS_DIR))


@pytest.fixture(scope="module")
def table(ps):
    return ps.load_reading_table()


def parse(ps, lines):
    return ps.parse_phrases("\n".join(lines) + "\n")


def stale(reason):
    return pytest.mark.xfail(reason=reason, strict=True)


# --------------------------------------------------------------------------
# 書式
# --------------------------------------------------------------------------
class TestWholeTestcaseFileIsNotValidInput:
    """phrase_testcase.txt をそのまま渡すと、読みのない行で止まる。"""

    def test_whole_file_raises(self, ps):
        with pytest.raises(ps.PhraseSourceError):
            ps.load_phrases(TESTCASE_FILE)

    def test_reading_with_wrong_syllable_count_is_rejected(self, ps):
        """データ節の `累累` の読みにはスラッシュが無い。"""
        data = [ln for ln in reading_lines(section(HEADING_DATA)) if "累累: " in ln]
        assert "累累: léiléi" in data  # 入力の確認
        with pytest.raises(ps.PhraseSourceError, match="累累"):
            parse(ps, ["累累: léiléi"])


# --------------------------------------------------------------------------
# 重複
# --------------------------------------------------------------------------
class TestDuplicate:
    def test_simple_duplicate_section(self, ps, table):
        """節「単純な重複」: 奇数 が 2 行ある → 重複として止める。"""
        lines = reading_lines(section(HEADING_DUPLICATE))
        assert [phrase_of(ln) for ln in lines] == ["奇数", "奇数"]  # 入力の確認

        errors = ps.check(parse(ps, lines), table)

        assert len(errors) == 1 and "duplicate phrase 奇数" in errors[0]

    def test_same_phrase_with_different_readings_is_duplicate(self, ps, table):
        """読みが違っても語句が同じなら重複（データ節の 背弃）。"""
        lines = [
            ln for ln in reading_lines(section(HEADING_DATA)) if phrase_of(ln) == "背弃"
        ]
        assert len(lines) == 2 and lines[0] != lines[1]  # 入力の確認

        errors = ps.check(parse(ps, lines), table)

        assert any("duplicate phrase 背弃" in e for e in errors)


# --------------------------------------------------------------------------
# 含み合い: 「他のパターンに影響するテスト」
# --------------------------------------------------------------------------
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
        "データ節にも本体の語句表（phrases.txt）にも、高兴 を含む別の語句が無く"
        "（高兴 の 1 行だけ）、検出される材料が無い。含む語句を読み付きで足すまで xfail"
    ),
}
AFFECT_PARAMS = [
    pytest.param(p, marks=stale(STALE_AFFECT[p])) if p in STALE_AFFECT else p
    for p in AFFECTING_PHRASES
]


def _containing_lines(phrase):
    """データ節の、その語句を含む行（読みの形が壊れた行は除く）。

    データ節の 累累 は読みが壊れている（léiléi）ので、節「単語中に複数の文字が
    存在するテスト」の 累累: lěi/lèi も候補に入れる。
    """
    data = reading_lines(section(HEADING_REPEATED_CHAR)) + reading_lines(
        section(HEADING_DATA)
    )
    return [
        ln
        for ln in data
        if phrase in phrase_of(ln)
        and len(ln.split(": ")[1].split("/")) == len(phrase_of(ln))
    ]


class TestContainment:
    def test_affect_section_lists_bare_phrases(self):
        """節の見出し直下の語句だけの行が、上のテスト対象と一致している。"""
        bare = [
            ln.split(" ")[0]
            for ln in section(HEADING_AFFECT)
            if ln and not ln.startswith("#")
        ]
        assert bare == AFFECTING_PHRASES

    @pytest.mark.parametrize("phrase", AFFECT_PARAMS)
    def test_phrase_contained_in_another_is_found(self, ps, phrase):
        """データ節の、その語句を含む行だけを渡すと、その語句が含まれる側になる。"""
        lines = _containing_lines(phrase)
        assert any(phrase_of(ln) == phrase for ln in lines)  # 自身の行がある

        consistent, conflicting = ps.containment_pairs(parse(ps, lines))

        assert phrase in {inner.text for inner, _ in consistent + conflicting}

    def test_consistent_containment_in_pattern_one_is_an_error(self, ps, table):
        """阿谀 を含む 3 語句（読みは一致）は 1 字置換の書きすぎとして止まる。"""
        lines = _containing_lines("阿谀")
        assert {phrase_of(ln) for ln in lines} == {"阿谀", "胶阿谀", "阿谀谄媚"}

        errors = ps.check(parse(ps, lines), table)

        assert errors and all("contains 阿谀" in e for e in errors)

    def test_conflicting_containment_becomes_exceptional(self, ps, table):
        """着手 と 背着手（着 の読みが違う）は止めず、重なり語句の族にする。"""
        lines = _containing_lines("着手")

        items = parse(ps, lines)
        assert ps.check(items, table) == []
        result = ps.classify(items, table)

        assert [[p.text for p in f] for f in result.exceptional] == [["背着手", "着手"]]

    def test_unrelated_phrases_have_no_pair(self, ps):
        """含み合わない語句（節「多音字が複数あるテスト」の 参差 と 勾当）。"""
        lines = [
            ln
            for ln in reading_lines(section(HEADING_DUOYINZI))
            if phrase_of(ln) in ("参差", "勾当")
        ]
        assert len(lines) == 2

        assert ps.containment_pairs(parse(ps, lines)) == ([], [])


# --------------------------------------------------------------------------
# 既定でない読みの字の数と振り分け
# --------------------------------------------------------------------------
# 同じ字が語句に複数回出る場合も、字の位置ごとに既定の読みと比べて数える。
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


def _case_params(heading):
    """(読みの行, 注釈から数えた置き換わる字の数) のパラメータ。"""
    return [
        pytest.param(line, intended_changes(notes), id=phrase_of(line))
        for line, notes in annotated_blocks(section(heading))
    ]


class TestAnnotationsMatchDefaults:
    """注釈（`字: 前 -> 後`）の「前」は、今の既定の読みと一致していること。"""

    @staticmethod
    def mismatches(table, lines):
        found = []
        for line, notes in annotated_blocks(lines):
            for hanzi, before, _after in notes:
                default = table[hanzi][0]
                if before != default:
                    found.append(
                        f"{phrase_of(line)} の注釈 `{hanzi}: {before} -> ...` の"
                        f" 「{before}」を、今の既定の読み「{default}」に直す"
                    )
        return found

    def test_all_annotation_before_readings_are_current_defaults(self, table):
        lines = section(HEADING_DUOYINZI) + section(HEADING_DE)
        assert len(list(annotated_blocks(lines))) >= 30  # 入力の確認

        found = self.mismatches(table, lines)

        assert (
            found == []
        ), (
            "既定の読みが変わったので phrase_testcase.txt の注釈を直してください:\n"
            + "\n".join(found)
        )

    def test_mismatch_message_names_the_fix(self, table):
        found = self.mismatches(table, ["刨子: bào/zǐ", " 子: zi -> zǐ"])

        assert found == [
            "刨子 の注釈 `子: zi -> ...` の 「zi」を、今の既定の読み「zǐ」に直す"
        ]


class TestCountAndClassify:
    @pytest.mark.parametrize(
        "phrase,expected", list(REPEATED_CHAR_EXPECTED_COUNT.items())
    )
    def test_repeated_char_section_counts_each_position(
        self, ps, table, phrase, expected
    ):
        lines = reading_lines(section(HEADING_REPEATED_CHAR))
        (item,) = [p for p in parse(ps, lines) if p.text == phrase]

        assert len(ps.non_default_positions(item, table)) == expected

    def test_repeated_char_section_covers_all_lines(self):
        lines = reading_lines(section(HEADING_REPEATED_CHAR))
        assert [phrase_of(ln) for ln in lines] == list(REPEATED_CHAR_EXPECTED_COUNT)

    @pytest.mark.parametrize(
        "line,expected", _case_params(HEADING_DUOYINZI) + _case_params(HEADING_DE)
    )
    def test_annotated_phrase_goes_to_pattern_two_iff_two_or_more(
        self, ps, table, line, expected
    ):
        """注釈で 2 つ以上置き換わる語句は複数字置換、それ以外は 1 字置換。"""
        items = parse(ps, [line])
        (item,) = items

        assert len(ps.non_default_positions(item, table)) == expected
        result = ps.classify(items, table)
        assert (result.pattern_two == [item]) == (expected >= 2)
        assert (result.pattern_one == [item]) == (expected < 2)


# --------------------------------------------------------------------------
# validate_phrase.py（コマンド）
# --------------------------------------------------------------------------
class TestCommand:
    def test_real_source_passes(self, vp, capsys):
        assert vp.main(["--source", str(SOURCE_FILE)]) == 0
        out = capsys.readouterr().out
        assert "success!" in out and "Error" not in out
        assert "single substitution: " in out
        assert "multi substitution: " in out
        assert "overlapping phrases: 背着手, 着手" in out

    def test_duplicate_fails_with_non_zero_status(self, vp, tmp_path, capsys):
        path = tmp_path / "phrases.txt"
        path.write_text(
            "\n".join(reading_lines(section(HEADING_DUPLICATE))) + "\n",
            encoding="utf-8",
        )

        assert vp.main(["--source", str(path)]) == 1
        out = capsys.readouterr().out
        assert "Error" in out and "奇数" in out

    def test_format_error_fails_with_non_zero_status(self, vp, tmp_path, capsys):
        path = tmp_path / "phrases.txt"
        path.write_text("累累: léiléi\n", encoding="utf-8")

        assert vp.main(["--source", str(path)]) == 1
        assert "累累" in capsys.readouterr().out

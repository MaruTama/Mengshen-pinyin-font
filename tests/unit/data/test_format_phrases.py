# -*- coding: utf-8 -*-
"""res/phonics/duo_yin_zi/scripts/format_phrases.py のテスト。

phrases.txt を「字ごと」に並べ直す整形ツール。語はどこに足してもよく、
足したら format_phrases.py を実行する。ここでは軸の字の決め方、節と小見出しの
並び、冪等性、語と読みが変わらないこと、実ファイルが整形済みであることを確かめる。
"""

import random
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SCRIPTS_DIR = PROJECT_ROOT / "res" / "phonics" / "duo_yin_zi" / "scripts"
SOURCE_FILE = PROJECT_ROOT / "res" / "phonics" / "duo_yin_zi" / "phrases.txt"
MAPPING_FILE = PROJECT_ROOT / "outputs" / "merged-mapping-table.txt"

TABLE = {
    "曲": ["qū", "qǔ"],
    "线": ["xiàn"],
    "作": ["zuò", "zuō", "zuo"],
    "着": ["zháo", "zhù", "zhāo", "zhuó", "zhe", "zhuo"],
    "手": ["shǒu"],
    "背": ["bèi", "bēi"],
    "大": ["dà", "dài", "tài"],
    "得": ["dé", "de", "děi"],
    "起": ["qǐ"],
    "禁": ["jìn", "jīn"],
    "阿": ["ā", "ē", "à", "á", "ǎ", "a"],
    "谀": ["yú"],
    "绿": ["lǜ", "lù"],
    "女": ["nǚ", "nǜ"],
    "我": ["wǒ"],
    "们": ["men"],
    "和": ["hé", "hè", "huó", "huò", "hú"],
    "了": ["le", "liǎo"],
}


@pytest.fixture(scope="module")
def ps():
    sys.path.insert(0, str(SCRIPTS_DIR))
    try:
        import phrase_source

        yield phrase_source
    finally:
        sys.path.remove(str(SCRIPTS_DIR))


@pytest.fixture(scope="module")
def fp(ps):
    sys.path.insert(0, str(SCRIPTS_DIR))
    try:
        import format_phrases

        yield format_phrases
    finally:
        sys.path.remove(str(SCRIPTS_DIR))


def parse(ps, *lines):
    return ps.parse_phrases("\n".join(lines) + "\n")


def body(text):
    """見出しと空行を除いた語の行。"""
    return [
        line for line in text.split("\n") if line.strip() and not line.startswith("#")
    ]


class TestPivotChar:
    """節の字（軸の字）の決め方。"""

    def pivot(self, ps, fp, line):
        (phrase,) = parse(ps, line)
        return fp.pivot_index(phrase, TABLE)

    def test_leftmost_non_default_reading(self, ps, fp):
        # 背 は既定 bèi、着 は既定でない zhe、得 も既定でない de。最も左は 着
        assert self.pivot(ps, fp, "背着得: bèi/zhe/de") == 1

    def test_non_default_char_is_preferred_over_an_earlier_polyphone(self, ps, fp):
        # 作 は多音字だが既定の読み。既定でない 曲 qǔ が軸
        assert self.pivot(ps, fp, "作曲: zuò/qǔ") == 1

    def test_all_default_uses_leftmost_polyphone(self, ps, fp):
        # 我 は 1 つしか読みが無い。最も左の多音字は 曲
        assert self.pivot(ps, fp, "我曲线: wǒ/qū/xiàn") == 1

    def test_all_default_and_first_char_is_polyphone(self, ps, fp):
        assert self.pivot(ps, fp, "背手: bèi/shǒu") == 0

    def test_no_polyphone_uses_the_first_char(self, ps, fp):
        assert self.pivot(ps, fp, "我手: wǒ/shǒu") == 0

    def test_repeated_char_counts_per_position(self, ps, fp):
        # 1 つ目の 着 は既定 zháo、2 つ目は既定でない zhe。軸は 2 つ目（位置 1）
        assert self.pivot(ps, fp, "着着: zháo/zhe") == 1


class TestPinyinKey:
    def test_spelling_then_tone_then_code_point(self, fp):
        key = fp.pinyin_key
        assert key("bā") < key("bá") < key("bǎ") < key("bà") < key("ba")
        assert key("ba") < key("bai")
        assert key("ā") < key("bā")

    def test_tone_marks_do_not_change_the_spelling_order(self, fp):
        # 声調なしの綴りが先: bà(4 声) は bái(2 声) より前（ba < bai）
        assert fp.pinyin_key("bà") < fp.pinyin_key("bái")

    def test_umlaut_and_circumflex_stay_part_of_the_spelling(self, fp):
        assert fp.pinyin_key("lǜ") != fp.pinyin_key("lù")
        assert fp.pinyin_key("lù") < fp.pinyin_key("lǜ")
        assert fp.pinyin_key("ê̄") < fp.pinyin_key("ế")


class TestFormat:
    LINES = (
        "作曲: zuò/qǔ",
        "曲线: qū/xiàn",
        "背着手: bèi/zhe/shǒu",
        "着手: zhuó/shǒu",
        "阿谀: ē/yú",
        "得起: de/qǐ",
        "禁得起: jīn/de/qǐ",
        "曲曲: qǔ/qū",
    )

    def render(self, ps, fp, lines=None):
        phrases = parse(ps, *(lines or self.LINES))
        return fp.format_phrases(phrases, TABLE)

    def test_section_heading_sub_headings_and_phrases(self, ps, fp):
        text = self.render(ps, fp, ["作曲: zuò/qǔ", "曲线: qū/xiàn", "曲曲: qǔ/qū"])
        assert text.endswith(
            "# ==== 曲（既定 qū）\n"
            "# 曲 qū\n"
            "曲线: qū/xiàn\n"
            "# 曲 qǔ\n"
            "作曲: zuò/qǔ\n"
            "曲曲: qǔ/qū\n"
        )

    def test_default_reading_comes_first_then_the_table_order(self, ps, fp):
        text = self.render(
            ps, fp, ["背着: bèi/zhe", "着手: zhuó/shǒu", "着着: zháo/zháo"]
        )
        heads = [ln for ln in text.split("\n") if ln.startswith("# 着 ")]
        assert heads == ["# 着 zháo", "# 着 zhuó", "# 着 zhe"]

    def test_phrases_in_a_sub_heading_are_short_first_then_code_point(self, ps, fp):
        text = self.render(
            ps, fp, ["背着手: bèi/zhe/shǒu", "大着手: dà/zhe/shǒu", "背着: bèi/zhe"]
        )
        assert text.endswith(
            "# ==== 着（既定 zháo）\n"
            "# 着 zhe\n"
            "背着: bèi/zhe\n"
            "大着手: dà/zhe/shǒu\n"
            "背着手: bèi/zhe/shǒu\n"
        )

    def test_sections_are_ordered_by_the_default_reading_of_the_pivot(self, ps, fp):
        text = self.render(ps, fp)
        heads = [ln for ln in text.split("\n") if ln.startswith("# ====")]
        keys = []
        for head in heads:
            char = head.split(" ")[2][0]
            keys.append(fp.pinyin_key(TABLE[char][0]) + (ord(char),))
        assert keys == sorted(keys)

    def test_every_phrase_appears_once_with_its_readings(self, ps, fp):
        text = self.render(ps, fp)
        assert sorted(body(text)) == sorted(self.LINES)

    def test_idempotent(self, ps, fp):
        once = self.render(ps, fp)
        again = fp.format_phrases(ps.parse_phrases(once), TABLE)
        assert once == again

    def test_does_not_depend_on_the_input_order(self, ps, fp):
        base = self.render(ps, fp)
        for seed in range(5):
            lines = list(self.LINES)
            random.Random(seed).shuffle(lines)
            assert self.render(ps, fp, lines) == base

    def test_header_comment_explains_how_to_add_phrases(self, ps, fp):
        text = self.render(ps, fp)
        assert text.startswith("#")
        assert "format_phrases.py" in text.split("# ====")[0]

    def test_ends_with_a_single_newline(self, ps, fp):
        text = self.render(ps, fp)
        assert text.endswith("\n") and not text.endswith("\n\n")

    def test_duplicate_char_headings_are_not_repeated(self, ps, fp):
        text = self.render(ps, fp)
        heads = [ln for ln in text.split("\n") if ln.startswith("# ====")]
        assert len(heads) == len(set(heads))


class TestCommand:
    def run(self, fp, *args):
        return fp.main(list(args))

    @pytest.fixture
    def files(self, tmp_path):
        mapping = tmp_path / "mapping.txt"
        mapping.write_text(
            "".join(f"U+{ord(c):04X}: {','.join(r)}  #{c}\n" for c, r in TABLE.items()),
            encoding="utf-8",
        )
        source = tmp_path / "phrases.txt"
        source.write_text("# memo\n曲线: qū/xiàn\n作曲: zuò/qǔ\n", encoding="utf-8")
        return source, mapping

    def test_check_fails_for_an_unformatted_file_without_writing(self, fp, files):
        source, mapping = files
        before = source.read_text(encoding="utf-8")
        code = self.run(
            fp, "--check", "--source", str(source), "--mapping", str(mapping)
        )
        assert code == 1
        assert source.read_text(encoding="utf-8") == before

    def test_write_then_check_passes(self, fp, files):
        source, mapping = files
        assert self.run(fp, "--source", str(source), "--mapping", str(mapping)) == 0
        formatted = source.read_text(encoding="utf-8")
        assert "# ==== 曲（既定 qū）" in formatted
        code = self.run(
            fp, "--check", "--source", str(source), "--mapping", str(mapping)
        )
        assert code == 0
        assert source.read_text(encoding="utf-8") == formatted

    def test_unknown_char_stops_without_writing(self, fp, files):
        source, mapping = files
        source.write_text("你好: nǐ/hǎo\n", encoding="utf-8")
        code = self.run(fp, "--source", str(source), "--mapping", str(mapping))
        assert code == 1
        assert source.read_text(encoding="utf-8") == "你好: nǐ/hǎo\n"


class TestRealSource:
    @pytest.fixture(scope="class")
    def real(self, ps):
        return ps.load_phrases(SOURCE_FILE), ps.load_reading_table(MAPPING_FILE)

    def test_committed_file_is_formatted(self, fp):
        assert (
            fp.main(
                [
                    "--check",
                    "--source",
                    str(SOURCE_FILE),
                    "--mapping",
                    str(MAPPING_FILE),
                ]
            )
            == 0
        )

    def test_formatting_keeps_every_phrase_and_reading(self, ps, fp, real):
        phrases, table = real
        text = fp.format_phrases(list(reversed(phrases)), table)
        after = ps.parse_phrases(text)
        assert len(after) == len(phrases)
        assert sorted((p.text, p.readings) for p in after) == sorted(
            (p.text, p.readings) for p in phrases
        )

    def test_formatting_is_idempotent_on_the_real_file(self, ps, fp, real):
        phrases, table = real
        once = fp.format_phrases(phrases, table)
        assert fp.format_phrases(ps.parse_phrases(once), table) == once

    def test_phrases_with_only_default_readings_are_kept(self, ps, fp, real):
        phrases, table = real
        all_default = [p for p in phrases if not ps.non_default_positions(p, table)]
        assert all_default
        text = fp.format_phrases(phrases, table)
        kept = {p.text for p in ps.parse_phrases(text)}
        assert {p.text for p in all_default} <= kept

    def test_every_phrase_is_under_its_pivot_char(self, ps, fp, real):
        phrases, table = real
        text = fp.format_phrases(phrases, table)
        section = None
        pivot_of = {p.text: p.text[fp.pivot_index(p, table)] for p in phrases}
        for line in text.split("\n"):
            if line.startswith("# ===="):
                section = line.split(" ")[2][0]
            elif line.strip() and not line.startswith("#"):
                assert pivot_of[line.split(": ")[0]] == section, line


def test_the_header_names_documents_that_exist(fp):
    """ヘッダーが案内する文書は、phrases.txt と同じフォルダに実在する。"""
    import re

    names = set(re.findall(r"[A-Za-z_]+\.md", fp.HEADER))
    assert names, "ヘッダーは仕組みを説明する文書を 1 つは案内する"
    missing = sorted(n for n in names if not (SOURCE_FILE.parent / n).is_file())
    assert not missing, f"ヘッダーが案内する文書が無い: {missing}"

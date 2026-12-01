# -*- coding: utf-8 -*-
"""res/phonics/duo_yin_zi/scripts/phrase_source.py のテスト。

phrases.txt（手で書く唯一の語句表）を読み、語句をパターン 1・パターン 2・
例外パターンへ振り分け、例外パターンの規則（lookup の名前と .ssNN）を
merged-mapping-table.txt の読みの並びから作る。
"""

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SCRIPTS_DIR = PROJECT_ROOT / "res" / "phonics" / "duo_yin_zi" / "scripts"
SOURCE_FILE = PROJECT_ROOT / "res" / "phonics" / "duo_yin_zi" / "phrases.txt"
MAPPING_FILE = PROJECT_ROOT / "outputs" / "merged-mapping-table.txt"

# 実際の merged-mapping-table.txt と同じ並び（既定の読みが先頭）
TABLE = {
    "着": ["zháo", "zhù", "zhāo", "zhuó", "zhe", "zhuo"],
    "手": ["shǒu"],
    "背": ["bèi", "bēi"],
    "轴": ["zhóu", "zhòu", "zhú"],
    "子": ["zǐ", "zi"],
    "大": ["dà", "dài", "tài"],
    "压": ["yā", "yà"],
    "阿": ["ā", "ē", "à", "á", "ǎ", "a"],
    "谀": ["yú"],
    "胶": ["jiāo"],
    "参": ["cān", "shēn", "cēn", "sān"],
    "差": ["chà", "chā", "chāi", "cī", "cuō"],
    "我": ["wǒ"],
}


@pytest.fixture(scope="module")
def ps():
    sys.path.insert(0, str(SCRIPTS_DIR))
    try:
        import phrase_source

        yield phrase_source
    finally:
        sys.path.remove(str(SCRIPTS_DIR))


def phrases(ps, *lines):
    return ps.parse_phrases("\n".join(lines) + "\n")


def texts(items):
    return [p.text for p in items]


class TestParse:
    def test_one_phrase_per_line(self, ps):
        (p,) = phrases(ps, "着手: zhuó/shǒu")
        assert p.text == "着手"
        assert p.readings == ("zhuó", "shǒu")
        assert p.line == 1

    def test_blank_and_comment_lines_are_skipped(self, ps):
        result = phrases(ps, "# 見出し", "", "着手: zhuó/shǒu", "  # 字下げした注釈")
        assert texts(result) == ["着手"]
        assert result[0].line == 3

    def test_line_without_separator_is_an_error(self, ps):
        with pytest.raises(ps.PhraseSourceError, match="line 2"):
            phrases(ps, "着手: zhuó/shǒu", "着手 zhuó/shǒu")

    def test_syllable_count_must_match(self, ps):
        with pytest.raises(ps.PhraseSourceError, match="累累"):
            phrases(ps, "累累: lěilèi")

    def test_load_phrases_reads_a_file(self, ps, tmp_path):
        path = tmp_path / "p.txt"
        path.write_text("# x\n背着手: bèi/zhe/shǒu\n", encoding="utf-8")
        assert texts(ps.load_phrases(path)) == ["背着手"]

    def test_load_reading_table(self, ps, tmp_path):
        path = tmp_path / "m.txt"
        path.write_text("U+7740: zháo,zhe  #着\nU+624B: shǒu  #手\n", encoding="utf-8")
        assert ps.load_reading_table(path) == {"着": ["zháo", "zhe"], "手": ["shǒu"]}


class TestCheck:
    """生成の前に止める誤り（空のリストなら問題なし）。"""

    def test_valid_input_has_no_error(self, ps):
        assert ps.check(phrases(ps, "着手: zhuó/shǒu", "参差: cēn/cī"), TABLE) == []

    def test_duplicate_phrase(self, ps):
        errors = ps.check(phrases(ps, "着手: zhuó/shǒu", "着手: zháo/shǒu"), TABLE)
        assert any("着手" in e and "duplicate" in e for e in errors)

    def test_char_missing_from_table(self, ps):
        errors = ps.check(phrases(ps, "你我: nǐ/wǒ"), TABLE)
        assert any("你" in e for e in errors)

    def test_reading_missing_from_table(self, ps):
        errors = ps.check(phrases(ps, "阿谀: e/yú"), TABLE)
        assert any("阿" in e and "e" in e for e in errors)

    def test_consistent_containment_in_pattern_one_is_an_error(self, ps):
        """パターン 1 の語句どうしが同じ読みで含み合うのは書きすぎ（今までと同じ）。"""
        errors = ps.check(phrases(ps, "阿谀: ē/yú", "胶阿谀: jiāo/ē/yú"), TABLE)
        assert any("阿谀" in e and "胶阿谀" in e for e in errors)

    def test_conflicting_containment_is_not_an_error(self, ps):
        lines = ("着手: zhuó/shǒu", "背着手: bèi/zhe/shǒu")
        assert ps.check(phrases(ps, *lines), TABLE) == []


class TestContainment:
    def test_pairs_split_into_consistent_and_conflicting(self, ps):
        items = phrases(
            ps,
            "阿谀: ē/yú",
            "胶阿谀: jiāo/ē/yú",
            "着手: zhuó/shǒu",
            "背着手: bèi/zhe/shǒu",
        )
        consistent, conflicting = ps.containment_pairs(items)
        assert [(a.text, b.text) for a, b in consistent] == [("阿谀", "胶阿谀")]
        assert [(a.text, b.text) for a, b in conflicting] == [("着手", "背着手")]

    def test_every_occurrence_is_compared(self, ps):
        items = phrases(ps, "阿谀: ē/yú", "阿谀阿谀: ē/yú/ā/yú")
        _, conflicting = ps.containment_pairs(items)
        assert len(conflicting) == 1


class TestClassify:
    def test_by_number_of_non_default_readings(self, ps):
        items = phrases(
            ps,
            "背手: bèi/shǒu",  # 0
            "背着: bēi/zhe",  # 2
            "阿谀: ē/yú",  # 1
        )
        result = ps.classify(items, TABLE)
        assert texts(result.pattern_one) == ["背手", "阿谀"]
        assert texts(result.pattern_two) == ["背着"]
        assert result.exceptional == []

    def test_conflicting_phrases_form_families(self, ps):
        items = phrases(
            ps,
            "阿谀: ē/yú",
            "着手: zhuó/shǒu",
            "背着手: bèi/zhe/shǒu",
            "轴子: zhóu/zǐ",
            "大轴子: dà/zhòu/zi",
            "压轴子: yā/zhòu/zi",
        )
        result = ps.classify(items, TABLE)
        assert texts(result.pattern_one) == ["阿谀"]
        assert result.pattern_two == []
        # 族は最初の語句の順。族の中は長い語句が先（同じ長さは表の順）
        assert [texts(f) for f in result.exceptional] == [
            ["背着手", "着手"],
            ["大轴子", "压轴子", "轴子"],
        ]

    def test_non_default_positions(self, ps):
        (p,) = phrases(ps, "大轴子: dà/zhòu/zi")
        assert ps.non_default_positions(p, TABLE) == [1, 2]


MASTER_EXCEPTIONAL = {
    "lookup_table": {
        "lookup_pattern_20": {"着": "着.ss04", "轴": "轴.ss02", "子": "子.ss02"},
        "lookup_pattern_21": {"着": "着.ss05"},
    },
    "patterns": {
        "背着手": {
            "ignore": None,
            "pattern": [{"背": None}, {"着": "lookup_pattern_21"}, {"手": None}],
        },
        "着手": {
            "ignore": None,
            "pattern": [{"着": "lookup_pattern_20"}, {"手": None}],
        },
        "大轴子": {
            "ignore": None,
            "pattern": [
                {"大": None},
                {"轴": "lookup_pattern_20"},
                {"子": "lookup_pattern_20"},
            ],
        },
        "压轴子": {
            "ignore": None,
            "pattern": [
                {"压": None},
                {"轴": "lookup_pattern_20"},
                {"子": "lookup_pattern_20"},
            ],
        },
    },
}

FAMILY_LINES = (
    "着手: zhuó/shǒu",
    "背着手: bèi/zhe/shǒu",
    "轴子: zhóu/zǐ",
    "大轴子: dà/zhòu/zi",
    "压轴子: yā/zhòu/zi",
)


class TestDeriveExceptional:
    def test_reproduces_the_former_hand_written_dictionary(self, ps):
        families = ps.classify(phrases(ps, *FAMILY_LINES), TABLE).exceptional
        data = ps.derive_exceptional(families, TABLE)
        assert data == MASTER_EXCEPTIONAL
        # 規則の順（最初に一致した規則だけが働く）と lookup の順も同じ
        assert list(data["patterns"]) == list(MASTER_EXCEPTIONAL["patterns"])
        assert list(data["lookup_table"]["lookup_pattern_20"]) == ["着", "轴", "子"]

    def test_ss_numbers_follow_the_reading_order(self, ps):
        table = dict(TABLE, 着=["zhuó", "zháo", "zhe"])
        families = ps.classify(phrases(ps, *FAMILY_LINES[:2]), table).exceptional
        data = ps.derive_exceptional(families, table)
        # 着手 の 着 は既定（zhuó）なので規則は 背着手 だけ
        assert data["lookup_table"] == {"lookup_pattern_20": {"着": "着.ss03"}}
        assert list(data["patterns"]) == ["背着手"]

    def test_container_without_substitution_gets_an_ignore_rule(self, ps):
        """含む語句が既定の読みだけなら、含まれる語句の規則を止める ignore を置く。"""
        items = phrases(ps, "着手: zhuó/shǒu", "背着手: bèi/zháo/shǒu")
        families = ps.classify(items, TABLE).exceptional
        data = ps.derive_exceptional(families, TABLE)
        assert list(data["patterns"]) == ["背着手", "着手"]
        assert data["patterns"]["背着手"]["ignore"] == "背 着' 手"
        assert data["patterns"]["背着手"]["pattern"] == [
            {"背": None},
            {"着": None},
            {"手": None},
        ]
        assert data["patterns"]["着手"]["ignore"] is None

    def test_rule_that_cannot_block_the_inner_rule_is_an_error(self, ps):
        """含む語句の規則が、含まれる語句の置き換えより後ろから始まると止められない。"""
        items = phrases(ps, "阿谀: ē/yú", "阿谀差: ā/yú/chā")
        families = ps.classify(items, TABLE).exceptional
        with pytest.raises(ps.PhraseSourceError, match="阿谀差"):
            ps.derive_exceptional(families, TABLE)


class TestRealData:
    """コミット済みの phrases.txt と merged-mapping-table.txt の特性化。"""

    @pytest.fixture(scope="class")
    def real(self, ps):
        items = ps.load_phrases(SOURCE_FILE)
        table = ps.load_reading_table(MAPPING_FILE)
        return items, table

    def test_no_error(self, ps, real):
        assert ps.check(*real) == []

    def test_classification_counts(self, ps, real):
        result = ps.classify(*real)
        assert (len(result.pattern_one), len(result.pattern_two)) == (1862, 39)
        assert [texts(f) for f in result.exceptional] == [
            ["背着手", "着手"],
            ["大轴子", "压轴子", "轴子"],
        ]

    def test_containment_pairs(self, ps, real):
        consistent, conflicting = ps.containment_pairs(real[0])
        assert consistent == []
        assert sorted((a.text, b.text) for a, b in conflicting) == [
            ("着手", "背着手"),
            ("轴子", "压轴子"),
            ("轴子", "大轴子"),
        ]

    def test_exceptional_rules(self, ps, real):
        items, table = real
        data = ps.derive_exceptional(ps.classify(items, table).exceptional, table)
        assert data == MASTER_EXCEPTIONAL

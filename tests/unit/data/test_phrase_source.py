"""res/phonics/duo_yin_zi/scripts/phrase_source.py のテスト。

phrases.txt（手で書く唯一の語句表）を読み、語句を 1 字置換・複数字置換・
重なり語句へ振り分け、重なり語句の規則（lookup の名前と .ssNN）を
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
    "得": ["dé", "de", "děi"],
    "起": ["qǐ"],
    "禁": ["jìn", "jīn"],
    "买": ["mǎi"],
    "来": ["lái"],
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

    def test_consistent_containment_in_single_is_an_error(self, ps):
        """1 字置換の語句どうしが同じ読みで含み合うのは書きすぎ（今までと同じ）。"""
        errors = ps.check(phrases(ps, "阿谀: ē/yú", "胶阿谀: jiāo/ē/yú"), TABLE)
        assert any("阿谀" in e and "胶阿谀" in e for e in errors)

    def test_conflicting_containment_is_not_an_error(self, ps):
        lines = ("着手: zhuó/shǒu", "背着手: bèi/zhe/shǒu")
        assert ps.check(phrases(ps, *lines), TABLE) == []

    def test_one_inner_in_two_outers_reports_each_outer(self, ps):
        """含まれる語句が複数の語句に含まれるとき、含む語句ごとに誤りを出す。"""
        items = phrases(ps, "阿谀: ē/yú", "胶阿谀: jiāo/ē/yú", "阿谀手: ē/yú/shǒu")
        errors = ps.check(items, TABLE)
        assert len(errors) == 2
        assert any("胶阿谀" in e for e in errors)
        assert any("阿谀手" in e for e in errors)


class TestConsistentContainment:
    """読みが一致する含み合い。含む語句に、含まれる語句の規則が置き換えない字の
    置き換えがあるときは、含む語句の規則を先に働かせるため同じ族にする。"""

    def test_single_in_multi_forms_a_family(self, ps):
        """得起 を足すと 禁得起 の 禁 が置き換わらなくなる、という形。"""
        items = phrases(ps, "得起: de/qǐ", "禁得起: jīn/de/qǐ")
        result = ps.classify(items, TABLE)
        assert result.single == []
        assert result.multi == []
        assert [texts(f) for f in result.overlap] == [["禁得起", "得起"]]
        assert ps.check(items, TABLE) == []

    def test_single_in_multi_rules_and_lookups(self, ps):
        items = phrases(ps, "得起: de/qǐ", "禁得起: jīn/de/qǐ")
        data = ps.derive_overlap(ps.classify(items, TABLE).overlap, TABLE)
        assert data == {
            "lookup_table": {"lookup_overlap_0": {"禁": "禁.ss02", "得": "得.ss02"}},
            "patterns": {
                "禁得起": {
                    "ignore": None,
                    "pattern": [
                        {"禁": "lookup_overlap_0"},
                        {"得": "lookup_overlap_0"},
                        {"起": None},
                    ],
                },
                "得起": {
                    "ignore": None,
                    "pattern": [{"得": "lookup_overlap_0"}, {"起": None}],
                },
            },
        }
        assert list(data["patterns"]) == ["禁得起", "得起"]

    def test_order_in_the_table_does_not_matter(self, ps):
        items = phrases(ps, "禁得起: jīn/de/qǐ", "得起: de/qǐ")
        result = ps.classify(items, TABLE)
        assert [texts(f) for f in result.overlap] == [["禁得起", "得起"]]

    def test_multi_in_multi_extra_before(self, ps):
        items = phrases(ps, "着得: zhe/de", "禁着得: jīn/zhe/de")
        result = ps.classify(items, TABLE)
        assert result.multi == []
        assert result.single == []
        assert [texts(f) for f in result.overlap] == [["禁着得", "着得"]]
        data = ps.derive_overlap(result.overlap, TABLE)
        assert list(data["patterns"]) == ["禁着得", "着得"]

    def test_multi_in_multi_extra_after(self, ps):
        items = phrases(ps, "着得: zhe/de", "着得参: zhe/de/shēn")
        result = ps.classify(items, TABLE)
        assert [texts(f) for f in result.overlap] == [["着得参", "着得"]]
        data = ps.derive_overlap(result.overlap, TABLE)
        assert list(data["patterns"]) == ["着得参", "着得"]
        assert data["patterns"]["着得参"]["pattern"][2] == {"参": "lookup_overlap_0"}

    def test_single_in_multi_extra_only_after(self, ps):
        items = phrases(ps, "得起: de/qǐ", "得起参: de/qǐ/shēn")
        result = ps.classify(items, TABLE)
        assert [texts(f) for f in result.overlap] == [["得起参", "得起"]]
        data = ps.derive_overlap(result.overlap, TABLE)
        assert list(data["patterns"]) == ["得起参", "得起"]
        assert data["lookup_table"] == {
            "lookup_overlap_0": {"得": "得.ss02", "参": "参.ss02"}
        }

    def test_inner_without_non_default_reading_is_not_linked(self, ps):
        items = phrases(ps, "买起: mǎi/qǐ", "禁买起得: jīn/mǎi/qǐ/de")
        result = ps.classify(items, TABLE)
        assert result.overlap == []
        assert texts(result.single) == ["买起"]
        assert texts(result.multi) == ["禁买起得"]
        assert ps.check(items, TABLE) == []

    def test_both_single_is_still_an_error(self, ps):
        items = phrases(ps, "买起: mǎi/qǐ", "禁买起: jīn/mǎi/qǐ")
        errors = ps.check(items, TABLE)
        assert any("买起" in e and "禁买起" in e for e in errors)

    def test_outer_adding_nothing_in_multi_is_an_error(self, ps):
        items = phrases(ps, "着得: zhe/de", "来着得: lái/zhe/de")
        result = ps.classify(items, TABLE)
        assert result.overlap == []
        errors = ps.check(items, TABLE)
        assert any(
            "来着得" in e and "着得" in e and "same readings" in e for e in errors
        )

    def test_inner_occurring_twice_is_linked(self, ps):
        items = phrases(ps, "得起: de/qǐ", "禁得起得起: jīn/de/qǐ/de/qǐ")
        result = ps.classify(items, TABLE)
        assert [texts(f) for f in result.overlap] == [["禁得起得起", "得起"]]
        data = ps.derive_overlap(result.overlap, TABLE)
        assert list(data["patterns"]) == ["禁得起得起", "得起"]
        assert ps.check(items, TABLE) == []

    def test_outer_covered_by_inner_occurring_twice_is_an_error(self, ps):
        items = phrases(ps, "得起: de/qǐ", "得起得起: de/qǐ/de/qǐ")
        errors = ps.check(items, TABLE)
        assert any("得起得起" in e and "same readings" in e for e in errors)

    def test_mixed_family_with_conflicting_and_consistent_links(self, ps):
        items = phrases(
            ps,
            "着手: zhuó/shǒu",
            "背着手: bèi/zhe/shǒu",
            "禁背着手: jīn/bèi/zhe/shǒu",
        )
        result = ps.classify(items, TABLE)
        assert [texts(f) for f in result.overlap] == [["禁背着手", "背着手", "着手"]]
        data = ps.derive_overlap(result.overlap, TABLE)
        assert list(data["patterns"]) == ["禁背着手", "背着手", "着手"]
        assert ps.check(items, TABLE) == []

    def test_linked_pairs_split(self, ps):
        items = phrases(
            ps,
            "得起: de/qǐ",
            "禁得起: jīn/de/qǐ",
            "买起: mǎi/qǐ",
            "禁买起得: jīn/mǎi/qǐ/de",
            "着得: zhe/de",
            "来着得: lái/zhe/de",
            "着手: zhuó/shǒu",
            "背着手: bèi/zhe/shǒu",
        )
        linked, redundant = ps.linked_pairs(items, TABLE)
        assert [(a.text, b.text) for a, b in linked] == [
            ("得起", "禁得起"),
            ("着手", "背着手"),
        ]
        assert [(a.text, b.text) for a, b in redundant] == [("着得", "来着得")]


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

    def test_inner_is_found_at_start_middle_and_end(self, ps):
        items = phrases(
            ps,
            "得起: de/qǐ",
            "得起参: de/qǐ/shēn",
            "禁得起: jīn/de/qǐ",
            "禁得起参: jīn/de/qǐ/shēn",
        )
        consistent, conflicting = ps.containment_pairs(items)
        assert sorted(
            b.text for a, b in consistent + conflicting if a.text == "得起"
        ) == [
            "得起参",
            "禁得起",
            "禁得起参",
        ]

    def test_unrelated_phrases_have_no_pair(self, ps):
        items = phrases(ps, "参差: cēn/cī", "着手: zhuó/shǒu")
        assert ps.containment_pairs(items) == ([], [])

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
        assert texts(result.single) == ["背手", "阿谀"]
        assert texts(result.multi) == ["背着"]
        assert result.overlap == []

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
        assert texts(result.single) == ["阿谀"]
        assert result.multi == []
        # 族どうしは族の最長の語句（長い順、同じ長さは文字コード順）。族の中は長い語句が先（同じ長さは文字コード順）
        assert [texts(f) for f in result.overlap] == [
            ["压轴子", "大轴子", "轴子"],
            ["背着手", "着手"],
        ]

    def test_repeated_char_is_counted_per_position(self, ps):
        """同じ字が語句に複数回出ても、字の位置ごとに既定の読みと比べて数える。"""
        items = phrases(
            ps,
            "来来: lái/lái",  # 0
            "禁禁: jìn/jīn",  # 1
            "着着: zhe/zhuó",  # 2（どちらも既定 zháo ではない）
        )
        assert [len(ps.non_default_positions(p, TABLE)) for p in items] == [0, 1, 2]
        result = ps.classify(items, TABLE)
        assert texts(result.single) == ["来来", "禁禁"]
        assert texts(result.multi) == ["着着"]

    def test_non_default_positions(self, ps):
        (p,) = phrases(ps, "大轴子: dà/zhòu/zi")
        assert ps.non_default_positions(p, TABLE) == [1, 2]


MASTER_OVERLAP = {
    "lookup_table": {
        "lookup_overlap_0": {"着": "着.ss04", "轴": "轴.ss02", "子": "子.ss02"},
        "lookup_overlap_1": {"着": "着.ss05"},
    },
    "patterns": {
        "背着手": {
            "ignore": None,
            "pattern": [{"背": None}, {"着": "lookup_overlap_1"}, {"手": None}],
        },
        "着手": {
            "ignore": None,
            "pattern": [{"着": "lookup_overlap_0"}, {"手": None}],
        },
        "大轴子": {
            "ignore": None,
            "pattern": [
                {"大": None},
                {"轴": "lookup_overlap_0"},
                {"子": "lookup_overlap_0"},
            ],
        },
        "压轴子": {
            "ignore": None,
            "pattern": [
                {"压": None},
                {"轴": "lookup_overlap_0"},
                {"子": "lookup_overlap_0"},
            ],
        },
    },
}

# 一级 119 字の既定の読みを pinyin.txt に合わせた後の実データ。着 の既定の読みが
# zhe になったので 背着手 は何も替えず（ignore で 着手 を止める）、着手 は ss05。
# 旧い既定の読みの語を足した後は、强嘴拗舌・薄寒中人 が 强嘴・中人 と族になる
# （强嘴 の 强 は jiàng、中人 は 薄寒中人 の 薄 と 中 に別の規則が要る）。
# 闹哄哄 も 闹哄 と族になる（哄 を 2 か所とも hōng にする規則が要る）。
# 二级字の既定を揃えた後は、踉踉跄跄 も 踉跄 と族になる（踉 の 1 つ目にも規則が要る）。
CURRENT_OVERLAP = {
    "lookup_table": {
        "lookup_overlap_0": {
            "中": "中.ss02",
            "子": "子.ss02",
            "强": "强.ss03",
            "拗": "拗.ss02",
            "着": "着.ss05",
            "薄": "薄.ss02",
            "轴": "轴.ss02",
            "哄": "哄.ss02",
            "踉": "踉.ss02",
            "跄": "跄.ss02",
        },
    },
    "patterns": {
        "强嘴拗舌": {
            "ignore": None,
            "pattern": [
                {"强": "lookup_overlap_0"},
                {"嘴": None},
                {"拗": "lookup_overlap_0"},
                {"舌": None},
            ],
        },
        "强嘴": {
            "ignore": None,
            "pattern": [{"强": "lookup_overlap_0"}, {"嘴": None}],
        },
        "薄寒中人": {
            "ignore": None,
            "pattern": [
                {"薄": "lookup_overlap_0"},
                {"寒": None},
                {"中": "lookup_overlap_0"},
                {"人": None},
            ],
        },
        "背着手": {
            "ignore": "背 着' 手",
            "pattern": [{"背": None}, {"着": None}, {"手": None}],
        },
        "着手": {
            "ignore": None,
            "pattern": [{"着": "lookup_overlap_0"}, {"手": None}],
        },
        "大轴子": {
            "ignore": None,
            "pattern": [
                {"大": None},
                {"轴": "lookup_overlap_0"},
                {"子": "lookup_overlap_0"},
            ],
        },
        "压轴子": {
            "ignore": None,
            "pattern": [
                {"压": None},
                {"轴": "lookup_overlap_0"},
                {"子": "lookup_overlap_0"},
            ],
        },
        "闹哄哄": {
            "ignore": None,
            "pattern": [
                {"闹": None},
                {"哄": "lookup_overlap_0"},
                {"哄": "lookup_overlap_0"},
            ],
        },
        "闹哄": {
            "ignore": None,
            "pattern": [{"闹": None}, {"哄": "lookup_overlap_0"}],
        },
        "踉踉跄跄": {
            "ignore": None,
            "pattern": [
                {"踉": "lookup_overlap_0"},
                {"踉": "lookup_overlap_0"},
                {"跄": "lookup_overlap_0"},
                {"跄": "lookup_overlap_0"},
            ],
        },
        "踉跄": {
            "ignore": None,
            "pattern": [{"踉": "lookup_overlap_0"}, {"跄": "lookup_overlap_0"}],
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


class TestDeriveOverlap:
    def test_reproduces_the_former_hand_written_dictionary(self, ps):
        families = ps.classify(phrases(ps, *FAMILY_LINES), TABLE).overlap
        data = ps.derive_overlap(families, TABLE)
        assert data == MASTER_OVERLAP
        # 規則の順（最初に一致した規則だけが働く）と lookup の順
        # 並びは族の順（族の最長の語句が長い順、同じ長さは文字コード順）
        assert list(data["patterns"]) == ["压轴子", "大轴子", "背着手", "着手"]
        assert list(data["lookup_table"]["lookup_overlap_0"]) == ["轴", "子", "着"]

    def test_ss_numbers_follow_the_reading_order(self, ps):
        table = dict(TABLE, 着=["zhuó", "zháo", "zhe"])
        families = ps.classify(phrases(ps, *FAMILY_LINES[:2]), table).overlap
        data = ps.derive_overlap(families, table)
        # 着手 の 着 は既定（zhuó）なので規則は 背着手 だけ
        assert data["lookup_table"] == {"lookup_overlap_0": {"着": "着.ss03"}}
        assert list(data["patterns"]) == ["背着手"]

    def test_container_without_substitution_gets_an_ignore_rule(self, ps):
        """含む語句が既定の読みだけなら、含まれる語句の規則を止める ignore を置く。"""
        items = phrases(ps, "着手: zhuó/shǒu", "背着手: bèi/zháo/shǒu")
        families = ps.classify(items, TABLE).overlap
        data = ps.derive_overlap(families, TABLE)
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
        families = ps.classify(items, TABLE).overlap
        with pytest.raises(ps.PhraseSourceError, match="阿谀差"):
            ps.derive_overlap(families, TABLE)

    def test_inner_change_where_the_outer_keeps_the_default_is_an_error(self, ps):
        """規則は置き換える 1 字だけを入力にするので、含む語句が既定の読みのまま
        残す位置で含まれる語句が置き換えると、その規則は止められない。"""
        items = phrases(ps, "着子: zhuó/zi", "背着子: bēi/zháo/zi")
        families = ps.classify(items, TABLE).overlap
        with pytest.raises(ps.PhraseSourceError, match="背着子"):
            ps.derive_overlap(families, TABLE)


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
        assert (len(result.single), len(result.multi)) == (2171, 65)
        assert [texts(f) for f in result.overlap] == [
            ["强嘴拗舌", "强嘴"],
            ["薄寒中人", "中人"],
            ["踉踉跄跄", "踉跄"],
            ["压轴子", "大轴子", "轴子"],
            ["背着手", "着手"],
            ["闹哄哄", "闹哄"],
        ]

    def test_containment_pairs(self, ps, real):
        consistent, conflicting = ps.containment_pairs(real[0])
        assert sorted((a.text, b.text) for a, b in consistent) == [
            ("强嘴", "强嘴拗舌"),
            ("空腹", "空腹便便"),
            ("踉跄", "踉踉跄跄"),
            ("闹哄", "闹哄哄"),
        ]
        assert sorted((a.text, b.text) for a, b in conflicting) == [
            ("中人", "薄寒中人"),
            ("着手", "背着手"),
            ("轴子", "压轴子"),
            ("轴子", "大轴子"),
        ]

    def test_no_consistent_containment_needs_a_decision(self, ps, real):
        """読みが一致する含み合い 强嘴 と 强嘴拗舌 は、含む語句にだけ置き換え（拗）があるので族になる。"""
        linked, redundant = ps.linked_pairs(*real)
        assert redundant == []
        assert sorted((a.text, b.text) for a, b in linked) == [
            ("中人", "薄寒中人"),
            ("强嘴", "强嘴拗舌"),
            ("着手", "背着手"),
            ("踉跄", "踉踉跄跄"),
            ("轴子", "压轴子"),
            ("轴子", "大轴子"),
            ("闹哄", "闹哄哄"),
        ]

    def test_overlap_rules(self, ps, real):
        items, table = real
        data = ps.derive_overlap(ps.classify(items, table).overlap, table)
        assert data == CURRENT_OVERLAP

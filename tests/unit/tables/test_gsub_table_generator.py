"""Tests for gsub_table: the aalt and rclt lookups of the font."""

import json

import pytest

from mengshen.data import (
    CharacterInfo,
    HanziGlyph,
    MappingDataManager,
    PhraseTables,
    hanzi_in_font,
)
from mengshen.font_types import GSUBTable, SingleData, SingleEntry
from mengshen.phonics.phrase_source import OverlapRules, PhraseRules
from mengshen.tables.gsub_table_generator import gsub_table

EMPTY_JSON = '{"lookup_table": {}, "patterns": {}}'
NO_PHRASES: PhraseRules = {"lookup_table": {}, "patterns": {}}
NO_OVERLAPS: OverlapRules = {"lookup_table": {}, "patterns": {}}
BASE_LOOKUPS = {
    "lookup_aalt_0",
    "lookup_aalt_1",
    "lookup_rclt_0",
    "lookup_rclt_1",
    "lookup_rclt_2",
}


def _write_tables(tmp_path, multi=EMPTY_JSON, overlap=EMPTY_JSON, single=""):
    """Write the three polyphone table files and return their paths."""
    paths = (
        tmp_path / "single.txt",
        tmp_path / "multi.json",
        tmp_path / "overlap.json",
    )
    for path, content in zip(paths, (single, multi, overlap)):
        path.write_text(content, encoding="utf-8")
    return paths


def _gsub(
    cmap: dict[str, str],
    hanzi: tuple[HanziGlyph, ...] = (),
    single: SingleData | None = None,
    multi: PhraseRules = NO_PHRASES,
    overlap: OverlapRules = NO_OVERLAPS,
) -> GSUBTable:
    """The GSUB table of a font with `cmap`, from tables given in memory."""
    tables = PhraseTables(single=single or [{}], multi=multi, overlap=overlap)
    return gsub_table(tables, hanzi, MappingDataManager(cmap))


class TestGSUBTableStructure:
    """The languages, features and lookups every table has."""

    @pytest.mark.unit
    def test_an_empty_font_gets_every_feature_and_empty_lookups(self):
        gsub = _gsub({"19968": "uni4E00", "20013": "uni4E2D"})

        assert gsub["languages"] == {
            "DFLT_DFLT": {"features": ["aalt_00000", "rclt_00000"]},
            "hani_DFLT": {"features": ["aalt_00001", "rclt_00001"]},
        }
        rclt = ["lookup_rclt_0", "lookup_rclt_1", "lookup_rclt_2"]
        assert gsub["features"] == {
            "aalt_00000": ["lookup_aalt_0", "lookup_aalt_1"],
            "aalt_00001": ["lookup_aalt_0", "lookup_aalt_1"],
            "rclt_00000": rclt,
            "rclt_00001": rclt,
        }
        lookups = gsub["lookups"]
        assert lookups["lookup_aalt_0"] == {
            "type": "gsub_single",
            "flags": {},
            "subtables": [{}],
        }
        assert lookups["lookup_aalt_1"] == {
            "type": "gsub_alternate",
            "flags": {},
            "subtables": [{}],
        }
        for name in rclt:
            assert lookups[name] == {
                "type": "gsub_chaining",
                "flags": {},
                "subtables": [],
            }
        assert set(lookups) == BASE_LOOKUPS | {"lookup_single_2"}


class TestAalt:
    """aalt offers every variant of a hanzi."""

    CMAP = {
        "19968": "uni4E00",  # 一 (single pronunciation)
        "20013": "uni4E2D",  # 中 (multiple pronunciations)
        "22283": "uni570B",  # 國 (multiple pronunciations)
    }

    def _lookups(self, cmap: dict[str, str] | None = None):
        cmap = self.CMAP if cmap is None else cmap
        mapping = MappingDataManager(cmap)
        hanzi = hanzi_in_font(
            [
                CharacterInfo("一", ["yī"]),
                CharacterInfo("中", ["zhōng", "zhòng"]),
                CharacterInfo("國", ["guó", "guǒ"]),
            ],
            mapping,
        )
        return _gsub(cmap, hanzi)["lookups"]

    @pytest.mark.unit
    def test_single_pronunciation(self):
        aalt_0_subtables = self._lookups()["lookup_aalt_0"]["subtables"][0]

        assert aalt_0_subtables == {"uni4E00": "uni4E00.ss00"}

    @pytest.mark.unit
    def test_multiple_pronunciation(self):
        """Multi-pronunciation characters populate lookup_aalt_1 (gsub_alternate).

        Each homograph maps to [cid.ss00, cid.ss01, ..., cid.ss{N}] where
        ss00 is the glyph without pinyin and ss01..ssN are its N readings.
        """
        aalt_1_subtables = self._lookups()["lookup_aalt_1"]["subtables"][0]

        assert aalt_1_subtables == {
            "uni4E2D": ["uni4E2D.ss00", "uni4E2D.ss01", "uni4E2D.ss02"],
            "uni570B": ["uni570B.ss00", "uni570B.ss01", "uni570B.ss02"],
        }

    @pytest.mark.unit
    def test_hanzi_missing_from_cmap_are_skipped(self):
        lookups = self._lookups(cmap={})

        assert lookups["lookup_aalt_0"]["subtables"] == [{}]
        assert lookups["lookup_aalt_1"]["subtables"] == [{}]


class TestRclt0:
    """lookup_rclt_0 and the lookup_single_N it calls (patterns of one hanzi)."""

    CMAP = {
        "20013": "uni4E2D",  # 中
        "34892": "uni884C",  # 行
        "30340": "uni7684",  # 的
        "20043": "uni4E4B",  # 之
        "24515": "uni5FC3",  # 心
        "22830": "uni592E",  # 央
        "38134": "uni9280",  # 银
    }
    SINGLE: SingleData = [
        {  # Index 0 (order 2)
            "中": {"variational_pronunciation": "zhòng", "patterns": "[~心|~央]"}
        },
        {  # Index 1 (order 3)
            "行": {"variational_pronunciation": "háng", "patterns": "[银~]"}
        },
    ]

    @pytest.mark.unit
    def test_creates_lookup_tables(self):
        lookups = _gsub(self.CMAP, single=self.SINGLE)["lookups"]

        # lookup_single_2 and lookup_single_3 (for indices 0 and 1)
        assert lookups["lookup_single_2"]["type"] == "gsub_single"
        assert lookups["lookup_single_3"]["type"] == "gsub_single"
        assert len(lookups["lookup_single_2"]["subtables"]) == 1

    @pytest.mark.unit
    def test_substitution_rules(self):
        lookups = _gsub(self.CMAP, single=self.SINGLE)["lookups"]

        # single[0] gives reading 1 (.ss02), single[1] reading 2 (.ss03)
        assert lookups["lookup_single_2"]["subtables"][0] == {"uni4E2D": "uni4E2D.ss02"}
        assert lookups["lookup_single_3"]["subtables"][0] == {"uni884C": "uni884C.ss03"}

    @pytest.mark.unit
    def test_context_patterns(self):
        rules = _gsub(self.CMAP, single=self.SINGLE)["lookups"]["lookup_rclt_0"][
            "subtables"
        ]

        assert rules == [
            {
                "match": [["uni4E2D"], ["uni5FC3"]],
                "apply": [{"at": 0, "lookup": "lookup_single_2"}],
                "inputBegins": 0,
                "inputEnds": 1,
            },
            {
                "match": [["uni4E2D"], ["uni592E"]],
                "apply": [{"at": 0, "lookup": "lookup_single_2"}],
                "inputBegins": 0,
                "inputEnds": 1,
            },
            {
                "match": [["uni9280"], ["uni884C"]],
                "apply": [{"at": 1, "lookup": "lookup_single_3"}],
                "inputBegins": 1,
                "inputEnds": 2,
            },
        ]

    @pytest.mark.unit
    def test_multi_char_right_context(self):
        """右文脈が2文字以上のパターン（例: 藏 の "~红花"）もルール化される。

        レガシー実装は sub uni85CF' lookup lookup_0 uni7D05 uni82B1 ;
        のように文字ごとの文脈グループを生成していた。
        """
        cmap = {
            "34255": "uni85CF",  # 藏
            "32418": "uni7EA2",  # 红
            "33457": "uni82B1",  # 花
        }
        single: SingleData = [
            {"藏": {"variational_pronunciation": "zàng", "patterns": "[~红花]"}}
        ]

        rules = _gsub(cmap, single=single)["lookups"]["lookup_rclt_0"]["subtables"]

        assert rules == [
            {
                "match": [["uni85CF"], ["uni7EA2"], ["uni82B1"]],
                "apply": [{"at": 0, "lookup": "lookup_single_2"}],
                "inputBegins": 0,
                "inputEnds": 1,
            }
        ]

    @pytest.mark.unit
    def test_multi_char_left_context(self):
        """左文脈が2文字以上のパターン（例: 和 の "一唱一~"）もルール化される。"""
        cmap = {
            "21644": "uni548C",  # 和
            "19968": "uni4E00",  # 一
            "21809": "uni5531",  # 唱
        }
        single: SingleData = [
            {"和": {"variational_pronunciation": "hè", "patterns": "[一唱一~]"}}
        ]

        rules = _gsub(cmap, single=single)["lookups"]["lookup_rclt_0"]["subtables"]

        assert rules == [
            {
                "match": [["uni4E00"], ["uni5531"], ["uni4E00"], ["uni548C"]],
                "apply": [{"at": 3, "lookup": "lookup_single_2"}],
                "inputBegins": 3,
                "inputEnds": 4,
            }
        ]

    @pytest.mark.unit
    def test_multi_char_context_missing_cid_drops_rule(self):
        """文脈の1文字でも cmap に無ければ、そのルールごと破棄される（部分的な match は作らない）。

        藏 の "~红花" で 花 が cmap に無いケース: 红 だけの不完全な match を
        生成せず、ルール自体を捨てる。
        """
        cmap = {
            "34255": "uni85CF",  # 藏
            "32418": "uni7EA2",  # 红
            # 花 (33457) is intentionally missing from cmap
        }
        single: SingleData = [
            {"藏": {"variational_pronunciation": "zàng", "patterns": "[~红花]"}}
        ]

        rules = _gsub(cmap, single=single)["lookups"]["lookup_rclt_0"]["subtables"]

        assert rules == []

    @pytest.mark.unit
    def test_max_patterns_limit(self):
        with pytest.raises(
            ValueError, match="Maximum 10 pronunciation patterns supported"
        ):
            _gsub({}, single=[{} for _ in range(11)])

    @pytest.mark.unit
    def test_no_glyph_available(self):
        """A hanzi the font lacks gets no substitution and no rule."""
        gsub = _gsub({}, single=self.SINGLE)
        lookups = gsub["lookups"]

        assert lookups["lookup_single_2"]["subtables"] == [{}]
        assert lookups["lookup_single_3"]["subtables"] == [{}]
        assert lookups["lookup_rclt_0"]["subtables"] == []


class TestRclt1:
    """lookup_rclt_1 and the lookups of the phrase table."""

    CMAP = {"20013": "uni4E2D", "22283": "uni570B"}  # 中  # 國
    MULTI: PhraseRules = {
        "lookup_table": {
            "lookup_pt2_0": {"中": "中.ss05"},
            "lookup_pt2_1": {"國": "國.ss06"},
        },
        "patterns": {"中國": [{"中": "lookup_pt2_0"}, {"國": "lookup_pt2_1"}]},
    }

    @pytest.mark.unit
    def test_creates_lookup_tables(self):
        lookups = _gsub(self.CMAP, multi=self.MULTI)["lookups"]

        assert lookups["lookup_pt2_0"]["type"] == "gsub_single"
        assert lookups["lookup_pt2_1"]["type"] == "gsub_single"

    @pytest.mark.unit
    def test_substitution_rules(self):
        """The hanzi of the target is replaced with its glyph."""
        lookups = _gsub(self.CMAP, multi=self.MULTI)["lookups"]

        assert lookups["lookup_pt2_0"]["subtables"] == [{"uni4E2D": "uni4E2D.ss05"}]
        assert lookups["lookup_pt2_1"]["subtables"] == [{"uni570B": "uni570B.ss06"}]

    @pytest.mark.unit
    def test_contextual_patterns(self):
        """One rule per changed character of 中國.

        The rule changes only the original glyph; the other character is
        context and may already show the reading 中國 gives it.
        """
        rules = _gsub(self.CMAP, multi=self.MULTI)["lookups"]["lookup_rclt_1"][
            "subtables"
        ]

        assert rules == [
            {
                "match": [["uni4E2D"], ["uni570B", "uni570B.ss06"]],
                "apply": [{"at": 0, "lookup": "lookup_pt2_0"}],
                "inputBegins": 0,
                "inputEnds": 1,
            },
            {
                "match": [["uni4E2D", "uni4E2D.ss05"], ["uni570B"]],
                "apply": [{"at": 1, "lookup": "lookup_pt2_1"}],
                "inputBegins": 1,
                "inputEnds": 2,
            },
        ]

    @pytest.mark.unit
    def test_empty_multi_adds_no_lookup(self):
        lookups = _gsub({})["lookups"]

        assert set(lookups) == BASE_LOOKUPS | {"lookup_single_2"}


class TestRclt2:
    """lookup_rclt_2 and the lookups of the overlapping phrases."""

    CMAP = {"29305": "uni7279", "21035": "uni522B"}  # 特  # 别
    OVERLAP: OverlapRules = {
        "lookup_table": {"lookup_exception_0": {"特": "特.ss10"}},
        "patterns": {
            "特别": {"ignore": "特' 别", "pattern": [{"特": "lookup_exception_0"}]}
        },
    }

    @pytest.mark.unit
    def test_substitution_rules(self):
        lookups = _gsub(self.CMAP, overlap=self.OVERLAP)["lookups"]

        assert lookups["lookup_exception_0"] == {
            "type": "gsub_single",
            "flags": {},
            "subtables": [{"uni7279": "uni7279.ss10"}],
        }

    @pytest.mark.unit
    def test_the_ignore_rule_comes_before_the_phrase_rule(self):
        rules = _gsub(self.CMAP, overlap=self.OVERLAP)["lookups"]["lookup_rclt_2"][
            "subtables"
        ]

        assert rules == [
            {
                "match": [["uni7279"], ["uni522B"]],
                "apply": [],
                "inputBegins": 0,
                "inputEnds": 1,
            },
            {
                "match": [["uni7279"]],
                "apply": [{"at": 0, "lookup": "lookup_exception_0"}],
                "inputBegins": 0,
                "inputEnds": 1,
            },
        ]

    @pytest.mark.unit
    def test_empty_overlap_adds_no_lookup(self):
        lookups = _gsub({}, overlap=NO_OVERLAPS)["lookups"]

        assert set(lookups) == BASE_LOOKUPS | {"lookup_single_2"}


class TestLookupOrder:
    """The order the lookups are written in."""

    @staticmethod
    def _lookup_order(tables: PhraseTables) -> list[str]:
        mapping = MappingDataManager({"20013": "uni4E2D"})
        return gsub_table(tables, (), mapping)["lookupOrder"]

    @pytest.mark.unit
    def test_aalt_then_single_then_rclt(self):
        entry: SingleEntry = {"variational_pronunciation": "zhòng", "patterns": "[~心]"}
        tables = PhraseTables(single=[{"中": entry}, {"中": entry}])

        assert self._lookup_order(tables) == [
            "lookup_aalt_0",
            "lookup_aalt_1",
            "lookup_single_2",
            "lookup_single_3",
            "lookup_rclt_0",
            "lookup_rclt_1",
            "lookup_rclt_2",
        ]

    @pytest.mark.unit
    def test_phrase_lookups_are_not_listed(self):
        """Only the rules of rclt call them, so their place does not matter."""
        tables = PhraseTables(
            multi={
                "lookup_table": {"lookup_11_0": {"中": "中.ss02"}},
                "patterns": {"中": [{"中": "lookup_11_0"}]},
            },
            overlap={
                "lookup_table": {"lookup_exc_0": {"中": "中.ss03"}},
                "patterns": {
                    "中": {"ignore": None, "pattern": [{"中": "lookup_exc_0"}]}
                },
            },
        )

        assert self._lookup_order(tables) == [
            "lookup_aalt_0",
            "lookup_aalt_1",
            "lookup_single_2",
            "lookup_rclt_0",
            "lookup_rclt_1",
            "lookup_rclt_2",
        ]

    @pytest.mark.unit
    def test_single_lookups_are_listed_in_name_order(self):
        """Ten readings: lookup_single_10 and _11 sort before lookup_single_2."""
        tables = PhraseTables(single=[{} for _ in range(10)])

        order = self._lookup_order(tables)

        assert order[2:5] == ["lookup_single_10", "lookup_single_11", "lookup_single_2"]
        assert order[-4] == "lookup_single_9"


class TestTablesFromFiles:
    """gsub_table on the tables as make_pattern_table writes them."""

    @pytest.mark.unit
    def test_with_all_patterns(self, tmp_path):
        cmap_table = {
            "20013": "uni4E2D",  # 中
            "22269": "uni570D",  # 國
            "24515": "uni5FC3",  # 心
        }
        hanzi = (HanziGlyph("uni4E2D", "中", ("zhōng", "zhòng")),)
        multi = {
            "lookup_table": {"lookup_pt2_0": {"中": "中.ss05"}},
            "patterns": {"中國": [{"中": "lookup_pt2_0"}]},
        }
        overlap = {
            "lookup_table": {"lookup_exc_0": {"中": "中.ss10"}},
            "patterns": {"中国": {"ignore": None, "pattern": [{"中": "lookup_exc_0"}]}},
        }
        single_path, multi_path, overlap_path = _write_tables(
            tmp_path,
            single="2, 中, zhòng, [~心]\n",
            multi=json.dumps(multi, ensure_ascii=False),
            overlap=json.dumps(overlap, ensure_ascii=False),
        )

        result = gsub_table(
            PhraseTables.load(single_path, multi_path, overlap_path),
            hanzi,
            MappingDataManager(cmap_table),
        )

        lookups = result["lookups"]
        assert lookups["lookup_aalt_1"]["subtables"] == [
            {"uni4E2D": ["uni4E2D.ss00", "uni4E2D.ss01", "uni4E2D.ss02"]}
        ]
        assert lookups["lookup_single_2"]["subtables"] == [{"uni4E2D": "uni4E2D.ss02"}]
        assert lookups["lookup_pt2_0"]["subtables"] == [{"uni4E2D": "uni4E2D.ss05"}]
        assert lookups["lookup_exc_0"]["subtables"] == [{"uni4E2D": "uni4E2D.ss10"}]
        assert len(lookups["lookup_rclt_0"]["subtables"]) == 1
        assert len(lookups["lookup_rclt_1"]["subtables"]) == 1
        assert len(lookups["lookup_rclt_2"]["subtables"]) == 1

    @pytest.mark.unit
    def test_the_same_inputs_give_the_same_table(self, tmp_path):
        """Building the table again from the same inputs adds no rule twice."""
        cmap_table = {"20013": "uni4E2D", "22269": "uni570D", "24515": "uni5FC3"}
        hanzi = (HanziGlyph("uni4E2D", "中", ("zhōng", "zhòng")),)
        multi = {
            "lookup_table": {"lookup_pt2_0": {"中": "中.ss05"}},
            "patterns": {"中國": [{"中": "lookup_pt2_0"}, {"國": None}]},
        }
        single, multi_path, overlap = _write_tables(
            tmp_path,
            single="2, 中, zhòng, [~心]\n",
            multi=json.dumps(multi, ensure_ascii=False),
        )
        tables = PhraseTables.load(single, multi_path, overlap)
        mapping = MappingDataManager(cmap_table)

        first = json.dumps(gsub_table(tables, hanzi, mapping))
        second = json.dumps(gsub_table(tables, hanzi, mapping))

        assert second == first


def _shape(gsub, glyphs: list[str]) -> list[str]:
    """Run the rclt lookups over a glyph run as an OpenType shaper does.

    Each chaining lookup walks the run left to right. At each position the
    first rule whose backtrack, input and lookahead all match applies its
    nested single substitutions, and the walk continues after the rule's
    input. A position no rule matches is passed by one glyph.
    """
    glyphs = list(glyphs)
    lookups = gsub["lookups"]
    for name in gsub["features"]["rclt_00001"]:
        pos = 0
        while pos < len(glyphs):
            step = 1
            for rule in lookups[name]["subtables"]:
                start = pos - rule["inputBegins"]
                end = start + len(rule["match"])
                if start < 0 or end > len(glyphs):
                    continue
                if all(g in cov for g, cov in zip(glyphs[start:end], rule["match"])):
                    for record in rule["apply"]:
                        at = start + record["at"]
                        table = lookups[record["lookup"]]["subtables"][0]
                        glyphs[at] = table.get(glyphs[at], glyphs[at])
                    step = rule["inputEnds"] - rule["inputBegins"]
                    break
            pos += step
    return glyphs


class TestRcltPhrasesInRunningText:
    """Readings that overlapping listed phrases agree on all show.

    The tables are the shape mengshen.phonics.make_pattern_table writes, for phrases of
    phrases.txt: 分外 fèn/wài (single), 处分 chǔ/fèn, 乐曲 yuè/qǔ and
    曲子 qǔ/zi (multi), 着手 zhuó/shǒu inside 背着手 bèi/zhe/shǒu (overlap).
    Each variant reading is the character's .ss02 glyph, 着 zhuó is .ss05.
    """

    CHARS = "处分外乐曲子背着手"

    @classmethod
    def _gid(cls, char: str) -> str:
        return f"uni{ord(char):04X}"

    @classmethod
    def _gsub(cls, tmp_path):
        multi = {
            "lookup_table": {
                "lookup_multi_0": {c: f"{c}.ss02" for c in "处分乐曲子"},
            },
            "patterns": {
                phrase: [{c: "lookup_multi_0"} for c in phrase]
                for phrase in ("乐曲", "处分", "曲子")
            },
        }
        overlap = {
            "lookup_table": {"lookup_overlap_0": {"着": "着.ss05"}},
            "patterns": {
                "背着手": {
                    "ignore": "背 着' 手",
                    "pattern": [{"背": None}, {"着": None}, {"手": None}],
                },
                "着手": {
                    "ignore": None,
                    "pattern": [{"着": "lookup_overlap_0"}, {"手": None}],
                },
            },
        }
        single, multi_path, overlap_path = _write_tables(
            tmp_path,
            single="2, 分, fèn, [~外]\n",
            multi=json.dumps(multi, ensure_ascii=False),
            overlap=json.dumps(overlap, ensure_ascii=False),
        )
        return gsub_table(
            PhraseTables.load(single, multi_path, overlap_path),
            (),
            MappingDataManager({str(ord(c)): cls._gid(c) for c in cls.CHARS}),
        )

    @classmethod
    def _run(cls, text: str) -> list[str]:
        """Glyphs of text; a character followed by * shows that reading."""
        glyphs: list[str] = []
        for char in text:
            if char == "*":
                glyphs[-1] += ".ss02"
            else:
                glyphs.append(cls._gid(char))
        return glyphs

    @pytest.mark.unit
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("处分", "处*分*"),
            ("分外", "分*外"),
            ("乐曲", "乐*曲*"),
            ("曲子", "曲*子*"),
            # 分外 changes 分 in lookup_rclt_0 before 处分 runs
            ("处分外", "处*分*外"),
            # 乐曲 and 曲子 share 曲 in one lookup
            ("乐曲子", "乐*曲*子*"),
        ],
    )
    def test_agreeing_phrases_all_show_their_readings(self, tmp_path, text, expected):
        gsub = self._gsub(tmp_path)
        assert _shape(gsub, self._run(text)) == self._run(expected)

    @pytest.mark.unit
    def test_longer_phrase_overrules_the_phrase_inside_it(self, tmp_path):
        gsub = self._gsub(tmp_path)
        zhe = self._gid("着")
        assert _shape(gsub, self._run("着手"))[0] == f"{zhe}.ss05"
        assert _shape(gsub, self._run("背着手")) == self._run("背着手")

    @pytest.mark.unit
    def test_a_reading_chosen_with_a_selector_is_kept(self, tmp_path):
        gsub = self._gsub(tmp_path)
        chosen = [self._gid("处"), f"{self._gid('分')}.ss03", self._gid("外")]
        assert _shape(gsub, chosen) == chosen

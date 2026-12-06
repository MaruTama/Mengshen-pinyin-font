"""
Tests for GSUBTableGenerator class.

These tests verify the OpenType GSUB table generation functionality including
contextual substitutions, pattern processing, and legacy compatibility.
Following TDD principles with comprehensive coverage of all generation phases.
"""

import json
from pathlib import Path
from typing import cast
from unittest.mock import Mock, mock_open, patch

import pytest

from refactored.config import FontConstants
from refactored.data import CharacterDataManager, MappingDataManager
from refactored.tables.gsub_table_generator import GSUBTableGenerator


def _write_tables(tmp_path, multi="{}", overlap="{}", single=""):
    """Write the three polyphone table files and return their paths."""
    paths = (
        tmp_path / "single.txt",
        tmp_path / "multi.json",
        tmp_path / "overlap.json",
    )
    for path, content in zip(paths, (single, multi, overlap)):
        path.write_text(content, encoding="utf-8")
    return paths


class TestGSUBTableGeneratorInitialization:
    """Test GSUBTableGenerator initialization and setup."""

    def _create_mock_managers(self):
        """Create mock managers for testing."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        return character_manager, mapping_manager

    def _create_mock_cmap_table(self):
        """Create mock cmap table."""
        return {
            "19968": "uni4E00",  # 一
            "20013": "uni4E2D",  # 中
            "22269": "uni570D",  # 國
            "34892": "uni884C",  # 行
        }

    @pytest.mark.unit
    def test_initialization_basic(self):
        """Test basic GSUBTableGenerator initialization."""
        character_manager, mapping_manager = self._create_mock_managers()
        cmap_table = self._create_mock_cmap_table()

        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        # Verify initialization
        assert generator.single_table_path == Path("/mock/single.txt")
        assert generator.multi_table_path == Path("/mock/multi.json")
        assert generator.overlap_table_path == Path("/mock/exception.json")
        assert generator.character_manager is character_manager
        assert generator.mapping_manager is mapping_manager
        assert generator.cmap_table is cmap_table
        assert generator.lookup_order == set()
        assert generator.single == [{}]
        assert generator.multi == {}
        assert generator.overlap == {}

    @pytest.mark.unit
    def test_initialization_gsub_structure(self):
        """Test that initial GSUB structure matches legacy format."""
        character_manager, mapping_manager = self._create_mock_managers()
        cmap_table = self._create_mock_cmap_table()

        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        gsub_data = generator.gsub_data

        # Verify language tables
        assert "languages" in gsub_data
        assert "DFLT_DFLT" in gsub_data["languages"]
        assert "hani_DFLT" in gsub_data["languages"]
        assert gsub_data["languages"]["DFLT_DFLT"]["features"] == [
            "aalt_00000",
            "rclt_00000",
        ]
        assert gsub_data["languages"]["hani_DFLT"]["features"] == [
            "aalt_00001",
            "rclt_00001",
        ]

        # Verify feature tables
        assert "features" in gsub_data
        assert gsub_data["features"]["aalt_00000"] == ["lookup_aalt_0", "lookup_aalt_1"]
        assert gsub_data["features"]["aalt_00001"] == ["lookup_aalt_0", "lookup_aalt_1"]
        assert gsub_data["features"]["rclt_00000"] == [
            "lookup_rclt_0",
            "lookup_rclt_1",
            "lookup_rclt_2",
        ]
        assert gsub_data["features"]["rclt_00001"] == [
            "lookup_rclt_0",
            "lookup_rclt_1",
            "lookup_rclt_2",
        ]

        # Verify initial lookup structure
        assert "lookups" in gsub_data
        lookups = gsub_data["lookups"]

        # Check aalt lookups
        assert "lookup_aalt_0" in lookups
        assert lookups["lookup_aalt_0"]["type"] == "gsub_single"
        assert lookups["lookup_aalt_0"]["subtables"] == [{}]

        assert "lookup_aalt_1" in lookups
        assert lookups["lookup_aalt_1"]["type"] == "gsub_alternate"
        assert lookups["lookup_aalt_1"]["subtables"] == [{}]

        # Check rclt lookups
        assert "lookup_rclt_0" in lookups
        assert lookups["lookup_rclt_0"]["type"] == "gsub_chaining"
        assert lookups["lookup_rclt_0"]["subtables"] == []

        # Verify initial lookup order
        assert gsub_data["lookupOrder"] == [
            "lookup_aalt_0",
            "lookup_aalt_1",
            "lookup_rclt_0",
            "lookup_rclt_1",
            "lookup_rclt_2",
        ]


class TestGSUBTableGeneratorPatternLoading:
    """Test pattern file loading functionality."""

    def _create_test_generator(self, tmp_path, single_content=""):
        """Create test generator whose three table files exist."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {"19968": "uni4E00", "20013": "uni4E2D"}

        single_table_path = tmp_path / "single.txt"
        single_table_path.write_text(single_content, encoding="utf-8")
        multi_table_path = tmp_path / "multi.json"
        multi_table_path.write_text("{}", encoding="utf-8")
        overlap_table_path = tmp_path / "overlap.json"
        overlap_table_path.write_text("{}", encoding="utf-8")

        return GSUBTableGenerator(
            single_table_path=single_table_path,
            multi_table_path=multi_table_path,
            overlap_table_path=overlap_table_path,
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

    @pytest.mark.unit
    def test_load_single_file(self, tmp_path):
        """Test loading single substitution file."""
        # Mock single substitution file content
        single_content = [
            "1, 中, zhōng, [~的~之]\n",
            "2, 中, zhòng, [~心~央]\n",
            "3, 中, zhòng, [打~|中~意]\n",
        ]

        generator = self._create_test_generator(
            tmp_path, single_content="".join(single_content)
        )
        generator._load_pattern_data()

        # Verify single substitution data (order 1 is skipped, order 2+ becomes index 0+)
        assert len(generator.single) == 2  # Orders 2 and 3 -> indices 0 and 1

        # Order 2 -> index 0
        assert "中" in generator.single[0]
        assert generator.single[0]["中"]["variational_pronunciation"] == "zhòng"
        assert generator.single[0]["中"]["patterns"] == "[~心~央]"

        # Order 3 -> index 1
        assert "中" in generator.single[1]
        assert generator.single[1]["中"]["variational_pronunciation"] == "zhòng"
        assert generator.single[1]["中"]["patterns"] == "[打~|中~意]"

    @pytest.mark.unit
    def test_load_single_skip_order_1(self, tmp_path):
        """Test that single substitution skips order 1 entries."""
        single_content = [
            "1, 行, xíng, [~走]\n",  # Should be skipped
            "2, 行, háng, [银~]\n",  # Should be loaded at index 0
        ]

        generator = self._create_test_generator(
            tmp_path, single_content="".join(single_content)
        )
        generator._load_pattern_data()

        # Should only have 1 pattern (order 2 -> index 0)
        assert len(generator.single) == 1
        assert "行" in generator.single[0]
        assert generator.single[0]["行"]["variational_pronunciation"] == "háng"

    @pytest.mark.unit
    def test_load_multi_file(self, tmp_path):
        """Test loading multi substitution JSON file."""
        generator = self._create_test_generator(tmp_path)

        multi_data = {
            "lookup_table": {
                "lookup_0": {"中": "中.ss02"},
                "lookup_1": {"国": "国.ss03"},
            },
            "patterns": {"中国": [{"中": "lookup_0"}, {"国": "lookup_1"}]},
        }

        with patch("builtins.open", mock_open()):
            with patch("orjson.loads", return_value=multi_data):
                generator._load_pattern_data()

        assert generator.multi == multi_data
        assert "lookup_table" in generator.multi
        assert "patterns" in generator.multi

    @pytest.mark.unit
    def test_load_overlap_file(self, tmp_path):
        """Test loading overlapping phrases JSON file."""
        generator = self._create_test_generator(tmp_path)

        exception_data = {
            "lookup_table": {"lookup_exception_0": {"特": "特.ss10"}},
            "patterns": {
                "特别": {"ignore": "特' 别", "pattern": [{"特": "lookup_exception_0"}]}
            },
        }

        with (
            patch("builtins.open", mock_open()),
            patch("orjson.loads", side_effect=[{}, exception_data]),
        ):  # multi empty, exception has data
            generator._load_pattern_data()

        assert generator.overlap == exception_data

    @pytest.mark.unit
    def test_load_single_malformed_lines(self, tmp_path):
        """Test handling of malformed single substitution lines."""
        single_content = [
            "2, 中, zhòng\n",  # Missing patterns field
            "invalid line\n",  # Completely invalid
            "2, 行, háng, [银~]\n",  # Valid line
        ]

        generator = self._create_test_generator(
            tmp_path, single_content="".join(single_content)
        )
        generator._load_pattern_data()

        # Should only load the valid line
        assert len(generator.single) == 1
        assert "行" in generator.single[0]
        assert "中" not in generator.single[0]  # Malformed line skipped


class TestGSUBTableGeneratorAALTFeature:
    """Test AALT feature generation."""

    def _create_test_generator_with_characters(self):
        """Create generator with mock character data."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {
            "19968": "uni4E00",  # 一 (single pronunciation)
            "20013": "uni4E2D",  # 中 (multiple pronunciations)
            "22283": "uni570B",  # 國 (multiple pronunciations)
        }

        # Mock single pronunciation characters
        single_char_info = Mock()
        single_char_info.character = "一"
        character_manager.get_single_pronunciation_characters.return_value = [
            single_char_info
        ]

        # Mock multiple pronunciation characters
        multi_char_info_1 = Mock()
        multi_char_info_1.character = "中"
        multi_char_info_1.pronunciations = ["zhōng", "zhòng"]

        multi_char_info_2 = Mock()
        multi_char_info_2.character = "國"
        multi_char_info_2.pronunciations = ["guó"]

        character_manager.iter_multiple_pronunciation_characters.return_value = iter(
            [multi_char_info_1, multi_char_info_2]
        )

        return GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

    @pytest.mark.unit
    def test_make_aalt_feature_single_pronunciation(self):
        """Test AALT feature for single pronunciation characters."""
        generator = self._create_test_generator_with_characters()

        generator._make_aalt_feature()

        # Check lookup_aalt_0 (single pronunciation)
        aalt_0_subtables = generator.gsub_data["lookups"]["lookup_aalt_0"]["subtables"][
            0
        ]
        assert "uni4E00" in aalt_0_subtables  # 一
        assert aalt_0_subtables["uni4E00"] == "uni4E00.ss00"

        # Verify lookup order tracking
        assert "lookup_aalt_0" in generator.lookup_order

    @pytest.mark.unit
    def test_make_aalt_feature_multiple_pronunciation(self):
        """Multi-pronunciation characters populate lookup_aalt_1 (gsub_alternate).

        Each homograph maps to [cid.ss00, cid.ss01, ..., cid.ss{N}] where
        ss00 is the glyph without pinyin and ss01..ssN are its N readings.
        """
        generator = self._create_test_generator_with_characters()

        generator._make_aalt_feature()

        aalt_1_subtables = generator.gsub_data["lookups"]["lookup_aalt_1"]["subtables"][
            0
        ]

        # 中 has 2 pronunciations -> alternates ss00, ss01, ss02
        assert aalt_1_subtables["uni4E2D"] == [
            "uni4E2D.ss00",
            "uni4E2D.ss01",
            "uni4E2D.ss02",
        ]

        # 國 has 1 pronunciation -> alternates ss00, ss01
        assert aalt_1_subtables["uni570B"] == ["uni570B.ss00", "uni570B.ss01"]

        # Single-pronunciation characters stay in lookup_aalt_0 only
        assert "uni4E00" not in aalt_1_subtables

        # Verify lookup order tracking
        assert "lookup_aalt_1" in generator.lookup_order

    @pytest.mark.unit
    def test_make_aalt_feature_multiple_pronunciation_missing_cmap(self):
        """Homographs missing from cmap are skipped in lookup_aalt_1."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        character_manager.get_single_pronunciation_characters.return_value = []

        multi_char_info = Mock()
        multi_char_info.character = "中"
        multi_char_info.pronunciations = ["zhōng", "zhòng"]
        character_manager.iter_multiple_pronunciation_characters.return_value = iter(
            [multi_char_info]
        )

        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table={},
        )

        generator._make_aalt_feature()

        aalt_1_subtables = generator.gsub_data["lookups"]["lookup_aalt_1"]["subtables"][
            0
        ]
        assert aalt_1_subtables == {}

    @pytest.mark.unit
    def test_make_aalt_feature_missing_cmap(self):
        """Test AALT feature when characters missing from cmap."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {}  # Empty cmap

        # Mock character data
        single_char_info = Mock()
        single_char_info.character = "missing"
        character_manager.get_single_pronunciation_characters.return_value = [
            single_char_info
        ]
        character_manager.iter_multiple_pronunciation_characters.return_value = iter([])

        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        generator._make_aalt_feature()

        # Should not create entries for missing characters
        aalt_0_subtables = generator.gsub_data["lookups"]["lookup_aalt_0"]["subtables"][
            0
        ]
        assert len(aalt_0_subtables) == 0


class TestGSUBTableGeneratorRCLT0Feature:
    """Test RCLT0 feature generation (single substitution processing)."""

    def _create_test_generator_with_single(self):
        """Create generator with single substitution data."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {
            "20013": "uni4E2D",  # 中
            "34892": "uni884C",  # 行
            "30340": "uni7684",  # 的
            "20043": "uni4E4B",  # 之
            "24515": "uni5FC3",  # 心
            "22830": "uni592E",  # 央
            "38134": "uni9280",  # 银
        }

        # Mock mapping manager
        mapping_manager.has_glyph_for_character.return_value = True

        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        # Set up single substitution data manually
        generator.single = [
            {  # Index 0 (order 2)
                "中": {"variational_pronunciation": "zhòng", "patterns": "[~心|~央]"}
            },
            {  # Index 1 (order 3)
                "行": {"variational_pronunciation": "háng", "patterns": "[银~]"}
            },
        ]

        return generator

    @pytest.mark.unit
    def test_make_rclt0_feature_creates_lookup_tables(self):
        """Test that RCLT0 creates lookup_single_* tables."""
        generator = self._create_test_generator_with_single()

        generator._make_rclt0_feature()

        lookups = generator.gsub_data["lookups"]

        # Should create lookup_single_2 and lookup_single_3 (for indices 0 and 1)
        assert "lookup_single_2" in lookups
        assert "lookup_single_3" in lookups

        # Verify structure
        assert lookups["lookup_single_2"]["type"] == "gsub_single"
        assert isinstance(lookups["lookup_single_2"]["subtables"], list)
        assert len(lookups["lookup_single_2"]["subtables"]) == 1

        # Verify lookup order tracking
        assert "lookup_single_2" in generator.lookup_order
        assert "lookup_single_3" in generator.lookup_order

    @pytest.mark.unit
    def test_make_rclt0_feature_substitution_rules(self):
        """Test RCLT0 substitution rules generation."""
        generator = self._create_test_generator_with_single()

        generator._make_rclt0_feature()

        lookups = generator.gsub_data["lookups"]

        # Check lookup_single_2 substitutions (index 0, SS index = SS_VARIATIONAL_PRONUNCIATION + 0)
        lookup_single_2_subtables = lookups["lookup_single_2"]["subtables"][0]
        ss_index_0 = FontConstants.SS_VARIATIONAL_PRONUNCIATION + 0
        assert "uni4E2D" in lookup_single_2_subtables
        assert lookup_single_2_subtables["uni4E2D"] == f"uni4E2D.ss{ss_index_0:02d}"

        # Check lookup_single_3 substitutions (index 1, SS index = SS_VARIATIONAL_PRONUNCIATION + 1)
        lookup_single_3_subtables = lookups["lookup_single_3"]["subtables"][0]
        ss_index_1 = FontConstants.SS_VARIATIONAL_PRONUNCIATION + 1
        assert "uni884C" in lookup_single_3_subtables
        assert lookup_single_3_subtables["uni884C"] == f"uni884C.ss{ss_index_1:02d}"

    @pytest.mark.unit
    def test_make_rclt0_feature_context_patterns(self):
        """Test RCLT0 contextual pattern generation."""
        generator = self._create_test_generator_with_single()

        generator._make_rclt0_feature()

        # Check rclt_0 subtables for contextual rules
        rclt_0_subtables = generator.gsub_data["lookups"]["lookup_rclt_0"]["subtables"]

        # Should have contextual rules for pattern "[~心|~央]" and "[银~]"
        assert len(rclt_0_subtables) > 0

        # Verify structure of contextual rules
        for subtable in rclt_0_subtables:
            assert "match" in subtable
            assert "apply" in subtable
            assert "inputBegins" in subtable
            assert "inputEnds" in subtable

    @pytest.mark.unit
    def test_make_rclt0_feature_multi_char_right_context(self):
        """右文脈が2文字以上のパターン（例: 藏 の "~红花"）もルール化される。

        レガシー実装は sub uni85CF' lookup lookup_0 uni7D05 uni82B1 ;
        のように文字ごとの文脈グループを生成していた。
        """
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        mapping_manager.has_glyph_for_character.return_value = True
        cmap_table = {
            "34255": "uni85CF",  # 藏
            "32418": "uni7EA2",  # 红
            "33457": "uni82B1",  # 花
        }
        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )
        generator.single = [
            {"藏": {"variational_pronunciation": "zàng", "patterns": "[~红花]"}}
        ]

        generator._make_rclt0_feature()

        rclt_0_subtables = generator.gsub_data["lookups"]["lookup_rclt_0"]["subtables"]
        expected_rule = {
            "match": [["uni85CF"], ["uni7EA2"], ["uni82B1"]],
            "apply": [{"at": 0, "lookup": "lookup_single_2"}],
            "inputBegins": 0,
            "inputEnds": 1,
        }
        assert expected_rule in rclt_0_subtables

    @pytest.mark.unit
    def test_make_rclt0_feature_multi_char_left_context(self):
        """左文脈が2文字以上のパターン（例: 和 の "一唱一~"）もルール化される。"""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        mapping_manager.has_glyph_for_character.return_value = True
        cmap_table = {
            "21644": "uni548C",  # 和
            "19968": "uni4E00",  # 一
            "21809": "uni5531",  # 唱
        }
        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )
        generator.single = [
            {"和": {"variational_pronunciation": "hè", "patterns": "[一唱一~]"}}
        ]

        generator._make_rclt0_feature()

        rclt_0_subtables = generator.gsub_data["lookups"]["lookup_rclt_0"]["subtables"]
        expected_rule = {
            "match": [["uni4E00"], ["uni5531"], ["uni4E00"], ["uni548C"]],
            "apply": [{"at": 3, "lookup": "lookup_single_2"}],
            "inputBegins": 3,
            "inputEnds": 4,
        }
        assert expected_rule in rclt_0_subtables

    @pytest.mark.unit
    def test_make_rclt0_feature_multi_char_context_missing_cid_drops_rule(self):
        """文脈の1文字でも cmap に無ければ、そのルールごと破棄される（部分的な match は作らない）。

        藏 の "~红花" で 花 が cmap に無いケース: 红 だけの不完全な match を
        生成せず、ルール自体を捨てる。
        """
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        mapping_manager.has_glyph_for_character.return_value = True
        cmap_table = {
            "34255": "uni85CF",  # 藏
            "32418": "uni7EA2",  # 红
            # 花 (33457) is intentionally missing from cmap
        }
        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )
        generator.single = [
            {"藏": {"variational_pronunciation": "zàng", "patterns": "[~红花]"}}
        ]

        generator._make_rclt0_feature()

        rclt_0_subtables = generator.gsub_data["lookups"]["lookup_rclt_0"]["subtables"]
        assert rclt_0_subtables == []

    @pytest.mark.unit
    def test_make_rclt0_feature_max_patterns_limit(self):
        """Test RCLT0 maximum patterns limit."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {}

        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        # Create 11 patterns (exceeds limit of 10)
        generator.single = [{} for _ in range(11)]

        with pytest.raises(
            ValueError, match="Maximum 10 pronunciation patterns supported"
        ):
            generator._make_rclt0_feature()

    @pytest.mark.unit
    def test_make_rclt0_feature_no_glyph_available(self):
        """Test RCLT0 when no glyph available for character."""
        generator = self._create_test_generator_with_single()

        # Mock mapping manager to return False
        generator.mapping_manager.has_glyph_for_character.return_value = False

        generator._make_rclt0_feature()

        # Should create lookup tables but no substitutions
        lookups = generator.gsub_data["lookups"]
        lookup_single_2_subtables = lookups["lookup_single_2"]["subtables"][0]
        lookup_single_3_subtables = lookups["lookup_single_3"]["subtables"][0]

        assert len(lookup_single_2_subtables) == 0
        assert len(lookup_single_3_subtables) == 0


class TestGSUBTableGeneratorRCLT1Feature:
    """Test RCLT1 feature generation (multi substitution processing)."""

    def _create_test_generator_with_multi(self):
        """Create generator with multi substitution data."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {"20013": "uni4E2D", "22283": "uni570B"}  # 中  # 國

        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        # Set up multi substitution data
        # MultiData does not model the nested lookup_table shape.
        generator.multi = {  # ty: ignore[invalid-assignment]
            "lookup_table": {
                "lookup_pt2_0": {"中": "中.ss05"},
                "lookup_pt2_1": {"國": "國.ss06"},
            },
            "patterns": {"中國": [{"中": "lookup_pt2_0"}, {"國": "lookup_pt2_1"}]},
        }

        return generator

    @pytest.mark.unit
    def test_make_rclt1_feature_creates_lookup_tables(self):
        """Test RCLT1 creates lookup tables from multi substitution."""
        generator = self._create_test_generator_with_multi()

        generator._make_rclt1_feature()

        lookups = generator.gsub_data["lookups"]

        # Should create lookup tables from multi
        assert "lookup_pt2_0" in lookups
        assert "lookup_pt2_1" in lookups

        # Verify structure
        assert lookups["lookup_pt2_0"]["type"] == "gsub_single"
        assert isinstance(lookups["lookup_pt2_0"]["subtables"], list)
        assert len(lookups["lookup_pt2_0"]["subtables"]) == 1

        # Verify lookup order tracking
        assert "lookup_pt2_0" in generator.lookup_order
        assert "lookup_pt2_1" in generator.lookup_order

    @pytest.mark.unit
    def test_make_rclt1_feature_substitution_rules(self):
        """Test RCLT1 substitution rules from lookup table."""
        generator = self._create_test_generator_with_multi()

        generator._make_rclt1_feature()

        lookups = generator.gsub_data["lookups"]

        # Check lookup_pt2_0 substitutions
        lookup_pt2_0_subtables = lookups["lookup_pt2_0"]["subtables"][0]
        assert "uni4E2D" in lookup_pt2_0_subtables
        assert (
            lookup_pt2_0_subtables["uni4E2D"] == "uni4E2D.ss05"
        )  # 中 -> 中.ss05 (hanzi replaced with cid)

        # Check lookup_pt2_1 substitutions
        lookup_pt2_1_subtables = lookups["lookup_pt2_1"]["subtables"][0]
        assert "uni570B" in lookup_pt2_1_subtables
        assert lookup_pt2_1_subtables["uni570B"] == "uni570B.ss06"

    @pytest.mark.unit
    def test_make_rclt1_feature_contextual_patterns(self):
        """Test RCLT1 contextual patterns for lookup_rclt_1."""
        generator = self._create_test_generator_with_multi()

        generator._make_rclt1_feature()

        # One rule per changed character of 中國. The rule changes only the
        # original glyph; the other character is context and may already
        # show the reading 中國 gives it.
        rclt_1_subtables = generator.gsub_data["lookups"]["lookup_rclt_1"]["subtables"]

        assert rclt_1_subtables == [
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
    def test_make_rclt1_feature_empty_multi(self):
        """Test RCLT1 with empty multi substitution."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {}

        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        # Empty multi substitution
        generator.multi = {}

        generator._make_rclt1_feature()

        # Should not create any new lookups
        lookups = generator.gsub_data["lookups"]

        # Only base lookups should exist
        expected_base_lookups = {
            "lookup_aalt_0",
            "lookup_aalt_1",
            "lookup_rclt_0",
            "lookup_rclt_1",
            "lookup_rclt_2",
        }
        actual_lookups = set(lookups.keys())
        assert actual_lookups == expected_base_lookups


class TestGSUBTableGeneratorRCLT2Feature:
    """Test RCLT2 feature generation (overlapping phrases processing)."""

    def _create_test_generator_with_overlap(self):
        """Create generator with overlapping phrases data."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {"29305": "uni7279", "21035": "uni522B"}  # 特  # 别

        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        # Set up overlapping phrases data
        # OverlapData does not model the nested lookup_table shape.
        generator.overlap = {  # ty: ignore[invalid-assignment]
            "lookup_table": {"lookup_exception_0": {"特": "特.ss10"}},
            "patterns": {
                "特别": {"ignore": "特' 别", "pattern": [{"特": "lookup_exception_0"}]}
            },
        }

        return generator

    @pytest.mark.unit
    def test_make_rclt2_feature_creates_lookup_tables(self):
        """Test RCLT2 creates lookup tables from overlapping phrases."""
        generator = self._create_test_generator_with_overlap()

        generator._make_rclt2_feature()

        lookups = generator.gsub_data["lookups"]

        # Should create lookup table from overlap
        assert "lookup_exception_0" in lookups
        assert lookups["lookup_exception_0"]["type"] == "gsub_single"

        # Verify lookup order tracking
        assert "lookup_exception_0" in generator.lookup_order

    @pytest.mark.unit
    def test_make_rclt2_feature_substitution_rules(self):
        """Test RCLT2 substitution rules from exception lookup table."""
        generator = self._create_test_generator_with_overlap()

        generator._make_rclt2_feature()

        lookups = generator.gsub_data["lookups"]

        # Check exception lookup substitutions
        exception_subtables = lookups["lookup_exception_0"]["subtables"][0]
        assert "uni7279" in exception_subtables
        assert exception_subtables["uni7279"] == "uni7279.ss10"  # 特 -> 特.ss10

    @pytest.mark.unit
    def test_make_rclt2_feature_ignore_patterns(self):
        """Test RCLT2 ignore pattern processing."""
        generator = self._create_test_generator_with_overlap()

        generator._make_rclt2_feature()

        # Check rclt_2 subtables for ignore patterns
        rclt_2_subtables = generator.gsub_data["lookups"]["lookup_rclt_2"]["subtables"]

        # Should have at least one rule for ignore pattern
        ignore_rules = [rule for rule in rclt_2_subtables if not rule.get("apply")]
        assert len(ignore_rules) > 0

        # Verify ignore rule structure
        ignore_rule = ignore_rules[0]
        assert "match" in ignore_rule
        assert ignore_rule["apply"] == []  # Empty apply for ignore

    @pytest.mark.unit
    def test_make_rclt2_feature_normal_patterns(self):
        """Test RCLT2 normal pattern processing."""
        generator = self._create_test_generator_with_overlap()

        generator._make_rclt2_feature()

        # Check rclt_2 subtables for normal patterns
        rclt_2_subtables = generator.gsub_data["lookups"]["lookup_rclt_2"]["subtables"]

        # Should have rules with apply
        normal_rules = [rule for rule in rclt_2_subtables if rule.get("apply")]
        assert len(normal_rules) > 0

        # Verify normal rule structure
        normal_rule = normal_rules[0]
        assert "match" in normal_rule
        assert "apply" in normal_rule
        assert len(normal_rule["apply"]) > 0

    @pytest.mark.unit
    def test_make_rclt2_feature_empty_overlap(self):
        """Test RCLT2 with empty overlapping phrases."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {}

        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        # Empty overlapping phrases
        generator.overlap = {}

        generator._make_rclt2_feature()

        # Should not create any new lookups
        lookups = generator.gsub_data["lookups"]
        expected_base_lookups = {
            "lookup_aalt_0",
            "lookup_aalt_1",
            "lookup_rclt_0",
            "lookup_rclt_1",
            "lookup_rclt_2",
        }
        actual_lookups = set(lookups.keys())
        assert actual_lookups == expected_base_lookups


class TestGSUBTableGeneratorLookupOrder:
    """Test lookup order generation."""

    @pytest.mark.unit
    def test_make_lookup_order_basic(self):
        """Test basic lookup order generation."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {}

        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        # Add some lookups to track
        generator.lookup_order.add("lookup_aalt_1")
        generator.lookup_order.add("lookup_single_2")
        generator.lookup_order.add("lookup_single_3")

        with patch("builtins.print"):  # Suppress debug output
            generator._make_lookup_order()

        expected_order = [
            "lookup_aalt_0",
            "lookup_aalt_1",
            "lookup_single_2",
            "lookup_single_3",
            "lookup_rclt_0",
            "lookup_rclt_1",
            "lookup_rclt_2",
        ]

        assert generator.gsub_data["lookupOrder"] == expected_order

    @pytest.mark.unit
    def test_make_lookup_order_no_aalt_1(self):
        """Test lookup order when aalt_1 is not present."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {}

        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        generator.lookup_order.add("lookup_single_2")

        with patch("builtins.print"):  # Suppress debug output
            generator._make_lookup_order()

        expected_order = [
            "lookup_aalt_0",
            "lookup_single_2",
            "lookup_rclt_0",
            "lookup_rclt_1",
            "lookup_rclt_2",
        ]

        assert generator.gsub_data["lookupOrder"] == expected_order

    @pytest.mark.unit
    def test_make_lookup_order_filters_non_strings(self):
        """Test that lookup order filters out non-string values."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {}

        generator = GSUBTableGenerator(
            single_table_path=Path("/mock/single.txt"),
            multi_table_path=Path("/mock/multi.json"),
            overlap_table_path=Path("/mock/exception.json"),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        # Add mixed types to lookup_order
        generator.lookup_order.add(123)  # ty: ignore[invalid-argument-type]
        generator.lookup_order.add("lookup_single_2")
        generator.lookup_order.add(None)  # ty: ignore[invalid-argument-type]

        with patch("builtins.print"):  # Suppress debug output
            generator._make_lookup_order()

        expected_order = [
            "lookup_aalt_0",
            "lookup_single_2",
            "lookup_rclt_0",
            "lookup_rclt_1",
            "lookup_rclt_2",
        ]

        assert generator.gsub_data["lookupOrder"] == expected_order


class TestGSUBTableGeneratorIntegration:
    """Test complete GSUB table generation integration."""

    @pytest.mark.unit
    def test_generate_gsub_table_complete_flow(self, tmp_path):
        """Test complete GSUB table generation flow."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {"20013": "uni4E2D"}  # 中

        # Mock character data
        single_char_info = Mock()
        single_char_info.character = "中"
        character_manager.get_single_pronunciation_characters.return_value = [
            single_char_info
        ]
        character_manager.iter_multiple_pronunciation_characters.return_value = iter([])

        # Mock mapping
        mapping_manager.has_glyph_for_character.return_value = True

        single, multi, overlap = _write_tables(tmp_path)
        generator = GSUBTableGenerator(
            single_table_path=single,
            multi_table_path=multi,
            overlap_table_path=overlap,
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        with patch("builtins.print"):  # Suppress debug output
            result = generator.generate_gsub_table()

        # Verify complete structure
        assert "languages" in result
        assert "features" in result
        assert "lookups" in result
        assert "lookupOrder" in result

        # Verify AALT feature was processed
        aalt_0_subtables = result["lookups"]["lookup_aalt_0"]["subtables"][0]
        assert "uni4E2D" in aalt_0_subtables

        # Verify lookup order is set
        assert isinstance(result["lookupOrder"], list)
        assert "lookup_aalt_0" in result["lookupOrder"]

    @pytest.mark.unit
    def test_generate_gsub_table_with_all_patterns(self, tmp_path):
        """Test GSUB generation with all pattern types."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {
            "20013": "uni4E2D",  # 中
            "22269": "uni570D",  # 國
            "24515": "uni5FC3",  # 心
        }

        # Mock character data
        character_manager.get_single_pronunciation_characters.return_value = []

        multi_char_info = Mock()
        multi_char_info.character = "中"
        multi_char_info.pronunciations = ["zhōng", "zhòng"]
        character_manager.iter_multiple_pronunciation_characters.return_value = iter(
            [multi_char_info]
        )

        mapping_manager.has_glyph_for_character.return_value = True

        multi = {
            "lookup_table": {"lookup_pt2_0": {"中": "中.ss05"}},
            "patterns": {"中國": [{"中": "lookup_pt2_0"}]},
        }
        overlap = {
            "lookup_table": {"lookup_exc_0": {"中": "中.ss10"}},
            "patterns": {"中国": {"pattern": [{"中": "lookup_exc_0"}]}},
        }
        single_path, multi_path, overlap_path = _write_tables(
            tmp_path,
            single="2, 中, zhòng, [~心]\n",
            multi=json.dumps(multi, ensure_ascii=False),
            overlap=json.dumps(overlap, ensure_ascii=False),
        )

        generator = GSUBTableGenerator(
            single_table_path=single_path,
            multi_table_path=multi_path,
            overlap_table_path=overlap_path,
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        with patch("builtins.print"):  # Suppress debug output
            result = generator.generate_gsub_table()

        # Verify all features were processed
        lookups = result["lookups"]

        # AALT features: multiple pronunciation character -> lookup_aalt_1
        assert lookups["lookup_aalt_1"]["type"] == "gsub_alternate"
        aalt_subtable = cast(
            dict[str, list[str]], lookups["lookup_aalt_1"]["subtables"][0]
        )
        assert aalt_subtable["uni4E2D"] == [
            "uni4E2D.ss00",
            "uni4E2D.ss01",
            "uni4E2D.ss02",
        ]
        assert "lookup_aalt_1" in result["lookupOrder"]

        # RCLT features
        assert "lookup_single_2" in lookups  # Single substitution
        assert "lookup_pt2_0" in lookups  # Multi substitution
        assert "lookup_exc_0" in lookups  # Overlapping phrases

        # Contextual rules - rclt_0 initialized as empty, populated based on pattern complexity
        assert isinstance(
            lookups["lookup_rclt_0"]["subtables"], list
        )  # Single substitution context
        assert (
            len(lookups["lookup_rclt_1"]["subtables"]) > 0
        )  # Multi substitution context
        assert len(lookups["lookup_rclt_2"]["subtables"]) > 0  # Exception context


class TestGSUBTableGeneratorErrorHandling:
    """Test error handling and edge cases."""

    @staticmethod
    def _generator_for(tmp_path, **contents):
        single, multi, overlap = _write_tables(tmp_path, **contents)
        return GSUBTableGenerator(
            single_table_path=single,
            multi_table_path=multi,
            overlap_table_path=overlap,
            character_manager=Mock(spec=CharacterDataManager),
            mapping_manager=Mock(spec=MappingDataManager),
            cmap_table={},
        )

    @pytest.mark.unit
    def test_pattern_loading_file_error(self, tmp_path):
        """Test handling of file reading errors."""
        generator = self._generator_for(tmp_path)

        with patch("builtins.open", side_effect=OSError("File read error")):
            with pytest.raises(IOError):
                generator._load_pattern_data()

    @pytest.mark.unit
    def test_json_parsing_error(self, tmp_path):
        """Malformed JSON in a table is an error, not an empty table."""
        generator = self._generator_for(tmp_path, multi="{ invalid json")

        with pytest.raises(ValueError):
            generator._load_pattern_data()

    @pytest.mark.unit
    def test_empty_cmap_table_handling(self):
        """Test handling of empty cmap table."""
        character_manager = Mock(spec=CharacterDataManager)
        mapping_manager = Mock(spec=MappingDataManager)
        cmap_table = {}  # Empty cmap

        # Mock character data with characters not in cmap
        single_char_info = Mock()
        single_char_info.character = "missing"
        character_manager.get_single_pronunciation_characters.return_value = [
            single_char_info
        ]
        character_manager.iter_multiple_pronunciation_characters.return_value = iter([])

        generator = GSUBTableGenerator(
            single_table_path=Mock(spec=Path),
            multi_table_path=Mock(spec=Path),
            overlap_table_path=Mock(spec=Path),
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table=cmap_table,
        )

        # Should not raise errors, just skip missing characters
        generator._make_aalt_feature()

        # Verify no substitutions were created
        aalt_0_subtables = generator.gsub_data["lookups"]["lookup_aalt_0"]["subtables"][
            0
        ]
        assert len(aalt_0_subtables) == 0


class TestGSUBTableGeneratorMissingTables:
    """A missing polyphone table must stop the build, never degrade silently."""

    @staticmethod
    def _make(single: Path, multi: Path, overlap: Path) -> GSUBTableGenerator:
        return GSUBTableGenerator(
            single_table_path=single,
            multi_table_path=multi,
            overlap_table_path=overlap,
            character_manager=Mock(spec=CharacterDataManager),
            mapping_manager=Mock(spec=MappingDataManager),
            cmap_table={},
        )

    @staticmethod
    def _write_valid(tmp_path: Path) -> dict:
        paths = {
            "single": tmp_path / "duoyinzi_single.txt",
            "multi": tmp_path / "duoyinzi_multi.json",
            "overlap": tmp_path / "duoyinzi_overlap.json",
        }
        paths["single"].write_text("", encoding="utf-8")
        for key in ("multi", "overlap"):
            paths[key].write_text(
                '{"lookup_table": {}, "patterns": {}}', encoding="utf-8"
            )
        return paths

    @pytest.mark.unit
    @pytest.mark.parametrize("missing", ["single", "multi", "overlap"])
    def test_missing_table_raises_with_path_and_hint(self, tmp_path, missing):
        paths = self._write_valid(tmp_path)
        paths[missing].unlink()

        generator = self._make(paths["single"], paths["multi"], paths["overlap"])

        with pytest.raises(FileNotFoundError) as raised:
            generator.generate_gsub_table()

        message = str(raised.value)
        assert str(paths[missing]) in message
        assert "make_pattern_table.py" in message

    @pytest.mark.unit
    def test_all_tables_present_loads(self, tmp_path):
        paths = self._write_valid(tmp_path)
        generator = self._make(paths["single"], paths["multi"], paths["overlap"])
        generator._load_pattern_data()
        assert generator.single == [{}]
        assert generator.multi == {"lookup_table": {}, "patterns": {}}
        assert generator.overlap == {"lookup_table": {}, "patterns": {}}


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

    The tables are the shape make_pattern_table.py writes, for phrases of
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
        character_manager = Mock(spec=CharacterDataManager)
        character_manager.get_single_pronunciation_characters.return_value = []
        character_manager.iter_multiple_pronunciation_characters.return_value = iter([])
        mapping_manager = Mock(spec=MappingDataManager)
        mapping_manager.has_glyph_for_character.return_value = True
        generator = GSUBTableGenerator(
            single_table_path=single,
            multi_table_path=multi_path,
            overlap_table_path=overlap_path,
            character_manager=character_manager,
            mapping_manager=mapping_manager,
            cmap_table={str(ord(c)): cls._gid(c) for c in cls.CHARS},
        )
        return generator.generate_gsub_table()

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

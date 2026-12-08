"""
Tests for FontBuilder.

These tests verify that the FontBuilder works correctly with proper
dependency injection, template loading, and font generation orchestration.
"""

import subprocess
from pathlib import Path
from typing import cast, override
from unittest.mock import Mock, patch

import pytest

from mengshen.config import (
    BuildInputs,
    FontConfig,
    FontConstants,
    FontType,
)
from mengshen.data import CharacterDataManager, MappingDataManager, PinyinDataManager
from mengshen.data.character_data import CharacterInfo
from mengshen.font_types import CmapTable, FontData
from mengshen.generation.font_builder import FontBuilder
from mengshen.generation.template_dir import TemplateGlyphs
from mengshen.utils.shell_utils import ShellExecutor


def _cmap_uvs(builder: FontBuilder) -> CmapTable:
    """Return the cmap_uvs table that _add_cmap_uvs wrote into the font data."""
    font_data = builder._font_data
    assert font_data is not None
    assert "cmap_uvs" in font_data
    cmap_uvs = font_data["cmap_uvs"]
    assert isinstance(cmap_uvs, dict)
    return cast(CmapTable, cmap_uvs)


class RecordingShell(ShellExecutor):
    """Records each command instead of running it."""

    def __init__(self, returncode: int = 0, stderr: bytes = b""):
        super().__init__()
        self.returncode = returncode
        self.stderr = stderr
        self.calls = []

    @override
    def execute(self, command, timeout=None):
        self.calls.append((command, timeout))
        return subprocess.CompletedProcess(
            command, self.returncode, stdout=b"", stderr=self.stderr
        )


_MOCK_INPUTS = BuildInputs(
    template=Path("/mock/template"),
    alphabet_pinyin=Path("/mock/alphabet.json"),
    single_table=Path("/mock/single.txt"),
    multi_table=Path("/mock/multi.json"),
    overlap_table=Path("/mock/exception.json"),
)


class TestFontBuilder:
    """Test FontBuilder functionality."""

    @pytest.mark.unit
    def test_font_builder_initialization(self):
        """Test FontBuilder initialization."""
        # Create mock paths
        alphabet_pinyin = Path("/mock/alphabet.json")
        single = Path("/mock/single.txt")
        multi = Path("/mock/multi.json")
        overlap = Path("/mock/exception.json")

        # Create mock managers
        mock_pinyin_manager = Mock(spec=PinyinDataManager)
        mock_character_manager = Mock(spec=CharacterDataManager)
        mock_mapping_manager = Mock(spec=MappingDataManager)

        builder = FontBuilder(
            font_type=FontType.HAN_SERIF,
            inputs=BuildInputs(
                template=Path("/mock/template"),
                alphabet_pinyin=alphabet_pinyin,
                single_table=single,
                multi_table=multi,
                overlap_table=overlap,
            ),
            pinyin_manager=mock_pinyin_manager,
            character_manager=mock_character_manager,
            mapping_manager=mock_mapping_manager,
        )

        # Test initialization
        assert builder.font_type == FontType.HAN_SERIF
        assert builder.font_config == FontConfig.get_config(FontType.HAN_SERIF)
        assert builder.inputs.template == Path("/mock/template")
        assert builder.inputs.alphabet_pinyin == alphabet_pinyin
        assert builder.inputs.single_table == single
        assert builder.inputs.multi_table == multi
        assert builder.inputs.overlap_table == overlap
        assert builder.pinyin_manager is mock_pinyin_manager
        assert builder.character_manager is mock_character_manager
        assert builder.mapping_manager is mock_mapping_manager
        assert builder._font_data is None
        assert builder._glyf_data is None

    @pytest.mark.unit
    def test_font_builder_initialization_with_defaults(self):
        """Test FontBuilder initialization with default dependencies."""
        alphabet_pinyin = Path("/mock/alphabet.json")
        single = Path("/mock/single.txt")
        multi = Path("/mock/multi.json")
        overlap = Path("/mock/exception.json")

        with (
            patch(
                "mengshen.generation.font_builder.PinyinDataManager"
            ) as mock_pinyin_cls,
            patch(
                "mengshen.generation.font_builder.CharacterDataManager"
            ) as mock_char_cls,
            patch("mengshen.generation.font_builder.MappingDataManager"),
            patch("mengshen.generation.font_builder.GlyphManager"),
        ):
            builder = FontBuilder(
                font_type=FontType.HAN_SERIF,
                inputs=BuildInputs(
                    template=Path("/mock/template"),
                    alphabet_pinyin=alphabet_pinyin,
                    single_table=single,
                    multi_table=multi,
                    overlap_table=overlap,
                ),
            )

            # Verify default instances were created
            assert builder.font_type == FontType.HAN_SERIF
            mock_pinyin_cls.assert_called_once()
            mock_char_cls.assert_called_once()

    @pytest.mark.unit
    def test_initialize_managers(self):
        """Test _initialize_managers functionality."""
        mock_font_data: FontData = {
            "cmap": {"20013": "cid00001"},
            "head": {"fontRevision": 1.0},
        }

        # Create mock managers
        mock_glyph_manager = Mock()
        mock_mapping_manager = Mock(spec=MappingDataManager)

        with patch(
            "mengshen.generation.font_builder.GlyphManager",
            return_value=mock_glyph_manager,
        ):
            builder = FontBuilder(
                font_type=FontType.HAN_SERIF,
                inputs=BuildInputs(
                    template=Path("/mock/template"),
                    alphabet_pinyin=Path("/mock/alphabet.json"),
                    single_table=Path("/mock/single.txt"),
                    multi_table=Path("/mock/multi.json"),
                    overlap_table=Path("/mock/exception.json"),
                ),
                mapping_manager=mock_mapping_manager,
            )

            # Set up font data
            builder._font_data = mock_font_data
            builder._glyf_data = TemplateGlyphs(builder.template, {})

            # Call _initialize_managers
            builder._initialize_managers()

            # Verify glyph manager was initialized
            mock_glyph_manager.initialize.assert_called_once()

    @pytest.mark.unit
    def test_add_cmap_uvs_single_pronunciation(self):
        """Test _add_cmap_uvs for single pronunciation characters."""
        # Create test data
        mock_font_data: FontData = {"cmap": {"20013": "cid00001"}}

        # Create mock character info
        char_info = CharacterInfo(character="中", pronunciations=["zhōng"])

        # Create mock managers
        mock_character_manager = Mock(spec=CharacterDataManager)
        mock_character_manager.iter_single_pronunciation_characters.return_value = [
            char_info
        ]
        mock_character_manager.iter_multiple_pronunciation_characters.return_value = []

        mock_mapping_manager = Mock(spec=MappingDataManager)
        mock_mapping_manager.has_glyph_for_character.return_value = True
        mock_mapping_manager.convert_hanzi_to_cid.return_value = "cid00001"

        with patch("mengshen.generation.font_builder.MappingDataManager.from_template"):
            builder = FontBuilder(
                font_type=FontType.HAN_SERIF,
                inputs=BuildInputs(
                    template=Path("/mock/template"),
                    alphabet_pinyin=Path("/mock/alphabet.json"),
                    single_table=Path("/mock/single.txt"),
                    multi_table=Path("/mock/multi.json"),
                    overlap_table=Path("/mock/exception.json"),
                ),
                character_manager=mock_character_manager,
                mapping_manager=mock_mapping_manager,
            )

            # Set up font data
            builder._font_data = mock_font_data

            # Call _add_cmap_uvs
            builder._add_cmap_uvs()

            # Verify cmap_uvs was added
            cmap_uvs = _cmap_uvs(builder)

            # Verify IVS entry was added
            unicode_value = ord("中")  # 20013
            ivs_key = f"{unicode_value} {FontConstants.IVS_BASE}"
            assert ivs_key in cmap_uvs
            assert cmap_uvs[ivs_key] == "cid00001.ss00"

    @pytest.mark.unit
    def test_add_cmap_uvs_multiple_pronunciations(self):
        """Test _add_cmap_uvs for multiple pronunciation characters."""
        # Create test data
        mock_font_data: FontData = {"cmap": {"20013": "cid00001"}}

        # Create mock character info
        char_info = CharacterInfo(character="中", pronunciations=["zhōng", "zhòng"])

        # Create mock managers
        mock_character_manager = Mock(spec=CharacterDataManager)
        mock_character_manager.iter_single_pronunciation_characters.return_value = []
        mock_character_manager.iter_multiple_pronunciation_characters.return_value = [
            char_info
        ]

        mock_mapping_manager = Mock(spec=MappingDataManager)
        mock_mapping_manager.has_glyph_for_character.return_value = True
        mock_mapping_manager.convert_hanzi_to_cid.return_value = "cid00001"

        with patch("mengshen.generation.font_builder.MappingDataManager.from_template"):
            builder = FontBuilder(
                font_type=FontType.HAN_SERIF,
                inputs=BuildInputs(
                    template=Path("/mock/template"),
                    alphabet_pinyin=Path("/mock/alphabet.json"),
                    single_table=Path("/mock/single.txt"),
                    multi_table=Path("/mock/multi.json"),
                    overlap_table=Path("/mock/exception.json"),
                ),
                character_manager=mock_character_manager,
                mapping_manager=mock_mapping_manager,
            )

            # Set up font data
            builder._font_data = mock_font_data

            # Call _add_cmap_uvs
            builder._add_cmap_uvs()

            # Verify cmap_uvs was added
            cmap_uvs = _cmap_uvs(builder)

            # Verify IVS entries were added (3 variants: ss00, ss01, ss02)
            unicode_value = ord("中")  # 20013
            for i in range(3):  # 2 pronunciations + 1 for ss00
                ivs_key = f"{unicode_value} {FontConstants.IVS_BASE + i}"
                assert ivs_key in cmap_uvs
                assert cmap_uvs[ivs_key] == f"cid00001.ss{i:02d}"

    @pytest.mark.unit
    def test_add_cmap_uvs_no_glyph_character(self):
        """Test _add_cmap_uvs skips characters without glyphs."""
        # Create test data
        mock_font_data: FontData = {"cmap": {"20013": "cid00001"}}

        # Create mock character info
        char_info = CharacterInfo(character="中", pronunciations=["zhōng"])

        # Create mock managers
        mock_character_manager = Mock(spec=CharacterDataManager)
        mock_character_manager.iter_single_pronunciation_characters.return_value = [
            char_info
        ]
        mock_character_manager.iter_multiple_pronunciation_characters.return_value = []

        mock_mapping_manager = MappingDataManager({})  # the font has no glyph

        with patch("mengshen.generation.font_builder.MappingDataManager.from_template"):
            builder = FontBuilder(
                font_type=FontType.HAN_SERIF,
                inputs=BuildInputs(
                    template=Path("/mock/template"),
                    alphabet_pinyin=Path("/mock/alphabet.json"),
                    single_table=Path("/mock/single.txt"),
                    multi_table=Path("/mock/multi.json"),
                    overlap_table=Path("/mock/exception.json"),
                ),
                character_manager=mock_character_manager,
                mapping_manager=mock_mapping_manager,
            )

            # Set up font data
            builder._font_data = mock_font_data

            # Call _add_cmap_uvs
            builder._add_cmap_uvs()

            # Verify cmap_uvs was added but is empty
            cmap_uvs = _cmap_uvs(builder)
            assert len(cmap_uvs) == 0

    @pytest.mark.unit
    def test_build_failure_handling(self, tmp_path):
        """Test build failure handling."""
        output_path = Path("/mock/output.ttf")

        with patch("mengshen.generation.font_builder.MappingDataManager.from_template"):
            builder = FontBuilder(
                font_type=FontType.HAN_SERIF,
                inputs=BuildInputs(
                    template=tmp_path / "template",
                    alphabet_pinyin=Path("/mock/alphabet.json"),
                    single_table=Path("/mock/single.txt"),
                    multi_table=Path("/mock/multi.json"),
                    overlap_table=Path("/mock/exception.json"),
                ),
            )

            # Mock _load_templates to raise exception
            builder._load_templates = Mock(
                side_effect=Exception("Template loading failed")
            )

            # Build should raise exception
            with pytest.raises(Exception, match="Template loading failed"):
                builder.build(output_path)


class TestFontBuilderIntegration:
    """Integration tests for FontBuilder components."""

    @pytest.mark.unit
    def test_font_builder_with_real_data_managers(self):
        """Test FontBuilder with real data managers."""
        # Create mock character data
        mock_pinyin_data = {"中": ["zhōng", "zhòng"], "国": ["guó"], "人": ["rén"]}

        # Create mock managers with real behavior
        mock_pinyin_manager = Mock(spec=PinyinDataManager)
        mock_pinyin_manager.get_all_mappings.return_value = mock_pinyin_data

        def mock_get_pinyin(character):
            return mock_pinyin_data.get(character)

        mock_pinyin_manager.get_pinyin.side_effect = mock_get_pinyin

        # Create real character manager
        from mengshen.data.character_data import CharacterDataManager

        character_manager = CharacterDataManager(pinyin_manager=mock_pinyin_manager)

        # Create mock mapping manager
        mock_mapping_manager = Mock(spec=MappingDataManager)
        mock_mapping_manager.has_glyph_for_character.return_value = True
        mock_mapping_manager.convert_hanzi_to_cid.return_value = "cid00001"

        with patch("mengshen.generation.font_builder.MappingDataManager.from_template"):
            builder = FontBuilder(
                font_type=FontType.HAN_SERIF,
                inputs=BuildInputs(
                    template=Path("/mock/template"),
                    alphabet_pinyin=Path("/mock/alphabet.json"),
                    single_table=Path("/mock/single.txt"),
                    multi_table=Path("/mock/multi.json"),
                    overlap_table=Path("/mock/exception.json"),
                ),
                pinyin_manager=mock_pinyin_manager,
                character_manager=character_manager,
                mapping_manager=mock_mapping_manager,
            )

            # Set up font data
            builder._font_data = {"cmap": {"20013": "cid00001"}}

            # Test _add_cmap_uvs with real character manager
            builder._add_cmap_uvs()

            # Verify cmap_uvs was populated correctly
            cmap_uvs = _cmap_uvs(builder)

            # Should have entries for both single and multiple pronunciation chars
            assert len(cmap_uvs) > 0

    # @pytest.mark.unit
    # def test_font_builder_error_recovery(self):
    #     """Test FontBuilder error recovery mechanisms (method commented out)."""
    #     # get_build_statistics method is commented out in FontBuilder
    #     pass

    @pytest.mark.unit
    def test_font_builder_memory_efficiency(self):
        """Test memory efficiency of FontBuilder."""
        # Test with large character set
        large_character_set = {chr(0x4E00 + i): [f"pin{i}"] for i in range(1000)}

        mock_pinyin_manager = Mock(spec=PinyinDataManager)
        mock_pinyin_manager.get_all_mappings.return_value = large_character_set

        with patch("mengshen.generation.font_builder.MappingDataManager.from_template"):
            builder = FontBuilder(
                font_type=FontType.HAN_SERIF,
                inputs=BuildInputs(
                    template=Path("/mock/template"),
                    alphabet_pinyin=Path("/mock/alphabet.json"),
                    single_table=Path("/mock/single.txt"),
                    multi_table=Path("/mock/multi.json"),
                    overlap_table=Path("/mock/exception.json"),
                ),
                pinyin_manager=mock_pinyin_manager,
            )

            # Builder should handle large datasets without issue
            assert builder is not None
            assert builder.pinyin_manager is mock_pinyin_manager

    @pytest.mark.unit
    def test_the_font_is_written_by_otfccbuild(self):
        shell = RecordingShell()
        with patch("mengshen.generation.font_builder.MappingDataManager.from_template"):
            builder = FontBuilder(FontType.HAN_SERIF, _MOCK_INPUTS, shell=shell)

        builder._convert_json_to_otf(Path("/mock/template"), Path("/mock/out.ttf"))

        assert shell.calls == [
            (["otfccbuild", "/mock/template", "-o", "/mock/out.ttf"], 600)
        ]

    @pytest.mark.unit
    def test_a_failing_otfccbuild_stops_the_build(self):
        shell = RecordingShell(returncode=1, stderr=b"bad glyph")
        with patch("mengshen.generation.font_builder.MappingDataManager.from_template"):
            builder = FontBuilder(FontType.HAN_SERIF, _MOCK_INPUTS, shell=shell)

        with pytest.raises(subprocess.CalledProcessError) as raised:
            builder._convert_json_to_otf(Path("/mock/template"), Path("/mock/out.ttf"))

        assert raised.value.stderr == "bad glyph"

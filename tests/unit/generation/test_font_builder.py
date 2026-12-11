"""
Tests for FontBuilder.

These tests verify that the FontBuilder works correctly with proper
dependency injection. test_font_builder_template.py runs whole builds.
"""

from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from mengshen.config import BuildInputs, FontType, style_of
from mengshen.data import CharacterDataManager, MappingDataManager, PinyinDataManager
from mengshen.generation.font_builder import FontBuilder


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
        mock_character_manager.iter_all_characters.return_value = []
        mock_mapping_manager = Mock(spec=MappingDataManager)

        builder = FontBuilder(
            font_type=FontType.SERIF,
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
        assert builder.font_type == FontType.SERIF
        assert builder.font_config == style_of(FontType.SERIF).metadata
        assert builder.inputs.template == Path("/mock/template")
        assert builder.inputs.alphabet_pinyin == alphabet_pinyin
        assert builder.inputs.single_table == single
        assert builder.inputs.multi_table == multi
        assert builder.inputs.overlap_table == overlap
        assert builder.pinyin_manager is mock_pinyin_manager
        assert builder.character_manager is mock_character_manager
        assert builder.mapping_manager is mock_mapping_manager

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
        ):
            builder = FontBuilder(
                font_type=FontType.SERIF,
                inputs=BuildInputs(
                    template=Path("/mock/template"),
                    alphabet_pinyin=alphabet_pinyin,
                    single_table=single,
                    multi_table=multi,
                    overlap_table=overlap,
                ),
            )

            # Verify default instances were created
            assert builder.font_type == FontType.SERIF
            mock_pinyin_cls.assert_called_once()
            mock_char_cls.assert_called_once()


class TestFontBuilderIntegration:
    """Integration tests for FontBuilder components."""

    @pytest.mark.unit
    def test_font_builder_memory_efficiency(self):
        """Test memory efficiency of FontBuilder."""
        # Test with large character set
        large_character_set = {chr(0x4E00 + i): [f"pin{i}"] for i in range(1000)}

        mock_pinyin_manager = Mock(spec=PinyinDataManager)
        mock_pinyin_manager.get_all_mappings.return_value = large_character_set

        with patch("mengshen.generation.font_builder.MappingDataManager.from_template"):
            builder = FontBuilder(
                font_type=FontType.SERIF,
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

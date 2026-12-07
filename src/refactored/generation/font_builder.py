"""Main font builder with clean architecture and dependency injection."""

import subprocess
from collections.abc import Iterator
from datetime import UTC, datetime
from itertools import chain
from pathlib import Path
from typing import Any, Protocol, cast

import orjson

from ..config import (
    VERSION,
    FontMetadata,
    FontType,
    ProjectPaths,
)
from ..config.font_config import FontConfig
from ..data import CharacterDataManager, MappingDataManager, PinyinDataManager
from ..data.character_data import CharacterInfo

# Import comprehensive type definitions
from ..font_types import (  # StatsDict,
    CmapTable,
    FontData,
    GlyphData,
    NameTable,
)
from ..tables.font_metadata import name_table_for, raise_ascent_for_pinyin, stamp_head
from ..tables.glyf_table import build_glyf_table, check_glyph_limit
from ..tables.gsub_table_generator import GSUBTableGenerator
from ..tables.hanzi_variants import build_cmap_uvs, build_glyph_order
from ..utils.logging_config import get_logger
from ..utils.shell_utils import SecurityError, ShellExecutor
from .glyph_manager import GlyphManager

# Twice the default of ShellExecutor: otfccbuild writes the whole font.
OTFCCBUILD_TIMEOUT_SECONDS = 600


class ExternalToolInterface(Protocol):
    """Protocol for external tool execution (testing/mocking)."""

    def convert_json_to_otf(self, json_path: Path, output_path: Path) -> None:
        """Convert JSON font description to OTF font file."""


class FontBuilder:
    """Main font builder for pinyin-annotated Chinese fonts.

    FontBuilder coordinates the complete font generation process:
    - Font template processing (main + glyf)
    - Pinyin integration with hanzi characters
    - OpenType feature generation (IVS, GSUB)
    - Font assembly and output via otfccbuild
    """

    def __init__(
        self,
        font_type: FontType,
        template_main_path: Path,
        template_glyf_path: Path,
        alphabet_pinyin_path: Path,
        single_table_path: Path,
        multi_table_path: Path,
        overlap_table_path: Path,
        pinyin_manager: PinyinDataManager | None = None,
        character_manager: CharacterDataManager | None = None,
        mapping_manager: MappingDataManager | None = None,
        external_tool: ExternalToolInterface | None = None,
        paths: ProjectPaths | None = None,
        *,
        font_config: FontMetadata | None = None,
        name_table: NameTable | None = None,
    ):
        """Initialize FontBuilder with dependencies and file paths.

        Args:
            font_type: Type of font to generate (HAN_SERIF or HANDWRITTEN)
            template_main_path: Path to main font template JSON file
            template_glyf_path: Path to glyf template JSON file with contour data
            alphabet_pinyin_path: Path to pinyin alphabet glyph JSON file
            single_table_path: Path to the single substitution table (duoyinzi_single.txt)
            multi_table_path: Path to the multi substitution JSON (duoyinzi_multi.json)
            overlap_table_path: Path to the overlapping phrases JSON (duoyinzi_overlap.json)
            font_config: Optional FontMetadata overriding FontConfig presets
                (required for FontType.CUSTOM)
            name_table: Optional name table entries overriding the preset
                tables (required for FontType.CUSTOM)
        """
        self.font_type = font_type
        self.font_config = font_config or FontConfig.get_config(font_type)
        self.name_table = name_table
        self.paths = paths or ProjectPaths()

        # Template file paths
        self.template_main_path = template_main_path
        self.template_glyf_path = template_glyf_path
        self.alphabet_pinyin_path = alphabet_pinyin_path
        self.single_table_path = single_table_path
        self.multi_table_path = multi_table_path
        self.overlap_table_path = overlap_table_path

        # Data managers (dependency injection)
        self.pinyin_manager = pinyin_manager or PinyinDataManager()

        # Logging
        self.logger = get_logger("mengshen.font_builder")
        self.character_manager = character_manager or CharacterDataManager(
            self.pinyin_manager
        )
        self.mapping_manager = mapping_manager or MappingDataManager.from_template(
            self.template_main_path
        )

        # Font processing components
        self.glyph_manager = GlyphManager(
            font_type=font_type,
            font_config=self.font_config,
            character_manager=self.character_manager,
            mapping_manager=self.mapping_manager,
        )

        # External tool interface
        self.external_tool = external_tool

        # Font data with FontData typing
        self._font_data: FontData | None = None
        self._glyf_data: dict[str, GlyphData] | None = None

    def build(self, output_path: Path) -> None:
        """Build the complete font.

        Processing steps:
        1. Load font templates
        2. Initialize managers
        3. Add cmap_uvs table
        4. Add glyph_order table
        5. Add glyf table
        6. Add GSUB table
        7. Set font metadata
        8. Save and convert

        Args:
            output_path: Path where the final font file will be saved
        """
        try:
            self.logger.info("Starting font build for %s...", self.font_type.name)

            # Load font templates
            self.logger.info("Loading font templates...")
            self._load_templates()

            # Initialize managers
            self.logger.info("Initializing managers...")
            self._initialize_managers()

            # Build font components
            self.logger.info("Adding cmap_uvs table...")
            self._add_cmap_uvs()

            self.logger.info("Adding glyph_order table...")
            self._add_glyph_order()

            self.logger.info("Adding glyf table...")
            self._add_glyf()

            self.logger.info("Adding GSUB table...")
            self._add_gsub()

            self.logger.info("Setting font metadata...")
            self._set_metadata()

            # Save and convert
            self.logger.info("Saving and converting font...")
            temp_json_path = self.paths.get_temp_json_path("template_output.json")
            self._save_as_json(temp_json_path)
            self._convert_json_to_otf(temp_json_path, output_path)

            self.logger.info("Font build completed successfully: %s", output_path)

        except (OSError, ValueError, RuntimeError, KeyError, TypeError) as e:
            self.logger.error("Font build failed: %s", e)
            raise
        except Exception as e:
            self.logger.error("Unexpected font build error: %s", e)
            raise

    def _load_templates(self) -> None:
        """Load font template files (main + glyf data).

        Template structure:
        - Main template: Font metadata, metrics, cmap table, and basic structure
        - Glyf template: Actual glyph contour data (separated due to large size)
        """
        with open(self.template_main_path, "rb") as f:
            self._font_data = orjson.loads(f.read())

        with open(self.template_glyf_path, "rb") as f:
            self._glyf_data = orjson.loads(f.read())

    def _initialize_managers(self) -> None:
        """Hand the loaded templates and the pinyin letters to the glyph manager."""
        if self._font_data is None or self._glyf_data is None:
            raise ValueError("Font data not loaded")

        # Cast to proper types for the glyph manager
        font_glyf_table = cast(dict[str, GlyphData], self._font_data.get("glyf", {}))
        glyf_data_dict = self._glyf_data or {}

        self.glyph_manager.initialize(
            font_glyf_table,
            glyf_data_dict,
            self.alphabet_pinyin_path,
        )

    def _hanzi(self) -> Iterator[CharacterInfo]:
        """Every hanzi of the reading data: one reading first, then several."""
        return chain(
            self.character_manager.iter_single_pronunciation_characters(),
            self.character_manager.iter_multiple_pronunciation_characters(),
        )

    def _add_cmap_uvs(self) -> None:
        """Let a variation selector pick each variant glyph of a hanzi."""
        if self._font_data is None:
            raise ValueError("Font data not loaded")

        cmap_uvs = cast(CmapTable, self._font_data.setdefault("cmap_uvs", {}))
        cmap_uvs.update(build_cmap_uvs(self._hanzi(), self.mapping_manager))
        self.logger.debug("cmap_uvs entries: %d", len(cmap_uvs))

    def _add_glyph_order(self) -> None:
        """List the template glyphs, the hanzi variants and the pinyin letters."""
        if self._font_data is None:
            raise ValueError("Font data not loaded")

        glyph_order = build_glyph_order(
            template_order=cast(list[str], self._font_data.get("glyph_order", [])),
            characters=self._hanzi(),
            mapping=self.mapping_manager,
            pinyin_glyph_names=self.glyph_manager.get_pinyin_glyph_names(),
        )
        self._font_data["glyph_order"] = glyph_order
        self.logger.debug("glyph order entries: %d", len(glyph_order))

    def _add_glyf(self) -> None:
        """Generate the pinyin and hanzi glyphs and lay them over the template."""
        if self._font_data is None or self._glyf_data is None:
            raise ValueError("Font data not loaded")

        self.glyph_manager.generate_pinyin_glyphs()
        self.glyph_manager.generate_hanzi_glyphs()

        glyf = build_glyf_table(
            main_glyf=cast(dict[str, GlyphData], self._font_data.get("glyf", {})),
            template_glyf=self._glyf_data,
            generated=self.glyph_manager.get_all_glyphs(),
        )
        self._font_data["glyf"] = glyf
        check_glyph_limit(len(glyf))
        self.logger.debug("glyf num : %d", len(glyf))

    def _add_gsub(self) -> None:
        """Add GSUB table for calt(contextual substitution) to support duoyinzi."""

        # Create GSUB table generator with pattern files
        gsub_generator = GSUBTableGenerator(
            single_table_path=self.single_table_path,
            multi_table_path=self.multi_table_path,
            overlap_table_path=self.overlap_table_path,
            character_manager=self.character_manager,
            mapping_manager=self.mapping_manager,
        )

        # Generate and add GSUB table
        gsub_table = gsub_generator.generate_gsub_table()
        if self._font_data is not None:
            self._font_data["GSUB"] = gsub_table

        self.logger.info("GSUB table generation completed")

    def _set_metadata(self) -> None:
        """Stamp the build, name the font and make room for the pinyin."""
        if self._font_data is None:
            raise ValueError("Font data not loaded")

        built_at = datetime.now(UTC)
        stamp_head(cast(dict[str, Any], self._font_data["head"]), built_at)
        self._font_data["name"] = name_table_for(self.font_type, self.name_table)
        raise_ascent_for_pinyin(
            self._font_data, self.glyph_manager.get_pinyin_metrics().height
        )
        self.logger.info(
            "Font metadata set - Version: %s, Generated: %s",
            VERSION,
            built_at.astimezone().strftime("%Y-%m-%d %H:%M:%S"),
        )

    def _save_as_json(self, output_path: Path) -> None:
        """Save font data as JSON for otfccbuild."""
        with open(output_path, "wb") as f:
            f.write(orjson.dumps(self._font_data, option=orjson.OPT_INDENT_2))

    def _convert_json_to_otf(self, json_path: Path, output_path: Path) -> None:
        """Convert JSON font description to OTF using otfccbuild."""
        # Use external tool if provided (primarily for testing)
        if self.external_tool:
            self.external_tool.convert_json_to_otf(json_path, output_path)
            return

        # Execute otfccbuild directly
        self._execute_otfccbuild_command(json_path, output_path)

    def _execute_otfccbuild_command(self, json_path: Path, output_path: Path) -> None:
        """Execute otfccbuild command with proper security and error handling."""
        try:
            result = ShellExecutor().execute(
                ["otfccbuild", str(json_path), "-o", str(output_path)],
                timeout=OTFCCBUILD_TIMEOUT_SECONDS,
            )

            if result.returncode != 0:
                error_msg = (
                    result.stderr.decode("utf-8", "ignore")
                    if result.stderr
                    else "Unknown error"
                )
                self.logger.error("Error during otfccbuild: %s", error_msg)
                raise subprocess.CalledProcessError(
                    result.returncode, result.args, stderr=error_msg
                )

        except SecurityError as e:
            self.logger.error("Security error during otfccbuild: %s", e)
            raise
        except subprocess.TimeoutExpired as e:
            self.logger.error("otfccbuild timed out: %s", e)
            raise
        except FileNotFoundError:
            self.logger.error(
                "Error: otfccbuild command not found. Please ensure it's installed and in your PATH."
            )
            raise

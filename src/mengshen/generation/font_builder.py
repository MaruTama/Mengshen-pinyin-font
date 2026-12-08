"""Main font builder with clean architecture and dependency injection."""

import subprocess
from collections.abc import Iterator
from datetime import UTC, datetime
from itertools import chain
from pathlib import Path
from typing import Any, cast

from ..config import (
    VERSION,
    BuildInputs,
    FontMetadata,
    FontType,
)
from ..config.font_config import FontConfig
from ..data import (
    CharacterDataManager,
    MappingDataManager,
    PhraseTables,
    PinyinDataManager,
)
from ..data.character_data import CharacterInfo
from ..font_types import (  # StatsDict,
    CmapTable,
    FontData,
    NameTable,
)
from ..tables.font_metadata import name_table_for, raise_ascent_for_pinyin, stamp_head
from ..tables.glyf_table import check_glyph_limit, over_template
from ..tables.gsub_table_generator import GSUBTableGenerator
from ..tables.hanzi_variants import build_cmap_uvs, build_glyph_order
from ..utils.logging_config import get_logger
from ..utils.shell_utils import CommandFailedError, SecurityError, ShellExecutor
from .glyph_manager import GlyphManager
from .template_dir import TemplateDir, TemplateGlyphs, glyph_paths

# Twice the default of ShellExecutor: otfccbuild writes the whole font.
OTFCCBUILD_TIMEOUT_SECONDS = 600


class FontBuilder:
    """Main font builder for pinyin-annotated Chinese fonts.

    FontBuilder coordinates the complete font generation process:
    - Font template processing (the dumped base font, a TemplateDir)
    - Pinyin integration with hanzi characters
    - OpenType feature generation (IVS, GSUB)
    - Font assembly and output via otfccbuild
    """

    def __init__(
        self,
        font_type: FontType,
        inputs: BuildInputs,
        pinyin_manager: PinyinDataManager | None = None,
        character_manager: CharacterDataManager | None = None,
        mapping_manager: MappingDataManager | None = None,
        shell: ShellExecutor | None = None,
        *,
        font_config: FontMetadata | None = None,
        name_table: NameTable | None = None,
    ):
        """Initialize FontBuilder with dependencies and input files.

        Args:
            font_type: Type of font to generate (HAN_SERIF or HANDWRITTEN)
            inputs: The template and phrase tables the build reads
            font_config: Optional FontMetadata overriding FontConfig presets
                (required for FontType.CUSTOM)
            name_table: Optional name table entries overriding the preset
                tables (required for FontType.CUSTOM)
        """
        self.font_type = font_type
        self.font_config = font_config or FontConfig.get_config(font_type)
        self.name_table = name_table
        self.inputs = inputs

        self.pinyin_manager = pinyin_manager or PinyinDataManager()

        self.logger = get_logger("mengshen.font_builder")
        self.character_manager = character_manager or CharacterDataManager(
            self.pinyin_manager
        )
        self.template = TemplateDir(inputs.template)
        self.mapping_manager = mapping_manager or MappingDataManager.from_template(
            self.template.font_template
        )

        self.glyph_manager = GlyphManager(
            font_type=font_type,
            font_config=self.font_config,
            character_manager=self.character_manager,
            mapping_manager=self.mapping_manager,
        )

        self.shell = shell or ShellExecutor()

        self._font_data: FontData | None = None
        self._glyf_data: TemplateGlyphs | None = None

    def build(self, output_path: Path) -> None:
        """Build the complete font.

        One build at a time uses the template directory; another waits.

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

            with self.template.locked():
                self._build_in_template(output_path)

            self.logger.info("Font build completed successfully: %s", output_path)

        except (OSError, ValueError, RuntimeError, KeyError, TypeError) as e:
            self.logger.error("Font build failed: %s", e)
            raise
        except Exception as e:
            self.logger.error("Unexpected font build error: %s", e)
            raise

    def _build_in_template(self, output_path: Path) -> None:
        """The steps that read and write the template directory."""
        self.logger.info("Loading font templates...")
        self._load_templates()

        self.logger.info("Initializing managers...")
        self._initialize_managers()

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

        self.logger.info("Saving and converting font...")
        self.template.write_font(self._font_data or {})
        self._convert_json_to_otf(self.template.root, output_path)

    def _load_templates(self) -> None:
        """Read the dumped font. Its glyphs are read when they are asked for."""
        self._font_data = self.template.read_font()
        self._glyf_data = TemplateGlyphs(self.template, glyph_paths(self._font_data))

    def _initialize_managers(self) -> None:
        """Hand the template glyphs and the pinyin letters to the glyph manager."""
        if self._glyf_data is None:
            raise ValueError("Font data not loaded")

        self.glyph_manager.initialize(self._glyf_data, self.inputs.alphabet_pinyin)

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
        """Generate the pinyin and hanzi glyphs and write them into the template."""
        if self._font_data is None or self._glyf_data is None:
            raise ValueError("Font data not loaded")

        self.glyph_manager.generate_pinyin_glyphs()
        self.glyph_manager.generate_hanzi_glyphs()

        generated = over_template(self._glyf_data, self.glyph_manager.get_all_glyphs())
        base = glyph_paths(self._font_data)
        check_glyph_limit(len(base.keys() | generated.keys()))
        glyf = self.template.write_glyphs(base, generated)
        self._font_data["glyf"] = cast(Any, glyf)
        self.logger.debug("glyf num : %d", len(glyf))

    def _add_gsub(self) -> None:
        """Add GSUB table for calt(contextual substitution) to support duoyinzi."""

        gsub_generator = GSUBTableGenerator(
            tables=PhraseTables.load(
                self.inputs.single_table,
                self.inputs.multi_table,
                self.inputs.overlap_table,
            ),
            character_manager=self.character_manager,
            mapping_manager=self.mapping_manager,
        )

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

    def _convert_json_to_otf(self, source: Path, output_path: Path) -> None:
        """Write the font with otfccbuild from the template directory."""
        try:
            self.shell.run(
                ["otfccbuild", str(source), "-o", str(output_path)],
                timeout=OTFCCBUILD_TIMEOUT_SECONDS,
            )
        except CommandFailedError as e:
            self.logger.error("Error during otfccbuild: %s", e.stderr)
            raise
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

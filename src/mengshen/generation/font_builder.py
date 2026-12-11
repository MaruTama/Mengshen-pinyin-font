"""Main font builder with clean architecture and dependency injection."""

from datetime import UTC, datetime
from pathlib import Path

from ..config import (
    VERSION,
    BuildInputs,
    FontMetadata,
    FontType,
)
from ..config.styles import style_of
from ..data import (
    CharacterDataManager,
    MappingDataManager,
    PhraseTables,
    PinyinDataManager,
    hanzi_in_font,
)
from ..font_types import FontJson, GlyphData, NameTable
from ..tables.font_metadata import name_table_for, raise_ascent_for_pinyin, stamp_head
from ..tables.glyf_table import check_glyph_limit, over_template
from ..tables.gsub_table_generator import gsub_table
from ..tables.hanzi_variants import build_cmap_uvs, build_glyph_order
from ..utils.logging_config import get_logger
from ..utils.shell_utils import ShellExecutor
from .hanzi_glyphs import hanzi_glyphs, hanzi_metrics
from .pinyin_glyphs import compose_pinyin, load_alphabet
from .template_dir import TemplateDir, TemplateGlyphs, glyph_paths

# Twice the default of ShellExecutor: otfccbuild writes the whole font.
OTFCCBUILD_TIMEOUT_SECONDS = 600

# The size of a hanzi in the base font is read from this one; any would do.
SAMPLE_HANZI = "一"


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
            font_type: Type of font to generate (SERIF or HANDWRITTEN)
            inputs: The template and phrase tables the build reads
            font_config: Optional FontMetadata overriding the style's
                (required for FontType.CUSTOM)
            name_table: Optional name table entries overriding the preset
                tables (required for FontType.CUSTOM)
        """
        self.font_type = font_type
        self.font_config = font_config or style_of(font_type).metadata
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
        self.hanzi = hanzi_in_font(
            self.character_manager.iter_all_characters(), self.mapping_manager
        )

        self.shell = shell or ShellExecutor()

    def build(self, output_path: Path) -> None:
        """Build the font into `output_path`.

        One build at a time uses the template directory; another waits.
        """
        self.logger.info("Starting font build for %s...", self.font_type.name)
        with self.template.locked():
            self._build_in_template(output_path)
        self.logger.info("Font build completed successfully: %s", output_path)

    def _build_in_template(self, output_path: Path) -> None:
        """Read the dumped font, add the pinyin and write the font with otfccbuild."""
        font = self.template.read_font()
        template_glyphs = TemplateGlyphs(self.template, glyph_paths(font))
        alphabet = load_alphabet(self.inputs.alphabet_pinyin)

        sample = self.mapping_manager.convert_hanzi_to_cid(SAMPLE_HANZI)
        pinyin, metrics = compose_pinyin(
            alphabet,
            self.font_config,
            hanzi_metrics(template_glyphs.get(sample) if sample else None),
            {p for glyph in self.hanzi for p in glyph.pronunciations},
        )

        # A variation selector picks each variant glyph of a hanzi
        font.setdefault("cmap_uvs", {}).update(build_cmap_uvs(self.hanzi))
        font["glyph_order"] = build_glyph_order(
            font.get("glyph_order", []), self.hanzi, alphabet.keys()
        )
        self.logger.info("Adding glyf table...")
        generated = {
            **alphabet,
            **hanzi_glyphs(self.hanzi, template_glyphs, pinyin, metrics),
        }
        font["glyf"] = self._write_glyphs(font, template_glyphs, generated)

        self.logger.info("Adding GSUB table...")
        tables = PhraseTables.load(
            self.inputs.single_table, self.inputs.multi_table, self.inputs.overlap_table
        )
        font["GSUB"] = gsub_table(tables, self.hanzi, self.mapping_manager)

        self._set_metadata(font, metrics.height)

        self.logger.info("Saving and converting font...")
        self.template.write_font(font)
        self.shell.run(
            ["otfccbuild", str(self.template.root), "-o", str(output_path)],
            timeout=OTFCCBUILD_TIMEOUT_SECONDS,
        )

    def _write_glyphs(
        self,
        font: FontJson,
        template_glyphs: TemplateGlyphs,
        generated: dict[str, GlyphData],
    ) -> dict[str, str]:
        """Write the generated glyphs into the template; returns the new glyf."""
        stored = over_template(template_glyphs, generated)
        base = glyph_paths(font)
        check_glyph_limit(len(base.keys() | stored.keys()))
        glyf = self.template.write_glyphs(base, stored)
        self.logger.debug("glyf num : %d", len(glyf))
        return glyf

    def _set_metadata(self, font: FontJson, height_with_pinyin: float) -> None:
        """Stamp the build, name the font and make room for the pinyin."""
        built_at = datetime.now(UTC)
        stamp_head(font["head"], built_at)
        font["name"] = name_table_for(self.font_type, self.name_table)
        raise_ascent_for_pinyin(font, height_with_pinyin)
        self.logger.info(
            "Font metadata set - Version: %s, Generated: %s",
            VERSION,
            built_at.astimezone().strftime("%Y-%m-%d %H:%M:%S"),
        )

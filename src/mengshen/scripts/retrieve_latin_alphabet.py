import argparse
import logging
import tempfile
from pathlib import Path
from typing import cast

import orjson

from ..config.paths import DIR_TEMP
from ..config.styles import STYLE_NAMES, style_named
from ..font_types import GlyphData
from ..utils import bundled_glyphs
from ..utils.logging_config import setup_logging
from ..utils.pinyin_utils import PINYIN_TONE_TO_NUMERIC
from ..utils.shell_utils import ShellExecutor

logger = logging.getLogger(__name__)

FontTable = dict[str, GlyphData]


# Single-code-point pinyin letters, derived from the pinyin letter table
# (single source of truth). Letters without a precomposed code point
# (m̄ m̀ ê̄ ê̌) cannot be looked up via cmap; they only come from custom
# (composed) glyphs.
ALPHABET = [letter for letter in PINYIN_TONE_TO_NUMERIC if len(letter) == 1]

# ê-family letters with precomposed code points: used when the font has
# them, but not required (many latin subsets lack them).
OPTIONAL_ALPHABET = ("\u00ea", "\u1ebf", "\u1ec1")  # ê ế ề

# Letters a pinyin font must provide.
REQUIRED_ALPHABET = [c for c in ALPHABET if c not in OPTIONAL_ALPHABET]

UNICODE_ALPHABET = [ord(c) for c in ALPHABET]


class LatinAlphabetRetriever:
    """Retrieves Latin alphabet glyphs for pinyin display from fonts."""

    def __init__(self, shell_executor: ShellExecutor | None = None):
        self.shell = shell_executor or ShellExecutor()

    def read_tables(self, source_font_json: Path) -> tuple[dict[str, str], FontTable]:
        """Read the cmap and glyf tables of the font otfccdump dumped.

        A dump without them raises: an empty table would write an alphabet
        with no letters.
        """
        font = orjson.loads(source_font_json.read_bytes())
        return cast(dict[str, str], font["cmap"]), cast(FontTable, font["glyf"])

    def filter_alphabet_glyphs(
        self, cmap_table: dict[str, str], glyf_table: FontTable
    ) -> FontTable:
        """Filter alphabet glyphs for pinyin display."""
        result = {}

        for unicode_code in UNICODE_ALPHABET:
            unicode_str = str(unicode_code)
            if unicode_str in cmap_table:
                cid = cmap_table[unicode_str]
                if cid in glyf_table:
                    char = chr(unicode_code)
                    result[char] = glyf_table[cid]

        return result

    def add_bundled_glyphs(
        self, alphabet_glyphs: FontTable, source_font_name: str | Path
    ) -> FontTable:
        """Fill letters the font lacks from its bundled composed glyphs and
        apply the bundle's overrides (e.g. single-story a)."""
        merged = bundled_glyphs.merge_bundled_glyphs(
            alphabet_glyphs,
            bundled_glyphs.bundled_glyphs_for_font(source_font_name),
            bundled_glyphs.bundled_overrides_for_font(source_font_name),
        )
        return cast(FontTable, merged)

    def retrieve_alphabet(
        self, source_font_name: str | Path, output: Path
    ) -> FontTable:
        """Write the pinyin letters of the font to `output` and return them.

        otfccdump dumps the font into a temporary directory, which is removed.
        """
        with tempfile.TemporaryDirectory() as work:
            dump = Path(work) / "font.json"
            self.shell.run(
                ["otfccdump", "-o", str(dump), "--pretty", str(source_font_name)]
            )
            cmap_table, glyf_table = self.read_tables(dump)

        alphabet_glyphs = self.filter_alphabet_glyphs(cmap_table, glyf_table)
        alphabet_glyphs = self.add_bundled_glyphs(alphabet_glyphs, source_font_name)
        output.write_bytes(orjson.dumps(alphabet_glyphs, option=orjson.OPT_INDENT_2))
        return alphabet_glyphs


def parse_args(args: list[str] | None = None) -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Extract Latin alphabet glyphs for pinyin display"
    )
    parser.add_argument(
        "--style",
        required=True,
        choices=STYLE_NAMES,
        help="Font style to process.",
    )
    return parser.parse_args(args)


def retrieve_alphabet_main(args: list[str] | None = None) -> None:
    """Main function for alphabet retrieval."""
    setup_logging()

    options = parse_args(args)

    source_font = style_named(options.style).alphabet_font
    output = Path(DIR_TEMP) / f"alphabet_for_pinyin_{options.style}.json"

    alphabet = LatinAlphabetRetriever().retrieve_alphabet(source_font, output)

    logger.info(
        "Successfully extracted %d alphabet glyphs for %s style",
        len(alphabet),
        options.style,
    )
    logger.info("Latin alphabet extraction completed for %s style", options.style)


if __name__ == "__main__":
    retrieve_alphabet_main()

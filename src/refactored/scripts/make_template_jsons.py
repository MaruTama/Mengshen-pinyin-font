# !/usr/bin/env python

from __future__ import annotations

import argparse
import concurrent.futures
import os

from ..config.font_config import FontConfig, FontType
from ..config.paths import DIR_TEMP
from ..utils.logging_config import get_logger, setup_logging
from ..utils.shell_utils import ShellExecutor

TEMPLATE_TEMP_JSON = "template_temp.json"


class TemplateJsonMaker:
    """Converts OpenType fonts to JSON templates."""

    def __init__(self, shell_executor: ShellExecutor | None = None):
        self.shell = shell_executor or ShellExecutor()

    def convert_otf2json(self, source_font_name: str) -> None:
        """Convert OpenType font to JSON format."""
        template_temp_json_path = os.path.join(DIR_TEMP, TEMPLATE_TEMP_JSON)
        # Use --ugly for faster processing, prettify later only if needed
        cmd = ["otfccdump", "-o", template_temp_json_path, "--ugly", source_font_name]
        self.shell.execute(cmd)

    def make_new_glyf_table_json(self, style: str) -> None:
        """Extract glyf table to separate JSON file."""
        template_temp_json_path = os.path.join(DIR_TEMP, TEMPLATE_TEMP_JSON)
        template_glyf_json_path = os.path.join(DIR_TEMP, f"template_glyf_{style}.json")
        self._write_jq_output(".glyf", template_temp_json_path, template_glyf_json_path)

    def delete_glyf_table_on_main_json(self, style: str) -> None:
        """Create main template JSON with glyf contours removed."""
        template_temp_json_path = os.path.join(DIR_TEMP, TEMPLATE_TEMP_JSON)
        template_main_json_path = os.path.join(DIR_TEMP, f"template_main_{style}.json")
        self._write_jq_output(
            ".glyf |= map_values( (select(1).contours |= []) // .)",
            template_temp_json_path,
            template_main_json_path,
        )

    def _write_jq_output(
        self, jq_filter: str, temp_path: str, output_path: str
    ) -> None:
        """Run a jq filter on the dumped font and write what it prints."""
        result = self.shell.execute(["jq", jq_filter, temp_path])

        with open(output_path, "w", encoding="utf-8") as f:
            if isinstance(result.stdout, bytes):
                f.write(result.stdout.decode("utf-8"))
            else:
                f.write(result.stdout)

    def make_template(self, source_font_name: str, style: str) -> None:
        """Create template JSON files from font."""
        self.convert_otf2json(source_font_name)

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            glyf_future = executor.submit(self.make_new_glyf_table_json, style)
            main_future = executor.submit(self.delete_glyf_table_on_main_json, style)
            glyf_future.result()
            main_future.result()

        # Clean up temporary file
        template_temp_json_path = os.path.join(DIR_TEMP, TEMPLATE_TEMP_JSON)
        if os.path.exists(template_temp_json_path):
            os.remove(template_temp_json_path)


def parse_args(args: list[str] | None = None) -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Convert OpenType font (.otf/.ttf) to .json"
    )
    parser.add_argument(
        "--style",
        required=True,
        choices=["han_serif", "handwritten"],
        help="Font style to process.",
    )
    return parser.parse_args(args)


def make_template_main(args: list[str] | None = None) -> None:
    """Main function for template creation."""
    # Setup logging
    setup_logging(level="INFO", verbose=False, quiet=False)

    options = parse_args(args)

    # Get font config based on style
    if options.style == "han_serif":
        font_type = FontType.HAN_SERIF
    else:
        font_type = FontType.HANDWRITTEN

    # Get font path from configuration
    source_font = str(FontConfig.get_font_path(font_type))

    # Create template maker and process
    maker = TemplateJsonMaker()
    maker.make_template(source_font, options.style)

    logger = get_logger("mengshen.scripts.make_template")
    logger.info("Template JSON files created for %s style", options.style)


if __name__ == "__main__":
    make_template_main()

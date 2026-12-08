import argparse
import hashlib
import shutil
from pathlib import Path

import orjson

from ..config.font_config import FontConfig, FontType
from ..config.paths import DIR_TEMP
from ..generation.template_dir import TemplateDir
from ..utils.logging_config import get_logger, setup_logging
from ..utils.shell_utils import ShellExecutor

SOURCE = "source.json"


class TemplateJsonMaker:
    """Dumps a base font into the directory a build works in (TemplateDir)."""

    def __init__(self, shell_executor: ShellExecutor | None = None):
        self.shell = shell_executor or ShellExecutor()

    def make_template(self, source_font_name: str, directory: Path) -> bool:
        """Dump the font unless `directory` already holds a dump of it.

        A kept dump keeps what the last build left in it, so the next build
        writes only the glyphs that changed. Returns whether it dumped.
        """
        template = TemplateDir(directory)
        template.root.parent.mkdir(parents=True, exist_ok=True)
        with template.locked():
            source = orjson.dumps(self._source(source_font_name))
            record = template.root / SOURCE
            if record.exists() and record.read_bytes() == source:
                return False

            shutil.rmtree(template.root, ignore_errors=True)
            self.shell.run(
                [
                    "otfccdump",
                    "--format",
                    "v2",
                    "-o",
                    str(template.root),
                    source_font_name,
                ]
            )
            template.font_json.rename(template.font_template)
            record.write_bytes(source)
            return True

    def _source(self, source_font_name: str) -> dict[str, str]:
        """What a dump depends on: the font's bytes and the otfccdump that read them."""
        font = Path(source_font_name).read_bytes()
        version = self.shell.run(["otfccdump", "--version"]).stdout
        return {
            "blake2b": hashlib.blake2b(font, digest_size=16).hexdigest(),
            "otfccdump": bytes(version).decode("utf-8", "replace").strip(),
        }


def template_dir_for(style: str) -> Path:
    """Where the dump of a style's base font is kept."""
    return Path(DIR_TEMP) / f"template_{style}"


def parse_args(args: list[str] | None = None) -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Dump the base font (.otf/.ttf) of a style for the build"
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
    setup_logging(level="INFO", verbose=False, quiet=False)

    options = parse_args(args)

    if options.style == "han_serif":
        font_type = FontType.HAN_SERIF
    else:
        font_type = FontType.HANDWRITTEN

    source_font = str(FontConfig.get_font_path(font_type))
    directory = template_dir_for(options.style)

    dumped = TemplateJsonMaker().make_template(source_font, directory)

    logger = get_logger("mengshen.scripts.make_template")
    if dumped:
        logger.info("Dumped the %s base font to %s", options.style, directory)
    else:
        logger.info("%s already holds the %s base font", directory, options.style)


if __name__ == "__main__":
    make_template_main()

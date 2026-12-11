"""The mengshen-font command: build one style of the font."""

import argparse
import logging
import sys
from pathlib import Path

from ..config import (
    STYLE_NAMES,
    BuildInputs,
    FontType,
    ProjectPaths,
    style_named,
    style_of,
)
from ..generation.font_builder import FontBuilder
from ..utils.logging_config import setup_logging

logger = logging.getLogger(__name__)


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate Mengshen Pinyin Font with automatic pinyin annotations",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s -t serif     Generate serif style font
  %(prog)s -t handwritten   Generate handwritten style font
  %(prog)s --help           Show this help message
            """,
    )
    parser.add_argument(
        "-t",
        "--style",
        choices=STYLE_NAMES,
        default="serif",
        help="Font style to generate (default: serif)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output font file path (default: outputs/Mengshen-{type}.ttf)",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose output"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without actually generating font",
    )
    return parser


def build_inputs(font_type: FontType, paths: ProjectPaths) -> BuildInputs:
    """The files the build of a built-in style reads."""
    style = style_of(font_type).name
    return BuildInputs(
        template=paths.get_temp_json_path(f"template_{style}"),
        alphabet_pinyin=paths.get_temp_json_path(f"alphabet_for_pinyin_{style}.json"),
        single_table=paths.outputs_dir / "duoyinzi_single.txt",
        multi_table=paths.outputs_dir / "duoyinzi_multi.json",
        overlap_table=paths.outputs_dir / "duoyinzi_overlap.json",
    )


def _output_path(font_type: FontType, output: Path | None, paths: ProjectPaths) -> Path:
    return output or paths.get_output_path(style_of(font_type).output_file)


def generate_font(
    font_type: FontType,
    output_path: Path | None = None,
    paths: ProjectPaths | None = None,
) -> Path:
    """Build a built-in style and return the path of the font.

    The font goes to `output_path`, or to the style's file in outputs/.
    Raises FileNotFoundError when an input of the build is missing.
    """
    paths = paths or ProjectPaths()
    inputs = build_inputs(font_type, paths)
    output_path = _output_path(font_type, output_path, paths)

    missing_files = inputs.missing()
    if missing_files:
        raise FileNotFoundError(f"Missing required files: {missing_files}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    FontBuilder(font_type=font_type, inputs=inputs).build(output_path)
    return output_path


def _dry_run(font_type: FontType, output_path: Path, paths: ProjectPaths) -> None:
    missing_files = build_inputs(font_type, paths).missing()
    if missing_files:
        logger.warning("Dry run - Missing required files:")
        for missing_file in missing_files:
            logger.warning("  %s", missing_file)
    else:
        logger.info("Dry run mode - would generate font with these settings:")
        logger.info("  Type: %s", font_type.name)
        logger.info("  Output: %s", output_path)


def main(args: list[str] | None = None) -> int:
    """Run the command; returns its exit status."""
    options = _argument_parser().parse_args(args)
    setup_logging(verbose=options.verbose)

    try:
        paths = ProjectPaths()
        font_type = style_named(options.style).font_type
        output_path = _output_path(font_type, options.output, paths)

        if options.verbose:
            logger.info("Font type: %s", font_type.name)
            logger.info("Output path: %s", output_path)

        if options.dry_run:
            _dry_run(font_type, output_path, paths)
            return 0

        final_output_path = generate_font(font_type, output_path, paths)

        if options.verbose:
            logger.info("Verbose mode: Build completed successfully")
        logger.info("Font generation completed successfully: %s", final_output_path)
        return 0

    except KeyboardInterrupt:
        logger.warning("Operation cancelled by user")
        return 130
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as e:
        logger.error("Error: %s", e)
        logger.debug("Full traceback:", exc_info=True)
        return 1
    except Exception as e:
        logger.error("Unexpected error: %s", e)
        logger.debug("Full traceback:", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())

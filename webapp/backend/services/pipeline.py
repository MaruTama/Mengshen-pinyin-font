"""Wrappers around the existing font pipeline for webapp projects."""

import json
import logging
import re
import shutil
from collections.abc import Callable, Generator
from contextlib import contextmanager
from pathlib import Path
from typing import override

from mengshen.config.build_inputs import BuildInputs
from mengshen.config.font_config import (
    FontMetadata,
    FontType,
    HanziCanvas,
    PinyinCanvas,
)
from mengshen.data import PinyinDataManager
from mengshen.generation import font_builder
from mengshen.generation.font_builder import FontBuilder
from mengshen.generation.template_dir import TemplateDir
from mengshen.scripts.make_template_jsons import TemplateJsonMaker
from mengshen.scripts.retrieve_latin_alphabet import LatinAlphabetRetriever

from .. import settings
from ..schemas import Project

ProgressCallback = Callable[[str, float], None]

# Font-only alphabet extraction (before custom letters are merged in)
FONT_ALPHABET_FILENAME = "alphabet_for_pinyin_font.json"

# The dumped base font of a project, under its json directory
TEMPLATE_DIRNAME = "template"
# What prepare and build wrote before the template became a directory
FORMER_TEMPLATE_FILENAMES = (
    "template_main.json",
    "template_glyf.json",
    "template_output.json",
)

# Build progress mapped from FontBuilder's INFO log messages
_BUILD_STAGES = [
    ("Loading font templates", "load_templates", 0.05),
    ("Initializing managers", "init_managers", 0.15),
    ("Adding cmap_uvs table", "cmap_uvs", 0.25),
    ("Adding glyph_order table", "glyph_order", 0.30),
    ("Adding glyf table", "glyf", 0.35),
    ("Adding GSUB table", "gsub", 0.70),
    ("Setting font metadata", "metadata", 0.80),
    ("Saving and converting font", "otfccbuild", 0.85),
    ("Font build completed successfully", "done", 1.0),
]


def style_for(project: Project) -> str:
    return f"proj_{project.id}"


def font_metadata_from_project(project: Project) -> FontMetadata:
    canvas = project.canvas
    return FontMetadata(
        pinyin_canvas=PinyinCanvas(
            width=canvas.pinyin.width,
            height=canvas.pinyin.height,
            base_line=canvas.pinyin.base_line,
            tracking=canvas.pinyin.tracking,
        ),
        hanzi_canvas=HanziCanvas(
            width=canvas.hanzi.width,
            height=canvas.hanzi.height,
        ),
        is_avoid_overlapping_mode=canvas.is_avoid_overlapping_mode,
        x_scale_reduction_for_avoid_overlapping=(
            canvas.x_scale_reduction_for_avoid_overlapping
        ),
    )


def font_type_for(project: Project) -> FontType:
    if project.base_font and project.base_font.source.startswith("builtin:"):
        return FontType(project.base_font.source.split(":", 1)[1])
    return FontType.CUSTOM


def project_json_dir(project: Project) -> Path:
    return settings.PROJECTS_DIR / project.id / "json"


def _legacy_template_paths(project: Project) -> dict[str, Path]:
    """The per-style files in the shared tmp/json/ directory."""
    style = style_for(project)
    json_dir = settings.JSON_TEMP_DIR
    return {
        "template_main": json_dir / f"template_main_{style}.json",
        "alphabet_pinyin": json_dir / f"alphabet_for_pinyin_{style}.json",
    }


def template_paths_for(project: Project) -> dict[str, Path]:
    """Where the project's templates are.

    `template` is the dumped base font (a TemplateDir), which only prepare
    makes. `template_main` holds its cmap and `alphabet_pinyin` the pinyin
    letters; until the project has its own, they are the shared per-style files.
    """
    json_dir = project_json_dir(project)
    template = json_dir / TEMPLATE_DIRNAME
    paths = {
        "template_main": TemplateDir(template).font_template,
        "alphabet_pinyin": json_dir / "alphabet_for_pinyin.json",
    }
    legacy = _legacy_template_paths(project)
    return {"template": template} | {
        name: path if path.exists() or not legacy[name].exists() else legacy[name]
        for name, path in paths.items()
    }


def template_is_prepared(project: Project) -> bool:
    """Whether prepare's dump of the base font is on disk.

    False for a project prepared before the template became a directory:
    its record says done, and it has only the former files.
    """
    template = project_json_dir(project) / TEMPLATE_DIRNAME
    return TemplateDir(template).font_template.exists()


def output_path_for(project: Project) -> Path:
    filename = f"{sanitize_family_name(project.output.family_name)}.ttf"
    return settings.OUTPUTS_DIR / project.id / filename


class _ProgressLogHandler(logging.Handler):
    """Maps FontBuilder INFO messages to coarse progress fractions."""

    def __init__(self, on_progress: ProgressCallback):
        super().__init__(level=logging.INFO)
        self.on_progress = on_progress

    @override
    def emit(self, record: logging.LogRecord) -> None:
        message = record.getMessage()
        for prefix, stage, fraction in _BUILD_STAGES:
            if message.startswith(prefix):
                self.on_progress(stage, fraction)
                return


def write_merged_alphabet(project: Project) -> None:
    """Write alphabet_for_pinyin.json = font letters + custom letters.

    The font-only extraction is kept as alphabet_for_pinyin_font.json
    (created on first merge), so deleting a custom glyph removes it from
    the next merge. Custom glyphs only fill letters the font lacks and
    must come from the currently selected pinyin font.
    """
    from .custom_glyphs import active_custom_glyphs

    json_dir = project_json_dir(project)
    current = template_paths_for(project)["alphabet_pinyin"]
    pristine = json_dir / FONT_ALPHABET_FILENAME
    if not pristine.exists():
        if not current.exists():
            return  # not prepared yet
        json_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(current, pristine)

    alphabet = json.loads(pristine.read_text(encoding="utf-8"))
    for custom in active_custom_glyphs(project).values():
        if custom.letter not in alphabet:
            alphabet[custom.letter] = custom.glyph

    target = json_dir / "alphabet_for_pinyin.json"
    target.write_text(
        json.dumps(alphabet, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def run_prepare(project: Project, on_progress: ProgressCallback) -> dict[str, str]:
    """Extract alphabet glyphs and build template JSONs for the project.

    Returns the artifact paths (relative to the project root).
    """
    if project.base_font is None or project.pinyin_font is None:
        raise ValueError("Both base and pinyin fonts must be selected")

    settings.ensure_directories()

    # Everything goes under tmp/projects/<id>/json/ so a project is
    # self-contained (deleting it removes all its intermediates)
    json_dir = project_json_dir(project)
    json_dir.mkdir(parents=True, exist_ok=True)
    targets = {
        "template": json_dir / TEMPLATE_DIRNAME,
        "alphabet_pinyin": json_dir / "alphabet_for_pinyin.json",
    }

    on_progress("alphabet", 0.05)
    LatinAlphabetRetriever().retrieve_alphabet(
        project.pinyin_font.path, targets["alphabet_pinyin"]
    )

    # otfccdump of the base font dominates prepare time
    on_progress("otfccdump", 0.25)
    TemplateJsonMaker().make_template(project.base_font.path, targets["template"])

    on_progress("consolidate", 0.95)
    for name in FORMER_TEMPLATE_FILENAMES:
        (json_dir / name).unlink(missing_ok=True)

    # Fresh extraction: snapshot it as the font-only alphabet, then add
    # the project's custom (composed) letters
    (json_dir / FONT_ALPHABET_FILENAME).unlink(missing_ok=True)
    write_merged_alphabet(project)

    on_progress("done", 1.0)
    root = settings.PATHS.project_root
    return {name: str(path.relative_to(root)) for name, path in targets.items()}


def run_build(
    project: Project,
    on_progress: ProgressCallback,
    pinyin_manager: PinyinDataManager | None = None,
) -> Path:
    """Run the full font build for the project. Returns the output TTF path."""
    font_type = font_type_for(project)
    font_config = font_metadata_from_project(project)
    # Custom letters may have changed since prepare
    write_merged_alphabet(project)
    templates = template_paths_for(project)

    needed = (
        TemplateDir(templates["template"]).font_template,
        templates["alphabet_pinyin"],
    )
    missing = [str(p) for p in needed if not p.exists()]
    if missing:
        raise FileNotFoundError(
            f"Templates not prepared (run prepare first): {missing}"
        )

    name_table = None
    if font_type == FontType.CUSTOM:
        from .name_table_builder import build_name_table

        name_table = build_name_table(project)

    output_path = output_path_for(project)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    outputs_dir = settings.PATHS.outputs_dir
    builder = FontBuilder(
        font_type=font_type,
        inputs=BuildInputs(
            template=templates["template"],
            alphabet_pinyin=templates["alphabet_pinyin"],
            single_table=outputs_dir / "duoyinzi_single.txt",
            multi_table=outputs_dir / "duoyinzi_multi.json",
            overlap_table=outputs_dir / "duoyinzi_overlap.json",
        ),
        pinyin_manager=pinyin_manager,
        font_config=font_config,
        name_table=name_table,
    )

    with _build_progress(on_progress):
        builder.build(output_path)

    return output_path


@contextmanager
def _build_progress(on_progress: ProgressCallback) -> Generator[None]:
    """Report the stages FontBuilder logs at INFO while the block runs.

    A server that logs only warnings never makes those records, so the
    logger is opened to INFO for the block.
    """
    logger = logging.getLogger(font_builder.__name__)
    handler = _ProgressLogHandler(on_progress)
    level = logger.level
    logger.addHandler(handler)
    if not logger.isEnabledFor(logging.INFO):
        logger.setLevel(logging.INFO)
    try:
        yield
    finally:
        logger.setLevel(level)
        logger.removeHandler(handler)


def sanitize_family_name(name: str) -> str:
    """PostScript-safe family name for filenames and name table."""
    return re.sub(r"[^A-Za-z0-9-]", "", name.replace(" ", "-")) or "Mengshen-Custom"

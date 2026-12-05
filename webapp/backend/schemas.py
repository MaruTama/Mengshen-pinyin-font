"""Pydantic models for the webapp project state (persisted as tmp/ JSON)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

SCHEMA_VERSION = 1

Step = Literal["fonts", "license", "adjust", "glyphs", "duoyinzi", "readings", "build"]
FontRole = Literal["base", "pinyin"]
TaskKind = Literal["prepare", "build"]
TaskStatus = Literal["idle", "running", "done", "error"]


class PinyinCanvasModel(BaseModel):
    width: float
    height: float
    base_line: float
    tracking: float


class HanziCanvasModel(BaseModel):
    width: float = 1000.0
    height: float = 1000.0


class CanvasModel(BaseModel):
    pinyin: PinyinCanvasModel
    hanzi: HanziCanvasModel = HanziCanvasModel()
    is_avoid_overlapping_mode: bool = False
    x_scale_reduction_for_avoid_overlapping: float = 0.1


class FontRef(BaseModel):
    source: str  # "upload" | "builtin:han_serif" | "builtin:handwritten"
    path: str
    original_filename: str
    sha256: str
    family_name: str = ""
    units_per_em: int = 1000
    glyph_count: int = 0
    # False when the font lacks glyphs for some characters of its own
    # family name (e.g. lowercase-only pinyin subset fonts)
    name_renderable: bool = True


class LicenseEntry(BaseModel):
    name_id: int
    label: str = ""
    value: str


class LicenseInfo(BaseModel):
    entries: list[LicenseEntry] = Field(default_factory=list)
    acknowledged: bool = False
    acknowledged_at: str | None = None
    font_sha256: str | None = None


class ReadingOverride(BaseModel):
    mode: Literal["replace", "append"] = "replace"
    pronunciations: list[str]


class CustomGlyphRecipe(BaseModel):
    """How a missing pinyin letter is composed from existing glyphs."""

    base: str  # base letter, e.g. "ê" or "m" (font glyph or custom glyph)
    mark_source: str  # accented letter whose tone mark is reused, e.g. "ē"
    # Contour indices of mark_source forming the mark; None = auto-detect
    mark_contours: list[int] | None = None
    dx: float = 0.0
    dy: float = 0.0
    scale: float = Field(1.0, gt=0.0, le=4.0)
    flip_y: bool = False  # vertical mirror (e.g. caron -> circumflex)


class CustomGlyph(BaseModel):
    letter: str  # NFC pinyin letter, e.g. "ê̄"
    recipe: CustomGlyphRecipe
    # Pinyin font the outlines were taken from; a different font makes
    # the glyph stale (not used for build/preview)
    font_sha256: str
    # otfcc-format glyph: {"advanceWidth": n, "contours": [[{x, y, on}]]}
    glyph: dict[str, Any]


class GlyphOverrides(BaseModel):
    readings: dict[str, ReadingOverride] = Field(default_factory=dict)
    excluded_characters: list[str] = Field(default_factory=list)
    # Keyed by the letter's ASCII simplified name (e.g. "eh1" for ê̄)
    custom_glyphs: dict[str, CustomGlyph] = Field(default_factory=dict)


class OutputSettings(BaseModel):
    family_name: str = "Mengshen-Custom"
    style_name: str = "Regular"
    version: str = "1.0"


class TaskState(BaseModel):
    status: TaskStatus = "idle"
    stage: str | None = None
    progress: float = 0.0
    error: str | None = None
    started_at: str | None = None
    finished_at: str | None = None


class Project(BaseModel):
    schema_version: int = SCHEMA_VERSION
    id: str
    name: str
    created_at: str
    updated_at: str
    step: Step = "fonts"
    base_font: FontRef | None = None
    pinyin_font: FontRef | None = None
    license: dict[str, LicenseInfo] = Field(
        default_factory=lambda: {"base": LicenseInfo(), "pinyin": LicenseInfo()}
    )
    canvas: CanvasModel
    glyph_overrides: GlyphOverrides = Field(default_factory=GlyphOverrides)
    output: OutputSettings = Field(default_factory=OutputSettings)
    artifacts: dict[str, str] = Field(default_factory=dict)
    tasks: dict[str, TaskState] = Field(
        default_factory=lambda: {"prepare": TaskState(), "build": TaskState()}
    )


# ---- request/response payloads ----


class ProjectCreateRequest(BaseModel):
    name: str = "Untitled Font"


class ProjectPatchRequest(BaseModel):
    name: str | None = None
    step: Step | None = None
    canvas: CanvasModel | None = None
    output: OutputSettings | None = None


class BuiltinSelectRequest(BaseModel):
    style: Literal["han_serif", "handwritten"]


class LicenseAcknowledgeRequest(BaseModel):
    role: FontRole
    acknowledged: bool


class PreviewRequest(BaseModel):
    text: str = "你好中国装"
    canvas: CanvasModel | None = None


class PreviewItem(BaseModel):
    char: str
    pinyin: str
    svg: str


class PreviewResponse(BaseModel):
    items: list[PreviewItem]
    warnings: list[str] = Field(default_factory=list)


class PreviewDetailRequest(BaseModel):
    char: str
    canvas: CanvasModel | None = None


class OutlineGlyph(BaseModel):
    glyph: str
    path: str
    advance_width: float
    # Placement transform relative to the hanzi origin; identity for the
    # hanzi glyph itself, real 2x2 scale+translate for pinyin letters.
    a: float = 1.0
    d: float = 1.0
    x: float = 0.0
    y: float = 0.0
    label: str | None = None


class PreviewDetail(BaseModel):
    char: str
    pinyin: str
    hanzi: OutlineGlyph
    pinyin_glyphs: list[OutlineGlyph]
    upem: int
    hanzi_width: float
    hanzi_height: float
    total_height: float
    descent: float
    base_line: float
    pinyin_width: float
    pinyin_height: float
    tracking: float

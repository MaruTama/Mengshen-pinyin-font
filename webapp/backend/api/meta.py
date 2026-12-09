"""Health check and builtin font listing."""

from functools import lru_cache
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from fontTools.ttLib import TTFont

from mengshen.config.styles import STYLES, style_named

from .. import settings
from ..services.project_store import default_canvas


@lru_cache(maxsize=8)
def _family_info(path: str) -> tuple[str | None, bool]:
    """(family name, whether the font can render that whole name)."""
    from ..services.font_inspector import name_is_renderable

    font = TTFont(path, lazy=True)
    try:
        name = font["name"].getDebugName(1) or font["name"].getDebugName(4)
        renderable = bool(name) and name_is_renderable(font, name)
        return name, renderable
    finally:
        font.close()


router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/health")
def health() -> dict:
    missing = settings.missing_tools()
    return {
        "status": "ok" if not missing else "degraded",
        "missing_tools": missing,
    }


@router.get("/builtin-fonts")
def builtin_fonts() -> dict:
    fonts = {}
    for style in STYLES.values():
        base_family, base_renderable = _family_info(str(style.base_font))
        pinyin_family, pinyin_renderable = _family_info(str(style.alphabet_font))
        fonts[style.name] = {
            "style": style.name,
            "label": style.label,
            "base_path": str(style.base_font),
            "pinyin_path": str(style.alphabet_font),
            # Actual family names per role (the pinyin font is a
            # different typeface than the preset's base font)
            "base_family": base_family,
            "pinyin_family": pinyin_family,
            # Whether each font can render its own name (pinyin subsets
            # often cannot — uppercase/punctuation missing)
            "base_name_renderable": base_renderable,
            "pinyin_name_renderable": pinyin_renderable,
            "default_canvas": default_canvas(style.name).model_dump(),
        }
    return {"fonts": fonts}


@router.get("/builtin-fonts/{style}/{role}/file")
def builtin_font_file(style: str, role: Literal["base", "pinyin"]) -> FileResponse:
    """Serve a bundled font binary (for in-browser name preview)."""
    try:
        builtin = style_named(style)
    except ValueError:
        raise HTTPException(status_code=404, detail=f"Unknown style: {style}") from None
    path = builtin.base_font if role == "base" else builtin.alphabet_font
    if not path.exists():
        raise HTTPException(status_code=404, detail="Bundled font missing")
    return FileResponse(
        path,
        media_type="font/ttf",
        headers={"Cache-Control": "max-age=86400"},
    )

"""The glyf table of the built font: template glyphs plus the generated ones."""

from collections.abc import Mapping

from ..config import FontConstants
from ..font_types import GlyphData

PINYIN_LETTER_PREFIX = "py_alphabet"
NO_PINYIN_SUFFIX = ".ss00"


def check_glyph_limit(glyph_count: int) -> None:
    """Raise when the glyf table holds more glyphs than a font can."""
    if glyph_count > FontConstants.MAX_GLYPHS:
        raise Exception(
            "glyf table cannot contain more than "
            f"{FontConstants.MAX_GLYPHS} glyphs (got {glyph_count})."
        )


def build_glyf_table(
    main_glyf: Mapping[str, GlyphData],
    template_glyf: Mapping[str, GlyphData],
    generated: Mapping[str, GlyphData],
) -> dict[str, GlyphData]:
    """Lay the generated glyphs over the glyphs of the template font.

    `template_glyf` holds the outlines. `main_glyf` is the glyf table of the
    main template, whose outlines were emptied to keep that file small; it
    only supplies a glyph the outline file lacks.
    """
    glyf = dict(template_glyf)
    for name, glyph in main_glyf.items():
        glyf.setdefault(name, glyph)

    letters = {n: g for n, g in generated.items() if _is_pinyin_letter(n)}
    glyf.update(letters)
    for name, glyph in generated.items():
        if name not in letters:
            glyf[name] = _over_template(name, glyph, template_glyf)
    return glyf


def _is_pinyin_letter(glyph_name: str) -> bool:
    return glyph_name.startswith(PINYIN_LETTER_PREFIX)


def _over_template(
    name: str, generated: GlyphData, template_glyf: Mapping[str, GlyphData]
) -> GlyphData:
    """The glyph to store under `name`, given the template glyph it derives from."""
    template = template_glyf.get(name.split(".")[0])
    if template is None:
        return generated
    if _has(template, "contours") and not (
        _has(generated, "contours") or _has(generated, "references")
    ):
        return template.copy()
    if name.endswith(NO_PINYIN_SUFFIX):
        # The hanzi without pinyin: the template outline, the generated metrics.
        metrics = {k: v for k, v in generated.items() if k != "contours"}
        return {**template, **metrics}
    return generated


def _has(glyph: GlyphData, key: str) -> bool:
    """True when `glyph[key]` is a non-empty list."""
    value = glyph.get(key)
    return isinstance(value, list) and len(value) > 0

"""The glyphs a build adds to the glyf table of the template font."""

from collections.abc import Mapping

from ..config import FontConstants
from ..font_types import GlyphData
from ..variant_glyphs import no_pinyin_glyph

PINYIN_LETTER_PREFIX = "py_alphabet"


def check_glyph_limit(glyph_count: int) -> None:
    """Raise when the glyf table holds more glyphs than a font can."""
    if glyph_count > FontConstants.MAX_GLYPHS:
        raise Exception(
            "glyf table cannot contain more than "
            f"{FontConstants.MAX_GLYPHS} glyphs (got {glyph_count})."
        )


def over_template(
    template_glyf: Mapping[str, GlyphData], generated: Mapping[str, GlyphData]
) -> dict[str, GlyphData]:
    """Each generated glyph as the font stores it.

    A pinyin letter is stored as generated. Any other glyph is laid over the
    template glyph it derives from.
    """
    return {
        name: glyph
        if _is_pinyin_letter(name)
        else _glyph_over_template(name, glyph, template_glyf)
        for name, glyph in generated.items()
    }


def _is_pinyin_letter(glyph_name: str) -> bool:
    return glyph_name.startswith(PINYIN_LETTER_PREFIX)


def _glyph_over_template(
    name: str, generated: GlyphData, template_glyf: Mapping[str, GlyphData]
) -> GlyphData:
    """The glyph to store under `name`, given the template glyph it derives from."""
    base = name.split(".")[0]
    template = template_glyf.get(base)
    if template is None:
        return generated
    if _has(template, "contours") and not (
        _has(generated, "contours") or _has(generated, "references")
    ):
        return template.copy()
    if name == no_pinyin_glyph(base):
        # The hanzi without pinyin: the template outline, the generated metrics.
        metrics = {k: v for k, v in generated.items() if k != "contours"}
        return {**template, **metrics}
    return generated


def _has(glyph: GlyphData, key: str) -> bool:
    """True when `glyph[key]` is a non-empty list."""
    value = glyph.get(key)
    return isinstance(value, list) and len(value) > 0

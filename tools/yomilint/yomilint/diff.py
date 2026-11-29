"""What changed between two builds of a font.

Not a check: it reports. For two fonts read with the same spec it tells the
characters whose default reading changed, the phrases that now read
otherwise, and the glyphs that came or went.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .checks import Context
from .font import FontUnderTest
from .runner import build_context
from .spec import load_spec

# What the glyphs of a text show, one reading (None: none) per glyph.
Readings = Tuple[Optional[str], ...]


@dataclass(frozen=True)
class ReadingChange:
    """A character that shows another reading when set alone."""

    char: str
    old: Readings
    new: Readings


@dataclass(frozen=True)
class PhraseChange:
    """A phrase that shapes to other readings. `old` and `new` are None when
    the font lacks a character of the phrase. `kind` tells whether the
    phrase met its expected readings before and after."""

    text: str
    expected: List[str]
    old: Optional[Readings]
    new: Optional[Readings]
    kind: str


@dataclass
class GlyphChange:
    old_count: int
    new_count: int
    added: List[str]
    removed: List[str]
    # GSUB lookups; None for a font without GSUB.
    old_lookups: Optional[int]
    new_lookups: Optional[int]

    def has_changes(self) -> bool:
        return bool(self.added or self.removed or self.old_lookups != self.new_lookups)


@dataclass
class FontDiff:
    added_chars: List[str]
    removed_chars: List[str]
    changed_readings: List[ReadingChange]
    phrases: List[PhraseChange]
    glyphs: GlyphChange = field(
        default_factory=lambda: GlyphChange(0, 0, [], [], None, None)
    )

    def has_changes(self) -> bool:
        return bool(
            self.added_chars
            or self.removed_chars
            or self.changed_readings
            or self.phrases
            or self.glyphs.has_changes()
        )


def _lookup_count(font: FontUnderTest) -> Optional[int]:
    if "GSUB" not in font.tt:
        return None
    lookups = font.tt["GSUB"].table.LookupList
    return len(lookups.Lookup) if lookups else 0


def _alone(context: Context, char: str, memo: Dict[str, Optional[str]]) -> Readings:
    """The readings `char` shows set by itself, as the shaper gives them."""
    glyphs = context.font.shape(char)
    for glyph in glyphs:
        if glyph not in memo:
            memo[glyph] = context.reading(glyph)
    return tuple(memo[glyph] for glyph in glyphs)


def _in_phrase(context: Context, text: str) -> Optional[Readings]:
    if any(context.font.glyph_for(char) is None for char in text):
        return None
    return tuple(context.reading(glyph) for glyph in context.font.shape(text))


def _kind(expected: List[str], old: Optional[Readings], new: Optional[Readings]):
    before = old is not None and list(old) == expected
    after = new is not None and list(new) == expected
    return f"{'pass' if before else 'fail'}->{'pass' if after else 'fail'}"


def _readings(old: Context, new: Context) -> List[ReadingChange]:
    common = sorted(set(old.font.cmap) & set(new.font.cmap))
    old_memo: Dict[str, Optional[str]] = {}
    new_memo: Dict[str, Optional[str]] = {}
    changed = []
    for code in common:
        char = chr(code)
        before = _alone(old, char, old_memo)
        after = _alone(new, char, new_memo)
        if before != after:
            changed.append(ReadingChange(char, before, after))
    return changed


def _phrases(old: Context, new: Context) -> List[PhraseChange]:
    changed = []
    for item in new.phrases:
        expected = [new.profile.normalize(r) for r in item.readings]
        before = _in_phrase(old, item.text)
        after = _in_phrase(new, item.text)
        if before != after:
            changed.append(
                PhraseChange(
                    item.text, expected, before, after, _kind(expected, before, after)
                )
            )
    return changed


def _glyphs(old: Context, new: Context) -> GlyphChange:
    before, after = old.font.glyph_order, new.font.glyph_order
    in_before, in_after = set(before), set(after)
    return GlyphChange(
        len(before),
        len(after),
        [name for name in after if name not in in_before],
        [name for name in before if name not in in_after],
        _lookup_count(old.font),
        _lookup_count(new.font),
    )


def compare(old: Context, new: Context) -> FontDiff:
    return FontDiff(
        added_chars=[chr(c) for c in sorted(set(new.font.cmap) - set(old.font.cmap))],
        removed_chars=[chr(c) for c in sorted(set(old.font.cmap) - set(new.font.cmap))],
        changed_readings=_readings(old, new),
        phrases=_phrases(old, new),
        glyphs=_glyphs(old, new),
    )


def compare_fonts(old_path: Path, new_path: Path, spec_path: Path) -> FontDiff:
    """Reads both fonts with one spec and compares them."""
    spec = load_spec(Path(spec_path))
    return compare(
        build_context(Path(old_path), spec), build_context(Path(new_path), spec)
    )

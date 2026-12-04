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

    def lookups_changed(self) -> bool:
        return self.old_lookups != self.new_lookups

    def has_changes(self) -> bool:
        return bool(self.added or self.removed or self.lookups_changed())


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


class _Reader:
    """What a font shows for a text. A glyph is resolved once."""

    def __init__(self, context: Context) -> None:
        self.context = context
        self._memo: Dict[str, Optional[str]] = {}

    def _shown(self, text: str) -> Readings:
        glyphs = self.context.font.shape(text)
        for glyph in glyphs:
            if glyph not in self._memo:
                self._memo[glyph] = self.context.reading(glyph)
        return tuple(self._memo[glyph] for glyph in glyphs)

    def alone(self, char: str) -> Readings:
        """The readings `char` shows set by itself, as the shaper gives them."""
        return self._shown(char)

    def phrase(self, text: str) -> Optional[Readings]:
        if any(self.context.font.glyph_for(char) is None for char in text):
            return None
        return self._shown(text)


def _kind(expected: List[str], old: Optional[Readings], new: Optional[Readings]) -> str:
    before = old is not None and list(old) == expected
    after = new is not None and list(new) == expected
    return f"{'pass' if before else 'fail'}->{'pass' if after else 'fail'}"


def _readings(old: _Reader, new: _Reader) -> List[ReadingChange]:
    common = sorted(set(old.context.font.cmap) & set(new.context.font.cmap))
    changed = []
    for code in common:
        char = chr(code)
        before, after = old.alone(char), new.alone(char)
        if before != after:
            changed.append(ReadingChange(char, before, after))
    return changed


def _phrases(old: _Reader, new: _Reader) -> List[PhraseChange]:
    changed = []
    for item in new.context.phrases:
        expected = [new.context.profile.normalize(r) for r in item.readings]
        before, after = old.phrase(item.text), new.phrase(item.text)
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
    before, after = _Reader(old), _Reader(new)
    return FontDiff(
        added_chars=[chr(c) for c in sorted(set(new.font.cmap) - set(old.font.cmap))],
        removed_chars=[chr(c) for c in sorted(set(old.font.cmap) - set(new.font.cmap))],
        changed_readings=_readings(before, after),
        phrases=_phrases(before, after),
        glyphs=_glyphs(old, new),
    )


def compare_fonts(old_path: Path, new_path: Path, spec_path: Path) -> FontDiff:
    """Reads both fonts with one spec and compares them."""
    spec = load_spec(Path(spec_path))
    return compare(
        build_context(Path(old_path), spec), build_context(Path(new_path), spec)
    )

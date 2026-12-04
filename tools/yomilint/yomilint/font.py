"""The font under test: what it maps, what it shapes to, what a glyph is
made of. Everything the checks know about the font comes through here."""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

# Composite glyphs nest a few levels; deeper than this is a reference cycle.
MAX_COMPONENT_DEPTH = 16

Matrix = Tuple[float, float, float, float]
IDENTITY: Matrix = (1.0, 0.0, 0.0, 1.0)
# xMin, yMin, xMax, yMax
Box = Tuple[float, float, float, float]
# Tells whether a glyph is drawn as one part, however it is made.
Stop = Callable[[str], bool]


@dataclass(frozen=True)
class _Header:
    """The first ten bytes of a glyph of `glyf`."""

    numberOfContours: int
    xMin: int
    yMin: int
    xMax: int
    yMax: int

    def isComposite(self) -> bool:
        return self.numberOfContours < 0


@dataclass(frozen=True)
class Placed:
    """A glyph HarfBuzz gives, with where it goes: how far it advances and
    how far it is moved from the pen position, in font units."""

    glyph: str
    x_advance: int
    x_offset: int
    y_offset: int


@dataclass(frozen=True)
class Part:
    """A simple glyph a composite draws, where it is drawn, and the box it
    covers there. `x` and `y` are where its origin lands (for a letter, the
    baseline); `scale` is the size it is drawn at relative to its own design:
    the smaller of its horizontal and vertical factors, so a letter squeezed
    in one direction only counts as squeezed."""

    glyph: str
    x: float
    y: float
    box: Box
    scale: float = 1.0


def union(boxes: Sequence[Box]) -> Optional[Box]:
    """The box around `boxes`, or None when there is none."""
    if not boxes:
        return None
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


class CircularReference(ValueError):
    """A composite glyph refers to itself through its components."""


class UnreliableShaper(RuntimeError):
    """This HarfBuzz does not shape this font the same way every time."""


# HarfBuzz 12.3.0 to 14.5.0 take glyph n for glyph n + 32768 in a cache of
# their contextual lookups: a font with more glyphs than this shapes a text
# differently by what was shaped before it (in Mengshen-Handwritten 儿 is
# glyph 13929 and 萝 is 46697: after 萝, 差点儿 loses its rule). 12.2.0 and
# earlier and 14.6.0 and later shape it the same every time.
SHAPER_CACHE_GLYPHS = 32768
UNRELIABLE_FROM, RELIABLE_FROM = (12, 3, 0), (14, 6, 0)


def shaper_is_reliable(version: str, glyph_count: int) -> bool:
    """Whether HarfBuzz `version` can be trusted with a font of
    `glyph_count` glyphs. A version that cannot be read is trusted."""
    if glyph_count <= SHAPER_CACHE_GLYPHS:
        return True
    try:
        number = tuple(int(part) for part in version.split(".")[:3])
    except ValueError:
        return True
    return not UNRELIABLE_FROM <= number < RELIABLE_FROM


class FontUnderTest:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        # Not lazy=False: that decodes every outline, which for a font of
        # tens of thousands of characters is most of the running time.
        self.tt = TTFont(str(self.path))
        self.glyph_order: List[str] = self.tt.getGlyphOrder()
        self.cmap: Dict[int, str] = dict(self.tt.getBestCmap() or {})
        # A glyph may be mapped from several characters: a font maps both
        # KANGXI RADICAL ONE and 一 to one glyph.
        self.chars_of: Dict[str, List[str]] = {}
        for code in sorted(self.cmap):
            self.chars_of.setdefault(self.cmap[code], []).append(chr(code))
        if not shaper_is_reliable(hb.version_string(), len(self.glyph_order)):
            raise UnreliableShaper(
                f"HarfBuzz {hb.version_string()} gives wrong glyphs for a font "
                f"of more than {SHAPER_CACHE_GLYPHS} glyphs ({self.path.name} "
                f"has {len(self.glyph_order)}): install uharfbuzz 0.56.3 "
                "or later (HarfBuzz 14.6)"
            )
        self._hb_font = hb.Font(hb.Face(self.path.read_bytes()))
        self._parts: Dict[Tuple[str, Optional[Stop]], List[Part]] = {}
        self._glyph_set: Any = None

    # ---- mapping -------------------------------------------------------

    def glyph_for(self, char: str) -> Optional[str]:
        return self.cmap.get(ord(char))

    def variation_sequences(self) -> Dict[Tuple[str, int], str]:
        """(character, selector) -> glyph, from the cmap format 14 subtable."""
        sequences: Dict[Tuple[str, int], str] = {}
        for table in self.tt["cmap"].tables:
            if table.format != 14:
                continue
            for selector, mappings in table.uvsDict.items():
                for code, glyph in mappings:
                    # None means "the default glyph of the character".
                    name = glyph if glyph is not None else self.cmap.get(code)
                    if name is not None:
                        sequences[(chr(code), selector)] = name
        return sequences

    def alternates(self) -> Dict[str, List[str]]:
        """Glyph -> the glyphs the `aalt` feature offers in its place."""
        if "GSUB" not in self.tt:
            return {}
        gsub = self.tt["GSUB"].table
        if not gsub.FeatureList or not gsub.LookupList:
            return {}
        lookups = {
            index
            for record in gsub.FeatureList.FeatureRecord
            if record.FeatureTag == "aalt"
            for index in record.Feature.LookupListIndex
        }
        offered: Dict[str, List[str]] = {}
        for index in sorted(lookups):
            for subtable in gsub.LookupList.Lookup[index].SubTable:
                if subtable.LookupType == 7:  # extension
                    subtable = subtable.ExtSubTable
                if subtable.LookupType == 1:  # single
                    for glyph, other in subtable.mapping.items():
                        offered.setdefault(glyph, []).append(other)
                elif subtable.LookupType == 3:  # alternate
                    for glyph, others in subtable.alternates.items():
                        offered.setdefault(glyph, []).extend(others)
        return offered

    # ---- metrics -------------------------------------------------------

    def advance(self, glyph: str) -> int:
        return int(self.tt["hmtx"][glyph][0])

    def extents(self) -> Dict[str, Tuple[float, float]]:
        """Glyph -> (lowest y, highest y) of every glyph the cmap maps that
        draws something, from the bounding box in `glyf`. Empty without a
        `glyf` table."""
        if "glyf" not in self.tt:
            return {}
        found: Dict[str, Tuple[float, float]] = {}
        for name in dict.fromkeys(self.cmap.values()):
            glyph = self._outline(name)
            if glyph.numberOfContours != 0:
                found[name] = (glyph.yMin, glyph.yMax)
        return found

    def units_per_em(self) -> int:
        return int(self.tt["head"].unitsPerEm)  # ty: ignore[missing-attribute]

    def line_pitch(self) -> Optional[int]:
        """The distance between two lines of text set with the font's own
        spacing: hhea ascender, descender and lineGap. None without hhea."""
        if "hhea" not in self.tt:
            return None
        hhea = self.tt["hhea"]
        line_gap: int = hhea.lineGap  # ty: ignore[missing-attribute]
        return int(hhea.ascent - hhea.descent + line_gap)

    def window(self) -> Optional[Tuple[int, int]]:
        """The lowest and highest y Windows draws: outside usWinDescent and
        usWinAscent a glyph is cut off. None without an OS/2 table."""
        if "OS/2" not in self.tt:
            return None
        os2 = self.tt["OS/2"]
        descent: int = os2.usWinDescent  # ty: ignore[missing-attribute]
        ascent: int = os2.usWinAscent  # ty: ignore[missing-attribute]
        return -descent, ascent

    # ---- shaping -------------------------------------------------------

    def shape(self, text: str) -> List[str]:
        """The glyphs HarfBuzz gives for `text`, with its default features."""
        return [placed.glyph for placed in self.shape_placed(text)]

    def shape_placed(self, text: str) -> List[Placed]:
        """The glyphs of `shape`, each with its advance and offsets."""
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self._hb_font, buffer)
        return [
            Placed(
                self.glyph_order[info.codepoint],
                position.x_advance,
                position.x_offset,
                position.y_offset,
            )
            for info, position in zip(buffer.glyph_infos, buffer.glyph_positions)
        ]

    # ---- drawing -------------------------------------------------------

    def glyph_path(self, name: str) -> Optional[str]:
        """The outline of glyph `name` as the `d` of an SVG path, y up, as
        the font has it; "" for a glyph that draws nothing. None when it
        cannot be drawn (no such glyph, or an outline that cannot be read).
        Only this glyph is decoded."""
        try:
            if self._glyph_set is None:
                self._glyph_set = self.tt.getGlyphSet()
            pen = SVGPathPen(self._glyph_set)
            self._glyph_set[name].draw(pen)
            return str(pen.getCommands())
        except Exception:  # an outline that cannot be read is not drawn
            return None

    def vertical_extent(self) -> Tuple[int, int]:
        """The lowest and highest y any glyph reaches, by `head`; the em
        box when the font does not say."""
        head = self.tt["head"] if "head" in self.tt else None
        low = int(getattr(head, "yMin", 0))
        high = int(getattr(head, "yMax", 0))
        if high <= low:
            return 0, self.units_per_em()
        return low, high

    # ---- glyph structure -----------------------------------------------

    def parts(self, glyph: str, stop: Optional[Stop] = None) -> List[Part]:
        """The simple glyphs `glyph` draws, composites followed to the end.
        A glyph for which `stop` is true is not followed: it is one part,
        its box the one around what it draws (a letter made of a body and a
        mark is one part). A font without a `glyf` table has no composites:
        the glyph itself."""
        key = (glyph, stop)
        if key not in self._parts:
            if "glyf" not in self.tt:
                self._parts[key] = [Part(glyph, 0.0, 0.0, (0.0, 0.0, 0.0, 0.0))]
            else:
                found: List[Part] = []
                self._collect(glyph, IDENTITY, (0.0, 0.0), 0, found, stop)
                self._parts[key] = found
        return self._parts[key]

    def _outline(self, name: str):
        """The glyph `name` of `glyf`. Of a simple glyph not decoded yet only
        the header (contour count and bounding box) is read: its points are
        not needed here, and decoding them is slow."""
        table = self.tt["glyf"]
        data = getattr(table.glyphs.get(name), "data", None)
        # No bytes is an empty glyph; fewer than a header is a broken one.
        # fontTools tells them apart.
        if data is None or len(data) < 10:
            return table[name]
        header = _Header(*struct.unpack(">5h", data[:10]))
        return table[name] if header.isComposite() else header

    def _collect(
        self,
        name: str,
        matrix: Matrix,
        offset: Tuple[float, float],
        depth: int,
        found: List[Part],
        stop: Optional[Stop] = None,
    ) -> None:
        if depth > MAX_COMPONENT_DEPTH:
            raise CircularReference(name)
        glyph = self._outline(name)
        a, b, c, d = matrix
        if stop is not None and glyph.isComposite() and stop(name):
            inner: List[Part] = []
            self._collect(name, matrix, offset, depth, inner)
            box = union([part.box for part in inner])
            if box is not None:
                scale = min(math.hypot(a, b), math.hypot(c, d))
                found.append(Part(name, offset[0], offset[1], box, scale))
            return
        if not glyph.isComposite():
            if glyph.numberOfContours > 0:
                corners = [
                    (offset[0] + a * x + c * y, offset[1] + b * x + d * y)
                    for x in (glyph.xMin, glyph.xMax)
                    for y in (glyph.yMin, glyph.yMax)
                ]
                box = (
                    min(x for x, _ in corners),
                    min(y for _, y in corners),
                    max(x for x, _ in corners),
                    max(y for _, y in corners),
                )
                scale = min(math.hypot(a, b), math.hypot(c, d))
                found.append(Part(name, offset[0], offset[1], box, scale))
            return
        for component in glyph.components:
            # An anchored component has no offset of its own.
            x = float(getattr(component, "x", 0))
            y = float(getattr(component, "y", 0))
            child_offset = (offset[0] + a * x + c * y, offset[1] + b * x + d * y)
            child_matrix = matrix
            if hasattr(component, "transform"):
                (ta, tb), (tc, td) = component.transform
                child_matrix = (
                    a * ta + c * tb,
                    b * ta + d * tb,
                    a * tc + c * td,
                    b * tc + d * td,
                )
            self._collect(
                component.glyphName,
                child_matrix,
                child_offset,
                depth + 1,
                found,
                stop,
            )

    def circular_glyphs(self) -> List[str]:
        """One glyph of each loop of composite glyphs that refer to each
        other, in glyph order."""
        if "glyf" not in self.tt:
            return []
        done: Dict[str, bool] = {}  # name -> finished (False: on the path)
        loops: List[str] = []
        for start in self.glyph_order:
            if start in done:
                continue
            # (glyph, its components still to visit), without recursion: a
            # loop must not become a stack overflow here either.
            path = [(start, self._components(start))]
            done[start] = False
            while path:
                name, remaining = path[-1]
                if not remaining:
                    done[name] = True
                    path.pop()
                    continue
                child = remaining.pop()
                if child not in done:
                    done[child] = False
                    path.append((child, self._components(child)))
                elif done[child] is False:
                    loops.append(child)
        return list(dict.fromkeys(loops))

    def _components(self, name: str) -> List[str]:
        glyph = self._outline(name)
        if not glyph.isComposite():
            return []
        return [component.glyphName for component in glyph.components]

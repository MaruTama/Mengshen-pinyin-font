"""Font-specific type definitions for the Mengshen font project."""

from collections.abc import Mapping
from typing import Literal, TypedDict

from .config.font_name_tables import FontNameEntry

# More precise font JSON structure types
GlyphInstruction = dict[str, str | int | float]
GlyphData = dict[str, str | int | float | list[GlyphInstruction]]


# Character mappings
CmapTable = dict[str, str]  # Unicode -> CID mapping
PinyinMappings = Mapping[str, list[str]]  # Character -> Pinyin list (read-only)


# Pattern data structures for GSUB generation
class SingleEntry(TypedDict):
    """One entry of the single substitution table."""

    variational_pronunciation: str
    patterns: str


SingleData = list[dict[str, SingleEntry]]


# Custom types for OTFCC GSUB structure
class ChainingRuleApply(TypedDict):
    """A rule for applying a lookup in a chaining contextual substitution."""

    at: int
    lookup: str


class ChainingRule(TypedDict):
    """A chaining contextual substitution rule."""

    match: list[list[str]]
    apply: list[ChainingRuleApply]
    inputBegins: int
    inputEnds: int


# GSUB lookup flags structure
GSUBLookupFlags = dict[str, str | int | bool]


class GsubSingleLookup(TypedDict):
    """A 'gsub_single' lookup table."""

    type: Literal["gsub_single"]
    flags: GSUBLookupFlags
    subtables: list[dict[str, str]]


class GsubAlternateLookup(TypedDict):
    """A 'gsub_alternate' lookup table."""

    type: Literal["gsub_alternate"]
    flags: GSUBLookupFlags
    subtables: list[dict[str, list[str]]]


class GsubChainingLookup(TypedDict):
    """A 'gsub_chaining' lookup table."""

    type: Literal["gsub_chaining"]
    flags: GSUBLookupFlags
    subtables: list[ChainingRule]


# OTFCC-style GSUB table structure (matches our implementation)
class GSUBTable(TypedDict):
    """OTFCC-style GSUB table structure used in font generation."""

    languages: dict[str, dict[str, list[str]]]  # Script-language mappings
    features: dict[str, list[str]]  # Feature-lookup mappings
    lookups: dict[str, GsubSingleLookup | GsubAlternateLookup | GsubChainingLookup]
    lookupOrder: list[str]  # Lookup execution order


# The name table as otfccdump writes it: one entry per record
NameTable = list[FontNameEntry]


# The tables of the dumped font the build reads or writes. A table the build
# copies as dumped (maxp, post, GPOS, ...) is left out; its keys stay in the
# dict. A table lists only the values the build touches.
class HeadTable(TypedDict, total=False):
    fontRevision: float
    created: int
    modified: int
    yMax: float


class HheaTable(TypedDict, total=False):
    ascender: float


class OS2Table(TypedDict, total=False):
    usWinAscent: float


class FontJson(TypedDict, total=False):
    """The font JSON of `otfccdump --format v2` (font.template.json)."""

    head: HeadTable
    hhea: HheaTable
    OS_2: OS2Table
    name: NameTable
    cmap: CmapTable
    cmap_uvs: CmapTable
    # glyph name -> its file under glyf/ (the dump keeps one file per glyph)
    glyf: dict[str, str]
    glyph_order: list[str]
    GSUB: GSUBTable

"""Font-specific type definitions for the Mengshen font project."""

from typing import TypedDict

from .config.font_name_tables import FontNameEntry

# More precise font JSON structure types
GlyphInstruction = dict[str, str | int | float]
GlyphData = dict[str, str | int | float | list[GlyphInstruction]]


# Character mappings
CmapTable = dict[str, str]  # Unicode -> CID mapping
PinyinMappings = dict[str, list[str]]  # Character -> Pinyin list


# Pattern data structures for GSUB generation
class SingleEntry(TypedDict):
    """One entry of the single substitution table."""

    variational_pronunciation: str
    patterns: str


SingleData = list[dict[str, SingleEntry]]


MultiData = dict[str, dict[str, str] | list[dict[str, str]]]


class OverlapEntry(TypedDict, total=False):
    """Overlapping phrases entry structure."""

    ignore: str | None
    pattern: list[dict[str, str]] | None


OverlapData = dict[str, dict[str, OverlapEntry]]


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

    type: str  # Should be 'gsub_single'
    flags: GSUBLookupFlags
    subtables: list[dict[str, str]]


class GsubAlternateLookup(TypedDict):
    """A 'gsub_alternate' lookup table."""

    type: str  # Should be 'gsub_alternate'
    flags: GSUBLookupFlags
    subtables: list[dict[str, list[str]]]


class GsubChainingLookup(TypedDict):
    """A 'gsub_chaining' lookup table."""

    type: str  # Should be 'gsub_chaining'
    flags: GSUBLookupFlags
    subtables: list[ChainingRule]


# OTFCC-style GSUB table structure (matches our implementation)
class GSUBTable(TypedDict):
    """OTFCC-style GSUB table structure used in font generation."""

    languages: dict[str, dict[str, list[str]]]  # Script-language mappings
    features: dict[str, list[str]]  # Feature-lookup mappings
    lookups: dict[str, GsubSingleLookup | GsubAlternateLookup | GsubChainingLookup]
    lookupOrder: list[str]  # Lookup execution order


# Font table access types
NameTable = dict[str, str | int | list[FontNameEntry]] | list[FontNameEntry]

# FontData type for the main font JSON structure
FontData = dict[
    str,
    dict[str, GlyphData]  # glyf
    | NameTable
    | list[str]  # glyph_order and similar string lists
    | CmapTable
    | GSUBTable
    | dict[str, str | int | float]  # head, hhea and other simple tables
    | str
    | int
    | float,
]

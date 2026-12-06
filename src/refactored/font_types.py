"""Font-specific type definitions for the Mengshen font project."""

from pathlib import Path
from typing import TypedDict, Union

# More precise font JSON structure types
GlyphValue = str | int | float
GlyphInstruction = dict[str, GlyphValue]
GlyphContour = list[GlyphInstruction]
GlyphData = dict[str, GlyphValue | list[GlyphInstruction] | GlyphContour]


class HeadTableData(TypedDict, total=False):
    """Font head table structure."""

    version: float
    fontRevision: float
    checkSumAdjustment: int
    magicNumber: int
    flags: int
    unitsPerEm: int
    yMax: int | float


class HheaTableData(TypedDict, total=False):
    """Horizontal header table structure."""

    version: float
    ascent: int
    descent: int
    lineGap: int
    ascender: int | float


# Character mappings (defined early for FontTableValue)
CmapTable = dict[str, str]  # Unicode -> CID mapping
PinyinMappings = dict[str, list[str]]  # Character -> Pinyin list

# Font table union type with specific structures
FontTableValue = Union[
    "GlyfTable",  # For glyf table structures
    "HeadTable",  # For head table structures
    "HheaTable",  # For hhea table structures
    "NameTable",  # For name table structures
    list[str],  # For glyph_order and similar string lists
    CmapTable,  # For cmap table structures
    "OTFCCGSUBTable",  # For GSUB table structures
    dict[str, str | int | float],  # For simple table structures
    str,
    int,
    float,  # Simple values
]


# Glyf table structure
GlyfTable = dict[str, "GlyphData"]

# FontData type for the main font JSON structure
FontData = dict[str, FontTableValue]

# FontTableData type for individual table data
FontTableData = dict[str, str | int | float | list[dict[str, str | int | float]]]


# Name table entry
class FontNameEntry(TypedDict):
    """Font name table entry structure."""

    platformID: int
    encodingID: int
    languageID: int
    nameID: int
    nameString: str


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


ChainSubRuleSet = dict[str, str | int | list[str | int]]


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


OTFCCGSUBLookup = GsubSingleLookup | GsubAlternateLookup | GsubChainingLookup


# OTFCC-style GSUB table structure (matches our implementation)
class OTFCCGSUBTable(TypedDict):
    """OTFCC-style GSUB table structure used in font generation."""

    languages: dict[str, dict[str, list[str]]]  # Script-language mappings
    features: dict[str, list[str]]  # Feature-lookup mappings
    lookups: dict[str, OTFCCGSUBLookup]  # Use the union type for more specific lookups
    lookupOrder: list[str]  # Lookup execution order


# Alias for current implementation
GSUBTable = OTFCCGSUBTable


# (CmapTable and PinyinMappings moved to earlier in file)

# Configuration types
FontPaths = dict[str, Path]


# Statistics return types (flexible for various uses)
StatsDict = dict[str, str | int | float | dict[str, int]]

# Font table access types
HheaTable = dict[str, str | int | float]
HeadTable = dict[str, str | int | float]
OS2Table = dict[str, str | int | float]
NameTable = dict[str, str | int | list[FontNameEntry]] | list[FontNameEntry]


# Character data types
class CharacterInfo(TypedDict):
    """Character information structure."""

    character: str
    pronunciations: list[str]

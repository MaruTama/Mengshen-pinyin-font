"""Font-specific type definitions for the Mengshen font project."""

from __future__ import annotations

from pathlib import Path
from typing import TypedDict, Union

# More precise font JSON structure types
GlyphValue = str | int | float
GlyphInstruction = dict[str, GlyphValue]
GlyphContour = list[GlyphInstruction]
GlyphData = dict[str, GlyphValue | list[GlyphInstruction] | GlyphContour]


# Font table types with specific structures
class CmapTableData(TypedDict):
    """Character mapping table structure."""

    format: int
    platformID: int
    encodingID: int
    languageID: int
    segCount: int


class GlyfTableData(TypedDict):
    """Glyph table data structure."""

    advanceWidth: int
    leftSideBearing: int
    contours: list[GlyphContour] | None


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


class NameTableData(TypedDict):
    """Name table structure."""

    version: int
    count: int
    stringOffset: int
    nameRecords: list[FontNameEntry]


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

# Fallback for truly complex structures
ComplexFontTable = dict[str, str | int | float | list[str | int | float]]

# Glyf table structure
GlyfTable = dict[str, "GlyphData"]

# FontData type for the main font JSON structure
FontData = dict[str, FontTableValue]

# FontTableData type for individual table data
FontTableData = dict[str, str | int | float | list[dict[str, str | int | float]]]

# Complete font JSON structure with better typing
FontJson = dict[str, GlyphValue | FontTableValue | ComplexFontTable]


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


class MultiLookupTable(TypedDict, total=False):
    """Lookup table structure for multi substitution."""

    lookup_table: dict[str, dict[str, str]] | None
    patterns: dict[str, list[dict[str, str]]] | None


MultiData = dict[str, dict[str, str] | list[dict[str, str]]]


class OverlapEntry(TypedDict, total=False):
    """Overlapping phrases entry structure."""

    ignore: str | None
    pattern: list[dict[str, str]] | None


OverlapData = dict[str, dict[str, OverlapEntry]]


# GSUB table structures with better typing
CoverageTable = dict[str, str | int | list[str]] | list[str]
ChainSubRuleSet = dict[str, str | int | list[str | int]]


class GSUBLookupSubtable(TypedDict, total=False):
    """GSUB lookup subtable structure."""

    substFormat: int
    coverage: CoverageTable
    substituteGlyphIDs: list[str] | None
    chainSubRuleSets: list[ChainSubRuleSet] | None


class GSUBLookup(TypedDict):
    """GSUB lookup table structure."""

    lookupType: int
    lookupFlag: int
    markFilteringSet: int | None
    subtables: list[GSUBLookupSubtable]


class GSUBFeature(TypedDict):
    """GSUB feature structure."""

    featureParams: int | None
    lookupListIndices: list[int]


# Language system structure
LangSysRecord = dict[str, str | int | list[int]]


class GSUBScript(TypedDict):
    """GSUB script structure."""

    defaultLangSys: LangSysRecord | None
    langSysRecords: dict[str, LangSysRecord]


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


# Standard OpenType GSUB table structure (for reference)
class StandardGSUBTable(TypedDict):
    """Standard OpenType GSUB table structure."""

    version: float
    scriptList: dict[str, GSUBScript]
    featureList: dict[str, GSUBFeature]
    lookupList: list[GSUBLookup]


# Alias for current implementation
GSUBTable = OTFCCGSUBTable


# (CmapTable and PinyinMappings moved to earlier in file)

# Configuration types
FontPaths = dict[str, Path]
CanvasSize = dict[str, int]
TrackingConfig = dict[str, int | float]

# Glyph processing types
GlyphMetrics = dict[str, int | float]
BoundingBox = list[int]  # [xMin, yMin, xMax, yMax]


# Statistics structures
class UnicodeRangeStats(TypedDict):
    """Unicode range statistics structure."""

    start: int
    end: int
    count: int


class GlyphGenerationStats(TypedDict, total=False):
    """Glyph generation statistics structure."""

    total_glyphs: int
    pinyin_alphabets: int | None
    substance_glyphs: int | None
    template_glyphs: int | None
    unicode_range: UnicodeRangeStats | None
    uvs_mappings: int | None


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


# Font generation types
FontStyle = str | int  # 'han_serif' | 'handwritten' or enum values
ProcessingResult = dict[str, str | int | float | bool | list[str]]

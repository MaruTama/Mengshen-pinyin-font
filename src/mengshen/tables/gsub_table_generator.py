"""GSUB table generation."""

from collections.abc import Sequence

from ..data import HanziGlyph, MappingDataManager, PhraseTables
from ..font_types import (
    ChainingRule,
    ChainingRuleApply,
    GsubAlternateLookup,
    GsubChainingLookup,
    GsubSingleLookup,
    GSUBTable,
    SingleData,
)
from ..phonics.phrase_source import (
    LookupTable,
    OverlapRules,
    PatternCell,
    PhraseRules,
)
from ..variant_glyphs import reading_glyph

# single[i] gives reading i + 1, so the variants ss02 to ss11
MAX_SINGLE_READINGS = 10


def gsub_table(
    tables: PhraseTables, hanzi: Sequence[HanziGlyph], mapping: MappingDataManager
) -> GSUBTable:
    """The GSUB table of the font.

    aalt offers every variant of a hanzi. rclt picks the reading a phrase
    gives a hanzi: lookup_rclt_0 from the patterns of one character,
    lookup_rclt_1 from phrases, lookup_rclt_2 from overlapping phrases.
    """
    aalt_0, aalt_1 = _aalt_lookups(hanzi)
    single_lookups, single_rules = _single_substitutions(tables.single, mapping)
    multi_lookups, multi_rules = _multi_substitutions(tables.multi, mapping)
    overlap_lookups, overlap_rules = _overlap_substitutions(tables.overlap, mapping)
    return {
        "languages": {
            "DFLT_DFLT": {"features": ["aalt_00000", "rclt_00000"]},
            "hani_DFLT": {"features": ["aalt_00001", "rclt_00001"]},
        },
        # caryll otfcc 0.10.4 writes lookup_aalt_1 broken, which disables
        # the whole table. Build with otfcc-rs (docs/dev/BUILD.md).
        "features": {
            "aalt_00000": ["lookup_aalt_0", "lookup_aalt_1"],
            "aalt_00001": ["lookup_aalt_0", "lookup_aalt_1"],
            "rclt_00000": ["lookup_rclt_0", "lookup_rclt_1", "lookup_rclt_2"],
            "rclt_00001": ["lookup_rclt_0", "lookup_rclt_1", "lookup_rclt_2"],
        },
        "lookups": {
            "lookup_aalt_0": aalt_0,
            "lookup_aalt_1": aalt_1,
            "lookup_rclt_0": _chaining(single_rules),
            "lookup_rclt_1": _chaining(multi_rules),
            "lookup_rclt_2": _chaining(overlap_rules),
            **single_lookups,
            **multi_lookups,
            **overlap_lookups,
        },
        # The lookups of the phrase tables are left out: only the rules of
        # rclt call them, so otfccbuild may place them anywhere.
        "lookupOrder": [
            "lookup_aalt_0",
            "lookup_aalt_1",
            *sorted(single_lookups),
            "lookup_rclt_0",
            "lookup_rclt_1",
            "lookup_rclt_2",
        ],
    }


def _single(substitutions: dict[str, str]) -> GsubSingleLookup:
    return {"type": "gsub_single", "flags": {}, "subtables": [substitutions]}


def _alternate(alternates: dict[str, list[str]]) -> GsubAlternateLookup:
    return {"type": "gsub_alternate", "flags": {}, "subtables": [alternates]}


def _chaining(rules: list[ChainingRule]) -> GsubChainingLookup:
    return {"type": "gsub_chaining", "flags": {}, "subtables": rules}


def _aalt_lookups(
    hanzi: Sequence[HanziGlyph],
) -> tuple[GsubSingleLookup, GsubAlternateLookup]:
    """A hanzi with one reading to its glyph without pinyin; others to each variant."""
    one_reading: dict[str, str] = {}
    several_readings: dict[str, list[str]] = {}
    for glyph in hanzi:
        variants = glyph.variant_names()
        if len(variants) == 1:
            one_reading[glyph.cid] = variants[0]
        else:
            several_readings[glyph.cid] = variants
    return _single(one_reading), _alternate(several_readings)


def _single_substitutions(
    single: SingleData, mapping: MappingDataManager
) -> tuple[dict[str, GsubSingleLookup], list[ChainingRule]]:
    """The lookups lookup_single_N and the rules of lookup_rclt_0 that call them.

    single[0] holds the hanzi whose rules give reading 1 (the first after the
    default): lookup_single_2 changes them to that variant.
    """
    if len(single) > MAX_SINGLE_READINGS:
        raise ValueError("Maximum 10 pronunciation patterns supported")

    lookups: dict[str, GsubSingleLookup] = {}
    rules: list[ChainingRule] = []
    for idx, entries in enumerate(single):
        lookup_name = f"lookup_single_{idx + 2}"
        substitutions: dict[str, str] = {}
        for hanzi, pattern_info in entries.items():
            cid = mapping.convert_hanzi_to_cid(hanzi)
            if not cid:
                continue
            substitutions[cid] = reading_glyph(cid, idx + 1)
            rules.extend(
                _single_rules(hanzi, pattern_info["patterns"], lookup_name, mapping)
            )
        lookups[lookup_name] = _single(substitutions)
    return lookups, rules


def _single_rules(
    hanzi: str, patterns: str, lookup_name: str, mapping: MappingDataManager
) -> list[ChainingRule]:
    """One rule per pattern of `[~当|发~|树~子]`; `~` stands for the hanzi.

    The rule changes the hanzi and matches the rest as context, one
    character per position. A pattern with a character the font does not
    have gives no rule.
    """
    rules: list[ChainingRule] = []
    for pattern in patterns.strip("[]").split("|"):
        if "~" not in pattern:
            continue
        at = pattern.index("~")
        cids = [
            mapping.convert_hanzi_to_cid(char) for char in pattern.replace("~", hanzi)
        ]
        if not all(cids):
            continue
        rules.append(
            {
                "match": [[cid] for cid in cids if cid],
                "apply": [{"at": at, "lookup": lookup_name}],
                "inputBegins": at,
                "inputEnds": at + 1,
            }
        )
    return rules


def _multi_substitutions(
    multi: PhraseRules, mapping: MappingDataManager
) -> tuple[dict[str, GsubSingleLookup], list[ChainingRule]]:
    """The lookups of the phrase table and the rules of lookup_rclt_1."""
    by_lookup = _phrase_lookups(multi["lookup_table"], mapping)
    rules = [
        rule
        for pattern_list in multi["patterns"].values()
        for rule in _phrase_rules(pattern_list, by_lookup, mapping)
    ]
    return _as_lookups(by_lookup), rules


def _overlap_substitutions(
    overlap: OverlapRules, mapping: MappingDataManager
) -> tuple[dict[str, GsubSingleLookup], list[ChainingRule]]:
    """The lookups of the overlapping phrases and the rules of lookup_rclt_2."""
    by_lookup = _phrase_lookups(overlap["lookup_table"], mapping)
    rules: list[ChainingRule] = []
    for setting in overlap["patterns"].values():
        ignore_rule = _ignore_rule(setting["ignore"], mapping)
        if ignore_rule:
            rules.append(ignore_rule)
        rules.extend(_phrase_rules(setting["pattern"], by_lookup, mapping))
    return _as_lookups(by_lookup), rules


def _phrase_lookups(
    lookup_table: LookupTable, mapping: MappingDataManager
) -> LookupTable:
    """The single substitutions the rules of a phrase table call.

    By lookup name, each from glyph to glyph.
    """
    by_lookup: LookupTable = {}
    for lookup_name, substitutions in lookup_table.items():
        by_cid: dict[str, str] = {}
        for hanzi, target in substitutions.items():
            cid = mapping.convert_hanzi_to_cid(hanzi)
            if cid:
                by_cid[cid] = target.replace(hanzi, cid)
        by_lookup[lookup_name] = by_cid
    return by_lookup


def _as_lookups(by_lookup: LookupTable) -> dict[str, GsubSingleLookup]:
    return {name: _single(by_cid) for name, by_cid in by_lookup.items()}


def _ignore_rule(
    ignore_pattern: str | None, mapping: MappingDataManager
) -> ChainingRule | None:
    """The rule that leaves a phrase alone: `特' 别` marks 特 as the input.

    It applies no lookup, so the rules after it in the lookup do not see
    the marked character of this phrase.
    """
    if not ignore_pattern:
        return None
    parts = ignore_pattern.split(" ")
    at = next((i for i, part in enumerate(parts) if part.endswith("'")), -1)
    if at < 0 or not parts[at][:-1]:
        return None
    phrase = ignore_pattern.replace(" ", "").replace("'", "")
    cids = [mapping.convert_hanzi_to_cid(char) for char in phrase]
    match = [[cid] for cid in cids if cid]
    if not match:
        return None
    return {"match": match, "apply": [], "inputBegins": at, "inputEnds": at + 1}


def _phrase_rules(
    pattern_list: Sequence[PatternCell],
    by_lookup: LookupTable,
    mapping: MappingDataManager,
) -> list[ChainingRule]:
    """One rule per character the phrase changes, the rest as context.

    A rule consumes only the glyph it changes, so it never hides a rule
    that starts on a later character of the phrase. A context position
    matches the original glyph and the glyph of the reading this phrase
    gives it, so a character an agreeing rule already changed still counts.
    The input matches only the original glyph: a reading chosen with an
    IVS selector is never replaced.
    """
    match: list[list[str]] = []
    changes: list[ChainingRuleApply] = []
    for at, entry in enumerate(pattern_list):
        ((char, lookup_name),) = entry.items()
        cid = mapping.convert_hanzi_to_cid(char)
        if not cid:
            # A character the font does not have: no rule for the phrase
            return []
        match.append([cid])
        if lookup_name:
            match[at].append(by_lookup[lookup_name][cid])
            changes.append({"at": at, "lookup": lookup_name})

    rules: list[ChainingRule] = []
    for change in changes:
        at = change["at"]
        rule_match = [*match[:at], match[at][:1], *match[at + 1 :]]
        rules.append(
            {
                "match": rule_match,
                "apply": [change],
                "inputBegins": at,
                "inputEnds": at + 1,
            }
        )
    return rules

"""GSUB table generation."""

from collections.abc import Sequence

from ..config import FontConstants
from ..data import CharacterDataManager, MappingDataManager, PhraseTables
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
from ..utils.logging_config import get_logger


def _single(substitutions: dict[str, str]) -> GsubSingleLookup:
    return {"type": "gsub_single", "flags": {}, "subtables": [substitutions]}


def _alternate(alternates: dict[str, list[str]]) -> GsubAlternateLookup:
    return {"type": "gsub_alternate", "flags": {}, "subtables": [alternates]}


def _chaining(rules: list[ChainingRule]) -> GsubChainingLookup:
    return {"type": "gsub_chaining", "flags": {}, "subtables": rules}


class GSUBTableGenerator:
    """Generates GSUB table."""

    def __init__(
        self,
        tables: PhraseTables,
        character_manager: CharacterDataManager,
        mapping_manager: MappingDataManager,
    ):
        """Initialize with the phrase tables and data managers."""
        self.character_manager = character_manager
        self.mapping_manager = mapping_manager
        self.logger = get_logger("mengshen.gsub_table")

        # single[index][hanzi] = {"variational_pronunciation": str, "patterns": str}
        self.single: SingleData = tables.single
        self.multi: PhraseRules = tables.multi
        self.overlap: OverlapRules = tables.overlap

        self.gsub_data: GSUBTable = {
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
                # Characters with one reading: to .ss00
                "lookup_aalt_0": _single({}),
                # Characters with several readings: to .ss00 .. .ssNN
                "lookup_aalt_1": _alternate({}),
                # single substitution
                "lookup_rclt_0": _chaining([]),
                # multi substitution
                "lookup_rclt_1": _chaining([]),
                # overlapping phrases
                "lookup_rclt_2": _chaining([]),
            },
            "lookupOrder": [
                "lookup_aalt_0",
                "lookup_aalt_1",
                "lookup_rclt_0",
                "lookup_rclt_1",
                "lookup_rclt_2",
            ],
        }

    def generate_gsub_table(self) -> GSUBTable:
        """Generate complete GSUB table."""
        self._make_aalt_feature()
        self._make_rclt0_feature()  # Single substitution -> updates lookup_rclt_0
        self._make_rclt1_feature()  # Multi substitution -> updates lookup_rclt_1
        self._make_rclt2_feature()  # Overlapping phrases -> updates lookup_rclt_2

        self._make_lookup_order()

        return self.gsub_data

    def _make_aalt_feature(self) -> None:
        """Generate aalt feature."""

        aalt_0_subtables: dict[str, str] = {}
        aalt_1_subtables: dict[str, list[str]] = {}

        # Single pronunciation characters -> lookup_aalt_0
        single_pinyin_characters = (
            self.character_manager.get_single_pronunciation_characters()
        )
        for char_info in single_pinyin_characters:
            hanzi = char_info.character
            cid = self.mapping_manager.convert_hanzi_to_cid(hanzi)
            if cid:
                aalt_0_subtables[cid] = f"{cid}.ss00"

        # Multiple pronunciation characters -> lookup_aalt_1
        multiple_pinyin_characters = (
            self.character_manager.iter_multiple_pronunciation_characters()
        )
        for char_info in multiple_pinyin_characters:
            cid = self.mapping_manager.convert_hanzi_to_cid(char_info.character)
            if not cid:
                continue
            # .ss00 has no pinyin; .ss01 .. .ssNN are the readings in order
            aalt_1_subtables[cid] = [
                f"{cid}.ss{i:02d}" for i in range(len(char_info.pronunciations) + 1)
            ]

        lookups = self.gsub_data["lookups"]
        lookups["lookup_aalt_0"] = _single(aalt_0_subtables)
        lookups["lookup_aalt_1"] = _alternate(aalt_1_subtables)
        self.logger.debug(
            "aalt_1 subtables populated with %d entries", len(aalt_1_subtables)
        )

    def _make_rclt0_feature(self) -> None:
        """Generate single substitution -> creates lookup_single_* tables."""

        max_num_patterns = len(self.single)
        if max_num_patterns > 10:
            raise ValueError("Maximum 10 pronunciation patterns supported")

        lookups = self.gsub_data["lookups"]

        # Create lookup_single_* tables
        # single[0] -> lookup_single_2, single[1] -> lookup_single_3, etc.
        single_tables: list[dict[str, str]] = [{} for _ in range(max_num_patterns)]
        for idx, lookup_subtables in enumerate(single_tables):
            lookups[f"lookup_single_{idx + 2}"] = _single(lookup_subtables)

        rclt_0_subtables: list[ChainingRule] = []
        for idx, lookup_subtables in enumerate(single_tables):
            lookup_name = f"lookup_single_{idx + 2}"
            for hanzi, pattern_info in self.single[idx].items():
                if not self.mapping_manager.has_glyph_for_character(hanzi):
                    continue

                cid = self.mapping_manager.convert_hanzi_to_cid(hanzi)
                if not cid:
                    continue

                # Add to pattern lookup: cid -> cid.ss{XX}
                ss_index = FontConstants.SS_VARIATIONAL_PRONUNCIATION + idx
                lookup_subtables[cid] = f"{cid}.ss{ss_index:02d}"

                rclt_0_subtables.extend(
                    self._single_rules(hanzi, pattern_info["patterns"], lookup_name)
                )
        lookups["lookup_rclt_0"] = _chaining(rclt_0_subtables)

    def _single_rules(
        self, hanzi: str, patterns: str, lookup_name: str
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
                self.mapping_manager.convert_hanzi_to_cid(char)
                for char in pattern.replace("~", hanzi)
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

    def _make_rclt1_feature(self) -> None:
        """Generate multi substitution -> updates lookup_rclt_1."""
        by_lookup = self._add_phrase_lookups(self.multi["lookup_table"])
        rules: list[ChainingRule] = []
        for pattern_list in self.multi["patterns"].values():
            rules.extend(self._phrase_rules(pattern_list, by_lookup))
        self.gsub_data["lookups"]["lookup_rclt_1"] = _chaining(rules)

    def _make_rclt2_feature(self) -> None:
        """Generate overlapping phrases -> updates lookup_rclt_2."""
        by_lookup = self._add_phrase_lookups(self.overlap["lookup_table"])
        rules: list[ChainingRule] = []
        for setting in self.overlap["patterns"].values():
            ignore_rule = self._ignore_rule(setting["ignore"])
            if ignore_rule:
                rules.append(ignore_rule)
            rules.extend(self._phrase_rules(setting["pattern"], by_lookup))
        self.gsub_data["lookups"]["lookup_rclt_2"] = _chaining(rules)

    def _add_phrase_lookups(self, lookup_table: LookupTable) -> LookupTable:
        """Add the single substitutions that the rules of a phrase table call.

        Returns them by lookup name, each from glyph to glyph.
        """
        lookups = self.gsub_data["lookups"]
        by_lookup: LookupTable = {}
        for lookup_name, substitutions in lookup_table.items():
            by_cid: dict[str, str] = {}
            for hanzi, target in substitutions.items():
                cid = self.mapping_manager.convert_hanzi_to_cid(hanzi)
                if cid:
                    by_cid[cid] = target.replace(hanzi, cid)
            lookups[lookup_name] = _single(by_cid)
            by_lookup[lookup_name] = by_cid
        return by_lookup

    def _ignore_rule(self, ignore_pattern: str | None) -> ChainingRule | None:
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
        cids = [self.mapping_manager.convert_hanzi_to_cid(char) for char in phrase]
        match = [[cid] for cid in cids if cid]
        if not match:
            return None
        return {"match": match, "apply": [], "inputBegins": at, "inputEnds": at + 1}

    def _phrase_rules(
        self, pattern_list: Sequence[PatternCell], by_lookup: LookupTable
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
            cid = self.mapping_manager.convert_hanzi_to_cid(char)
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

    def _make_lookup_order(self) -> None:
        """List aalt, then the single lookups in name order, then rclt.

        The lookups of the phrase tables are left out: only the rules of rclt
        call them, so otfccbuild may place them anywhere.
        """
        single = sorted(
            name
            for name in self.gsub_data["lookups"]
            if name.startswith("lookup_single_")
        )
        self.gsub_data["lookupOrder"] = [
            "lookup_aalt_0",
            "lookup_aalt_1",
            *single,
            "lookup_rclt_0",
            "lookup_rclt_1",
            "lookup_rclt_2",
        ]

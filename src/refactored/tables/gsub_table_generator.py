"""GSUB table generation."""

from collections.abc import Mapping, Sequence
from typing import cast

from ..config import FontConstants
from ..data import CharacterDataManager, MappingDataManager, PhraseTables

# Import pattern data types from font_types
from ..font_types import (
    ChainingRule,
    ChainingRuleApply,
    GSUBTable,
    MultiData,
    OverlapData,
    SingleData,
)
from ..utils.logging_config import get_logger

# Import utility functions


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
        self.multi: MultiData = tables.multi
        self.overlap: OverlapData = tables.overlap

        # レガシーコードコメント:
        # > calt も rclt も feature の数が多いと有効にならない。 feature には上限がある？ので、今は初期化して使う
        # > rclt は calt と似ていて、かつ無効にできないタグ

        # レガシーコードコメント:
        # > feature ごとに使用する lookup table を指定する
        # > rclt_00000/rclt_00001 は lookup_rclt_0, lookup_rclt_1, lookup_rclt_2 を使用
        self.gsub_data: GSUBTable = {
            # レガシーコードコメント:
            # > 文字体系 ごとに使用する feature を指定する
            "languages": {
                "DFLT_DFLT": {"features": ["aalt_00000", "rclt_00000"]},
                # レガシーコードコメント:
                # > 'hani' = CJK (中国語/日本語/韓国語)
                "hani_DFLT": {"features": ["aalt_00001", "rclt_00001"]},
            },
            # feature ごとに使用する lookup table を指定する
            #
            # NOTE: lookup_aalt_1 (gsub_alternate, 数千エントリ規模) は
            # caryll otfcc 0.10.4 では壊れた Alternate Substitution を生成して
            # GSUB 全体が無効化されていた (PR #39 で一時削除)。ビルドは
            # MaruTama/otfcc-rs (PR #58, otfcc-rs PR #5 で修正済み) に移行済み
            # なので復活させている (issue #40)。caryll otfcc でビルドしないこと。
            "features": {
                "aalt_00000": ["lookup_aalt_0", "lookup_aalt_1"],
                "aalt_00001": ["lookup_aalt_0", "lookup_aalt_1"],
                "rclt_00000": ["lookup_rclt_0", "lookup_rclt_1", "lookup_rclt_2"],
                "rclt_00001": ["lookup_rclt_0", "lookup_rclt_1", "lookup_rclt_2"],
            },
            "lookups": {
                # aalt_0 は拼音が一つのみの漢字 + 記号とか。置き換え対象が一つのみのとき
                "lookup_aalt_0": {
                    "type": "gsub_single",
                    "flags": {},
                    "subtables": [{}],
                },
                # aalt_1 は拼音が複数の漢字
                "lookup_aalt_1": {
                    "type": "gsub_alternate",
                    "flags": {},
                    "subtables": [{}],
                },
                # single substitution
                "lookup_rclt_0": {
                    "type": "gsub_chaining",
                    "flags": {},
                    "subtables": [],
                },
                # multi substitution
                "lookup_rclt_1": {
                    "type": "gsub_chaining",
                    "flags": {},
                    "subtables": [],
                },
                # overlapping phrases
                "lookup_rclt_2": {
                    "type": "gsub_chaining",
                    "flags": {},
                    "subtables": [],
                },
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
        # Generate features
        self._make_aalt_feature()
        self._make_rclt0_feature()  # Single substitution -> updates lookup_rclt_0
        self._make_rclt1_feature()  # Multi substitution -> updates lookup_rclt_1
        self._make_rclt2_feature()  # Overlapping phrases -> updates lookup_rclt_2

        # Set final lookup order
        self._make_lookup_order()

        return self.gsub_data

    def _make_aalt_feature(self) -> None:
        """Generate aalt feature."""

        # レガシーコードコメント:
        # > e.g.:
        # > "lookups": {
        # >     "lookup_aalt_0": {
        # >         "type": "gsub_single",
        # >         "flags": {},
        # >         "subtables": [
        # >             {
        # >                 ...
        # >                 "uni4E01": "uni4E01.ss00",
        # >                 "uni4E03": "uni4E03.ss00",
        # >                 "uni4E08": "uni4E08.ss00",
        # >                 ...
        # >             }
        # >         ]
        # >     },
        # >     "lookup_aalt_1": {
        # >         "type": "gsub_alternate",
        # >         "flags": {},
        # >         "subtables": [
        # >             {
        # >                 "uni4E00": [
        # >                     "uni4E00.ss00",
        # >                     "uni4E00.ss01",
        # >                     "uni4E00.ss02"
        # >                 ],
        # >                 ...
        # >             }
        # >         ]
        # >     }
        # > }

        aalt_0_subtables = cast(
            dict[str, str], self.gsub_data["lookups"]["lookup_aalt_0"]["subtables"][0]
        )
        aalt_1_subtables = cast(
            dict[str, list[str]],
            self.gsub_data["lookups"]["lookup_aalt_1"]["subtables"][0],
        )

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
            # ss00 はピンインのないグリフ、ss01..ss{N} が各読みのグリフ
            aalt_1_subtables[cid] = [
                f"{cid}.ss{i:02d}" for i in range(len(char_info.pronunciations) + 1)
            ]

        self.logger.debug(
            "aalt_1 subtables populated with %d entries", len(aalt_1_subtables)
        )

    def _make_rclt0_feature(self) -> None:
        """Generate single substitution -> creates lookup_single_* tables."""

        # レガシーコードコメント:
        # > self.single の中身
        # > e.g.:
        # > [
        # >     {
        # >         "行":{
        # >             "variational_pronunciation":"háng",
        # >             "patterns":"[~当|~家|~间|~列|~情|~业|发~|同~|外~|银~|~话|~会|~距]"
        # >         },
        # >         "作":{
        # >             "variational_pronunciation":"zuō",
        # >             "patterns":"[~坊|~弄|~揖]"
        # >         }
        # >     },
        # >     {
        # >         "行":{
        # >             "variational_pronunciation":"hàng",
        # >             "patterns":"[树~子]"
        # >         },
        # >         "作":{
        # >             "variational_pronunciation":"zuó",
        # >             "patterns":"[~料]"
        # >         }
        # >     },
        # >     {
        # >         "行":{
        # >             "variational_pronunciation":"héng",
        # >             "patterns":"[道~]"
        # >         },
        # >         "作":{
        # >             "variational_pronunciation":"zuo",
        # >             "patterns":"[做~]"
        # >         }
        # >     }
        # > ]
        max_num_patterns = len(self.single)
        # レガシーコードコメント:
        # > ピンインは10通りまでしか対応していません
        if max_num_patterns > 10:
            raise ValueError("Maximum 10 pronunciation patterns supported")

        lookups = self.gsub_data["lookups"]

        # Create lookup_single_* tables
        # single[0] -> lookup_single_2, single[1] -> lookup_single_3, etc.
        for idx in range(max_num_patterns):
            lookup_name = f"lookup_single_{idx + 2}"  # Start from lookup_single_2
            lookups[lookup_name] = {
                "type": "gsub_single",
                "flags": {},
                "subtables": [{}],
            }

        # Generate substitution rules for lookup_rclt_0 (single substitution)
        rclt_0_subtables = cast(
            list[ChainingRule], lookups["lookup_rclt_0"]["subtables"]
        )

        for idx in range(max_num_patterns):
            lookup_name = f"lookup_single_{idx + 2}"
            lookup_subtables = cast(
                dict[str, str], lookups[lookup_name]["subtables"][0]
            )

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
        self._add_phrase_lookups(self.multi)
        rules = self._rules_of("lookup_rclt_1")
        patterns = cast(dict[str, list[dict[str, str]]], self.multi.get("patterns", {}))
        for pattern_list in patterns.values():
            rules.extend(self._phrase_rules(pattern_list))

    def _make_rclt2_feature(self) -> None:
        """Generate overlapping phrases -> updates lookup_rclt_2."""
        self._add_phrase_lookups(self.overlap)
        rules = self._rules_of("lookup_rclt_2")
        for setting in self.overlap.get("patterns", {}).values():
            if not isinstance(setting, dict):
                continue
            ignore_rule = self._ignore_rule(setting.get("ignore"))
            if ignore_rule:
                rules.append(ignore_rule)
            rules.extend(self._phrase_rules(setting.get("pattern") or []))

    def _rules_of(self, lookup_name: str) -> list[ChainingRule]:
        return cast(
            list[ChainingRule], self.gsub_data["lookups"][lookup_name]["subtables"]
        )

    def _add_phrase_lookups(self, table: MultiData | OverlapData) -> None:
        """Add the single substitutions that the rules of a phrase table call."""
        lookups = self.gsub_data["lookups"]
        lookup_table = cast(dict[str, dict[str, str]], table.get("lookup_table", {}))
        for lookup_name, substitutions in lookup_table.items():
            by_cid: dict[str, str] = {}
            for hanzi, target in substitutions.items():
                cid = self.mapping_manager.convert_hanzi_to_cid(hanzi)
                if cid and isinstance(target, str):
                    by_cid[cid] = target.replace(hanzi, cid)
            lookups[lookup_name] = {
                "type": "gsub_single",
                "flags": {},
                "subtables": [by_cid],
            }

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
        self, pattern_list: Sequence[Mapping[str, str | None]]
    ) -> list[ChainingRule]:
        """One rule per character the phrase changes, the rest as context.

        A rule consumes only the glyph it changes, so it never hides a rule
        that starts on a later character of the phrase. A context position
        matches the original glyph and the glyph of the reading this phrase
        gives it, so a character an agreeing rule already changed still counts.
        The input matches only the original glyph: a reading chosen with an
        IVS selector is never replaced.
        """
        lookups = self.gsub_data["lookups"]
        match: list[list[str]] = []
        changes: list[ChainingRuleApply] = []
        for at, entry in enumerate(pattern_list):
            ((char, lookup_name),) = entry.items()
            cid = self.mapping_manager.convert_hanzi_to_cid(char)
            if not cid:
                # 1 文字でも cmap に無ければ語句の規則ごと捨てる
                return []
            match.append([cid])
            if lookup_name:
                table = cast(dict[str, str], lookups[lookup_name]["subtables"][0])
                match[at].append(table[cid])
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

"""GSUB table generation."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import orjson

from ..config import FontConstants
from ..data import CharacterDataManager, MappingDataManager

# Import pattern data types from font_types
from ..font_types import (
    ChainingRule,
    ChainingRuleApply,
    CmapTable,
    GSUBTable,
    MultiData,
    OverlapData,
    SingleData,
)
from ..utils.logging_config import get_logger

# Import utility functions
from .cmap_manager import CmapTableManager


class GSUBTableGenerator:
    """Generates GSUB table."""

    def __init__(
        self,
        single_table_path: Path,
        multi_table_path: Path,
        overlap_table_path: Path,
        character_manager: CharacterDataManager,
        mapping_manager: MappingDataManager,
        cmap_table: CmapTable,
    ):
        """Initialize with pattern files and data managers."""
        self.single_table_path = single_table_path
        self.multi_table_path = multi_table_path
        self.overlap_table_path = overlap_table_path
        self.character_manager = character_manager
        self.mapping_manager = mapping_manager
        self.cmap_table = cmap_table
        self.cmap_manager = CmapTableManager(cmap_table)
        self.logger = get_logger("mengshen.gsub_table")

        # Track dynamically created lookups
        self.lookup_order: set[str] = set()

        # Pattern data with proper structure
        self.single: SingleData = [
            {}
        ]  # [index][hanzi] = {"variational_pronunciation": str, "patterns": str}
        self.multi: MultiData = {}
        self.overlap: OverlapData = {}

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
        # Load pattern files
        self._load_pattern_data()

        # Generate features
        self._make_aalt_feature()
        self._make_rclt0_feature()  # Single substitution -> updates lookup_rclt_0
        self._make_rclt1_feature()  # Multi substitution -> updates lookup_rclt_1
        self._make_rclt2_feature()  # Overlapping phrases -> updates lookup_rclt_2

        # Set final lookup order
        self._make_lookup_order()

        return self.gsub_data

    def _require_table(self, path: Path) -> None:
        """Fail the build when a generated polyphone table is missing.

        Silently skipping a table would ship a font without the contextual
        readings of that group, so a missing file is an error.
        """
        if not path.exists():
            raise FileNotFoundError(
                f"Polyphone table not found: {path}. "
                "Generate it with: "
                "python res/phonics/duo_yin_zi/scripts/make_pattern_table.py"
            )

    def _load_pattern_data(self) -> None:
        """Load pattern files."""
        for table_path in (
            self.single_table_path,
            self.multi_table_path,
            self.overlap_table_path,
        ):
            self._require_table(table_path)

        # Single substitution (single character patterns)
        self.single = [{}]
        with open(self.single_table_path, encoding="utf-8") as f:
            for line in f:
                parts = line.rstrip("\n").split(", ")
                if len(parts) >= 4:
                    str_order, hanzi, pinyin, patterns = parts
                    order = int(str_order)

                    # Skip order 1 (standard pronunciation)
                    # レガシーコードコメント:
                    # > duoyinzi_single.txt の order = 1 は標準的なピンインなので無視する
                    if order == 1:
                        continue

                    # Order 2+ -> index 0+
                    # レガシーコードコメント:
                    # > 2 から異読のピンイン。添字に使うために -2 して 0 にする。
                    idx = order - 2
                    while len(self.single) <= idx:
                        self.single.append({})

                    self.single[idx][hanzi] = {
                        "variational_pronunciation": pinyin,
                        "patterns": patterns,
                    }

        # Multi substitution (multiple character patterns)
        with open(self.multi_table_path, "rb") as f:
            self.multi = orjson.loads(f.read())

        # Overlapping phrases
        with open(self.overlap_table_path, "rb") as f:
            self.overlap = orjson.loads(f.read())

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
            cid = self.cmap_manager.convert_hanzi_to_cid_safe(hanzi)
            if cid:
                aalt_0_subtables[cid] = f"{cid}.ss00"

        self.lookup_order.add("lookup_aalt_0")

        # Multiple pronunciation characters -> lookup_aalt_1
        multiple_pinyin_characters = (
            self.character_manager.iter_multiple_pronunciation_characters()
        )
        for char_info in multiple_pinyin_characters:
            cid = self.cmap_manager.convert_hanzi_to_cid_safe(char_info.character)
            if not cid:
                continue
            # ss00 はピンインのないグリフ、ss01..ss{N} が各読みのグリフ
            aalt_1_subtables[cid] = [
                f"{cid}.ss{i:02d}" for i in range(len(char_info.pronunciations) + 1)
            ]

        self.logger.debug(
            "aalt_1 subtables populated with %d entries", len(aalt_1_subtables)
        )

        self.lookup_order.add("lookup_aalt_1")

    def _make_rclt0_feature(self) -> None:  # noqa: C901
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
            self.lookup_order.add(lookup_name)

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

                cid = self.cmap_manager.convert_hanzi_to_cid_safe(hanzi)
                if not cid:
                    continue

                # Add to pattern lookup: cid -> cid.ss{XX}
                ss_index = FontConstants.SS_VARIATIONAL_PRONUNCIATION + idx
                lookup_subtables[cid] = f"{cid}.ss{ss_index:02d}"

                # Process context patterns for rclt_0 (single substitution)
                if isinstance(pattern_info, dict) and "patterns" in pattern_info:
                    patterns_str = pattern_info["patterns"]
                    patterns = patterns_str.strip("[]").split("|")
                    # レガシーコードコメント:
                    # > まとめて記述できるもの
                    # > e.g.:
                    # > sub [uni4E0D uni9280] uni884C' lookup lookup_0 ;
                    # > sub uni884C' lookup lookup_0　[uni4E0D uni9280] ;
                    # Context patterns: ~ の位置が置換対象、文脈は1文字ずつの
                    # グループにする（文脈が2文字以上でも1ルールになる）
                    # レガシーコードコメント:
                    # > 一つ一つ記述するもの
                    # > e.g.:
                    # > sub uni85CF' lookup lookup_0 uni7D05 uni82B1 ;
                    for pattern in patterns:
                        if "~" not in pattern:
                            continue
                        at_pos = pattern.index("~")
                        chars = list(pattern.replace("~", hanzi))
                        match_cids: list[list[str]] = []
                        for char in chars:
                            char_cid = self.cmap_manager.convert_hanzi_to_cid_safe(char)
                            if not char_cid:
                                # 文脈の1文字でも cmap に無ければルールごと捨てる
                                break
                            match_cids.append([char_cid])
                        else:
                            rclt_0_subtables.append(
                                {
                                    "match": match_cids,
                                    "apply": [{"at": at_pos, "lookup": lookup_name}],
                                    "inputBegins": at_pos,
                                    "inputEnds": at_pos + 1,
                                }
                            )

    def _make_rclt1_feature(self) -> None:  # noqa: C901
        """Generate multi substitution -> updates lookup_rclt_1."""
        if not self.multi:
            return

        lookups = self.gsub_data["lookups"]

        # Create additional lookup tables from multi
        if "lookup_table" in self.multi:
            lookup_table = cast(dict[str, dict[str, str]], self.multi["lookup_table"])
            for lookup_name, table in lookup_table.items():
                lookups[lookup_name] = {
                    "type": "gsub_single",
                    "flags": {},
                    "subtables": [{}],
                }

                # Add substitutions
                lookup_subtables = cast(
                    dict[str, str], lookups[lookup_name]["subtables"][0]
                )
                for hanzi, target in table.items():
                    cid = self.cmap_manager.convert_hanzi_to_cid_safe(hanzi)
                    if cid and isinstance(target, str):
                        # Replace hanzi with cid in target
                        target_cid = target.replace(hanzi, cid)
                        lookup_subtables[cid] = target_cid

                self.lookup_order.add(lookup_name)

        # Generate contextual rules for lookup_rclt_1 (multi substitution)
        if "patterns" in self.multi:
            rclt_1_subtables = cast(
                list[ChainingRule], lookups["lookup_rclt_1"]["subtables"]
            )
            patterns_dict = cast(
                dict[str, list[dict[str, str]]], self.multi.get("patterns", {})
            )

            for phrase, pattern_list in patterns_dict.items():
                applies: list[ChainingRuleApply] = []
                ats = []

                for i, table in enumerate(pattern_list):
                    if isinstance(table, dict) and table:
                        lookup_name = next(iter(table.values()))
                        if lookup_name:
                            ats.append(i)
                            applies.append({"at": i, "lookup": lookup_name})

                if applies:
                    match_cids: list[list[str]] = []
                    for char in phrase:
                        cid = self.cmap_manager.convert_hanzi_to_cid_safe(char)
                        if cid:
                            match_cids.append([cid])

                    if match_cids:
                        rclt_1_subtables.append(
                            {
                                "match": match_cids,
                                "apply": applies,
                                "inputBegins": min(ats),
                                "inputEnds": max(ats) + 1,
                            }
                        )

    def _make_rclt2_feature(self) -> None:  # noqa: C901
        """Generate overlapping phrases -> updates lookup_rclt_2."""
        if not self.overlap:
            return

        lookups = self.gsub_data["lookups"]

        # Create additional lookup tables from overlap
        if "lookup_table" in self.overlap:
            lookup_table = cast(dict[str, dict[str, str]], self.overlap["lookup_table"])
            for lookup_name, table in lookup_table.items():
                lookups[lookup_name] = {
                    "type": "gsub_single",
                    "flags": {},
                    "subtables": [{}],
                }

                # Add substitutions
                lookup_subtables = cast(
                    dict[str, str], lookups[lookup_name]["subtables"][0]
                )
                for hanzi, target in table.items():
                    cid = self.cmap_manager.convert_hanzi_to_cid_safe(hanzi)
                    if cid and isinstance(target, str):
                        # Replace hanzi with cid in target
                        target_cid = target.replace(hanzi, cid)
                        lookup_subtables[cid] = target_cid

                self.lookup_order.add(lookup_name)

        # Generate contextual rules for lookup_rclt_2 (overlapping phrases)
        if "patterns" in self.overlap:
            rclt_2_subtables = cast(
                list[ChainingRule], lookups["lookup_rclt_2"]["subtables"]
            )
            patterns_dict = self.overlap.get("patterns", {})

            for phrase, setting in patterns_dict.items():
                if not isinstance(setting, dict):
                    continue
                ignore_pattern = setting.get("ignore")
                pattern_list = setting.get("pattern") or []

                # Handle ignore patterns
                if ignore_pattern:
                    ignore_parts = ignore_pattern.split(" ")
                    target_char = None
                    at_pos = -1

                    for i, part in enumerate(ignore_parts):
                        if part.endswith("'"):
                            target_char = part[:-1]
                            at_pos = i
                            break

                    if target_char and at_pos >= 0:
                        ignore_phrase = ignore_pattern.replace(" ", "").replace("'", "")
                        ignore_match_cids: list[list[str]] = []
                        for char in ignore_phrase:
                            cid = self.cmap_manager.convert_hanzi_to_cid_safe(char)
                            if cid:
                                ignore_match_cids.append([cid])

                        if ignore_match_cids:
                            rclt_2_subtables.append(
                                {
                                    "match": ignore_match_cids,
                                    "apply": [],
                                    "inputBegins": at_pos,
                                    "inputEnds": at_pos + 1,
                                }
                            )

                # Handle normal patterns
                applies: list[ChainingRuleApply] = []
                ats = []

                for i, table in enumerate(pattern_list):
                    if isinstance(table, dict) and table:
                        lookup_name = next(iter(table.values()))
                        if lookup_name:
                            ats.append(i)
                            applies.append({"at": i, "lookup": lookup_name})

                if applies:
                    match_cids: list[list[str]] = []
                    for char in phrase:
                        cid = self.cmap_manager.convert_hanzi_to_cid_safe(char)
                        if cid:
                            match_cids.append([cid])

                    if match_cids:
                        rclt_2_subtables.append(
                            {
                                "match": match_cids,
                                "apply": applies,
                                "inputBegins": min(ats),
                                "inputEnds": max(ats) + 1,
                            }
                        )

    def _make_lookup_order(self) -> None:
        """Set final lookup order."""
        # レガシーコードコメント:
        # > e.g.:
        # > "lookupOrder": [
        # >     "lookup_rclt_0",
        # >     "lookup_rclt_1",
        # >     "lookup_ccmp_2",
        # >     "lookup_single_3"
        # > ]
        # Convert set to sorted list
        self.logger.debug("lookup_order contents: %s", self.lookup_order)
        self.logger.debug(
            "lookup_order types: %s", [type(x) for x in self.lookup_order]
        )

        # Filter to ensure only strings are included
        string_lookups = [x for x in self.lookup_order if isinstance(x, str)]
        self.logger.debug("string_lookups: %s", string_lookups)

        order_list = list(string_lookups)
        order_list.sort()

        self.logger.debug("All lookups in order: %s", order_list)

        # Always include base lookups
        final_order = ["lookup_aalt_0"]

        # Add lookup_aalt_1 if it exists
        if "lookup_aalt_1" in order_list:
            final_order.append("lookup_aalt_1")

        # Add lookup_single_* in order
        lookup_single_list = [
            name for name in order_list if name.startswith("lookup_single_")
        ]
        final_order.extend(lookup_single_list)

        # Add rclt lookups
        final_order.extend(["lookup_rclt_0", "lookup_rclt_1", "lookup_rclt_2"])

        self.logger.debug("Final lookup order: %s", final_order)
        self.gsub_data["lookupOrder"] = final_order

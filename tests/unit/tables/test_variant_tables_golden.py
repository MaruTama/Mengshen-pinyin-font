"""The hanzi glyphs, glyph order, cmap_uvs and GSUB of a small fixture, pinned.

GSUB (rclt, aalt) and cmap_uvs name the variant glyphs that the glyph
generator makes, so the four must agree. The fixture has a hanzi with one
reading, hanzi with several, a hanzi the font lacks, a hanzi whose glyph is not
in the glyf table, and two code points that share one glyph (U+5140 and
U+FA0C in HanSerif). `variant_tables_golden.json` holds what the build made
for it; a change to how the build names or picks the hanzi shows up here.

Regenerate the JSON only for an intended change of the font:
`PYTHONPATH=src python -m tests.unit.tables.test_variant_tables_golden`.
"""

import json
from pathlib import Path
from typing import override

from mengshen.config import FontType, ProjectPaths, style_of
from mengshen.data import CharacterDataManager, MappingDataManager, PhraseTables
from mengshen.data.pinyin_data import PinyinDataManager
from mengshen.font_types import GlyphData, PinyinMappings
from mengshen.generation.hanzi_glyphs import HanziGlyphGenerator
from mengshen.generation.pinyin_glyphs import PinyinMetrics
from mengshen.tables.gsub_table_generator import GSUBTableGenerator
from mengshen.tables.hanzi_variants import build_cmap_uvs, build_glyph_order

GOLDEN = Path(__file__).with_name("variant_tables_golden.json")

# Reading-data order, one reading and several mixed.
READINGS: dict[str, list[str]] = {
    "行": ["xíng", "háng", "hàng", "héng"],
    "一": ["yī"],
    "着": ["zhe", "zháo", "zhuó", "zhāo"],
    "兀": ["wù"],
    "银": ["yín"],
    "背": ["bèi", "bēi"],
    chr(0xFA0C): ["wù", "wū"],  # the same glyph as 兀 in HanSerif
    "中": ["zhōng", "zhòng"],
    "手": ["shǒu"],  # in the cmap, left out of the glyf table below
    chr(0x20000): ["hē"],  # not in the font
}

SINGLE = """\
1, 行, xíng, [~走]
2, 行, háng, [银~|~业|\U00020000~]
3, 行, hàng, [树~子]
2, 着, zháo, [~急]
3, 着, zhuó, [穿~]
"""

MULTI = {
    "lookup_table": {"lookup_multi_0": {"行": "行.ss02", "中": "中.ss02"}},
    "patterns": {"中行": [{"中": "lookup_multi_0"}, {"行": "lookup_multi_0"}]},
}

OVERLAP = {
    "lookup_table": {"lookup_overlap_0": {"着": "着.ss03"}},
    "patterns": {
        "背着手": {
            "ignore": "背 着' 手",
            "pattern": [{"背": None}, {"着": None}, {"手": None}],
        },
        "着手": {"ignore": None, "pattern": [{"着": "lookup_overlap_0"}, {"手": None}]},
    },
}

LETTERS = [{"glyph": "py_alphabet_a", "x": 0, "y": 900, "a": 1, "b": 0, "c": 0, "d": 1}]


class _Readings:
    """The reading data of the fixture."""

    def get_pinyin(self, hanzi: str) -> list[str] | None:
        return READINGS.get(hanzi)

    def get_all_mappings(self) -> PinyinMappings:
        return READINGS


class _PinyinGlyphs(dict):
    """Every pronunciation is drawn with the same letter."""

    def __missing__(self, key: str) -> dict:
        return {"references": LETTERS}

    @override
    def __contains__(self, key: object) -> bool:
        return True


def _phrase_tables(tmp: Path) -> PhraseTables:
    single, multi, overlap = (
        tmp / "single.txt",
        tmp / "multi.json",
        tmp / "overlap.json",
    )
    single.write_text(SINGLE, encoding="utf-8")
    multi.write_text(json.dumps(MULTI, ensure_ascii=False), encoding="utf-8")
    overlap.write_text(json.dumps(OVERLAP, ensure_ascii=False), encoding="utf-8")
    return PhraseTables.load(single, multi, overlap)


def build_tables(tmp: Path) -> dict[str, object]:
    """What the build makes for the fixture, as JSON."""
    template = ProjectPaths().get_temp_json_path("template_main_serif.json")
    mapping = MappingDataManager.from_template(template)
    characters = CharacterDataManager(PinyinDataManager(_Readings()))
    # The order FontBuilder hands the hanzi on in: one reading, then several
    hanzi = [
        *characters.iter_single_pronunciation_characters(),
        *characters.iter_multiple_pronunciation_characters(),
    ]

    glyf: dict[str, GlyphData] = {}
    for char in READINGS:
        cid = mapping.convert_hanzi_to_cid(char)
        if cid and char != "手":
            glyf[cid] = {"advanceWidth": 999, "contours": []}
    one = mapping.convert_hanzi_to_cid("一")
    assert one
    glyf[one] = {"advanceWidth": 1000}

    generator = HanziGlyphGenerator(
        style_of(FontType.SERIF).metadata,
        characters,
        mapping,
        pinyin_generator=None,  # ty: ignore[invalid-argument-type]
    )
    generator.set_pronunciation_glyphs_for_hanzi(_PinyinGlyphs())
    metrics = PinyinMetrics(width=1000, height=1200, vertical_origin=900)
    glyphs = {
        **generator.generate_single_pronunciation_glyphs(glyf, metrics),
        **generator.generate_multiple_pronunciation_glyphs(glyf, metrics),
    }

    gsub = GSUBTableGenerator(
        _phrase_tables(tmp), characters, mapping
    ).generate_gsub_table()
    return {
        "glyphs": glyphs,
        "glyph_order": build_glyph_order(
            [".notdef", one], hanzi, mapping, ["py_alphabet_a"]
        ),
        "cmap_uvs": build_cmap_uvs(hanzi, mapping),
        "gsub": gsub,
    }


def test_the_fixture_builds_the_pinned_tables(tmp_path):
    built = json.loads(json.dumps(build_tables(tmp_path), ensure_ascii=False))

    assert built == json.loads(GOLDEN.read_text(encoding="utf-8"))


def _dump(value: object, depth: int = 0, key: str = "") -> str:
    """JSON with one line per glyph, cmap_uvs entry and lookup."""
    if not isinstance(value, dict) or (depth >= 2 and key != "lookups"):
        return json.dumps(value, ensure_ascii=False)
    pad = " " * (depth + 1)
    items = [
        f"{pad}{json.dumps(k, ensure_ascii=False)}: {_dump(v, depth + 1, k)}"
        for k, v in value.items()
    ]
    return "{\n" + ",\n".join(items) + "\n" + " " * depth + "}"


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        GOLDEN.write_text(_dump(build_tables(Path(tmp))) + "\n", encoding="utf-8")

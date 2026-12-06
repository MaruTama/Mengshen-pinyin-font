"""The cmap of the template font: which glyph a character maps to."""

import orjson
import pytest

from refactored.data import MappingDataManager

CMAP = {"19968": "uni4E00", "34892": "uni884C"}


def test_gives_the_glyph_of_a_character():
    mapping = MappingDataManager(CMAP)

    assert mapping.convert_hanzi_to_cid("一") == "uni4E00"
    assert mapping.has_glyph_for_character("行")


def test_a_character_the_font_lacks_has_no_glyph():
    mapping = MappingDataManager(CMAP)

    assert mapping.convert_hanzi_to_cid("中") is None
    assert not mapping.has_glyph_for_character("中")


@pytest.mark.parametrize("text", ["", "一行"])
def test_text_that_is_not_one_character_has_no_glyph(text):
    assert MappingDataManager(CMAP).convert_hanzi_to_cid(text) is None


def test_reads_the_cmap_of_a_template(tmp_path):
    template = tmp_path / "template_main.json"
    template.write_bytes(orjson.dumps({"cmap": CMAP, "glyf": {}}))

    mapping = MappingDataManager.from_template(template)

    assert mapping.get_cmap_table() == CMAP
    assert mapping.convert_hanzi_to_cid("行") == "uni884C"


def test_a_missing_template_is_reported(tmp_path):
    with pytest.raises(FileNotFoundError):
        MappingDataManager.from_template(tmp_path / "absent.json")


@pytest.mark.parametrize("content", [{"glyf": {}}, {"cmap": ["uni4E00"]}])
def test_a_template_without_a_cmap_table_is_rejected(tmp_path, content):
    template = tmp_path / "template_main.json"
    template.write_bytes(orjson.dumps(content))

    with pytest.raises(RuntimeError, match="cmap"):
        MappingDataManager.from_template(template)

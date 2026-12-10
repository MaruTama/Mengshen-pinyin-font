"""The dumped base font, which a build turns into the pinyin font in place."""

import os
import shutil
import threading
from pathlib import Path

import orjson
import pytest

from mengshen.generation.template_dir import TemplateDir, TemplateGlyphs

HANZI = {"advanceWidth": 1000, "contours": [[[0, 0], [10, 0], [10, 10]]]}
WITH_PINYIN = {"advanceWidth": 1000, "references": [{"glyph": "py_alphabet_a"}]}
LETTER = {"advanceWidth": 400, "contours": [[[0, 0], [5, 0], [5, 5]]]}
BASE = {".notdef": "glyf/_notdef.json", "uni4E00": "glyf/uni4E_00.json"}
LONG_AGO = (1_000_000_000, 1_000_000_000)


@pytest.fixture
def template(tmp_path) -> TemplateDir:
    (tmp_path / "glyf").mkdir()
    (tmp_path / "glyf" / "_notdef.json").write_bytes(orjson.dumps({"advanceWidth": 5}))
    (tmp_path / "glyf" / "uni4E_00.json").write_bytes(orjson.dumps(HANZI))
    (tmp_path / "font.template.json").write_bytes(
        orjson.dumps({"cmap": {"19968": "uni4E00"}, "glyf": BASE})
    )
    return TemplateDir(tmp_path)


def _glyph(template: TemplateDir, path: str) -> dict:
    return orjson.loads((template.root / path).read_bytes())


def _files(template: TemplateDir) -> set[str]:
    return {entry.name for entry in (template.root / "glyf").iterdir()}


def test_the_font_is_read_as_it_was_dumped(template):
    assert template.read_font() == {"cmap": {"19968": "uni4E00"}, "glyf": BASE}


def test_a_glyph_is_read_from_its_file(template):
    glyphs = TemplateGlyphs(template, BASE)

    assert glyphs["uni4E00"] == HANZI
    assert glyphs.get("uni9999") is None
    assert list(glyphs) == [".notdef", "uni4E00"]
    assert len(glyphs) == 2


def test_asking_whether_a_glyph_is_there_reads_no_glyph_file(template):
    (template.root / BASE["uni4E00"]).write_bytes(b"not json")
    glyphs = TemplateGlyphs(template, BASE)

    assert "uni4E00" in glyphs
    assert "uni9999" not in glyphs


def test_a_glyph_read_before_and_after_builds_is_read_as_dumped(template):
    glyphs = TemplateGlyphs(template, BASE)
    assert glyphs["uni4E00"] == HANZI

    for generated in ({"uni4E00": WITH_PINYIN}, {}, {"uni4E00": WITH_PINYIN}):
        template.write_glyphs(BASE, generated)
        assert template.read_glyph(BASE["uni4E00"]) == HANZI
    (template.root / "generated.json").unlink()
    template.write_glyphs(BASE, {"py_b": LETTER})

    assert template.read_glyph(BASE["uni4E00"]) == HANZI
    assert _glyph(template, BASE["uni4E00"]) == HANZI


def test_generated_glyphs_are_written_as_files_the_font_lists(template):
    paths = template.write_glyphs(BASE, {"uni4E00.ss01": WITH_PINYIN, "py_a": LETTER})

    assert paths == {
        **BASE,
        "uni4E00.ss01": "glyf/uni4E_00.ss01.json",
        "py_a": "glyf/py_a.json",
    }
    assert _glyph(template, paths["uni4E00.ss01"]) == WITH_PINYIN
    assert _glyph(template, paths["py_a"]) == LETTER


def test_a_replaced_template_glyph_is_still_read_as_dumped(template):
    template.write_glyphs(BASE, {"uni4E00": WITH_PINYIN})

    assert _glyph(template, BASE["uni4E00"]) == WITH_PINYIN
    assert TemplateGlyphs(template, BASE)["uni4E00"] == HANZI


def test_an_unchanged_glyph_is_not_written_again(template):
    generated = {"uni4E00": WITH_PINYIN, "py_a": LETTER}
    paths = template.write_glyphs(BASE, generated)
    for path in paths.values():
        os.utime(template.root / path, LONG_AGO)

    template.write_glyphs(BASE, {**generated, "py_a": {"advanceWidth": 401}})

    seconds = {
        name: (template.root / path).stat().st_mtime for name, path in paths.items()
    }
    assert seconds["uni4E00"] == LONG_AGO[1]
    assert seconds["py_a"] > LONG_AGO[1]
    assert _glyph(template, paths["py_a"]) == {"advanceWidth": 401}


def test_a_glyph_no_longer_generated_goes_back_to_the_template(template):
    template.write_glyphs(BASE, {"uni4E00": WITH_PINYIN, "py_a": LETTER})

    paths = template.write_glyphs(BASE, {})

    assert paths == BASE
    assert _glyph(template, BASE["uni4E00"]) == HANZI
    assert _files(template) == {"_notdef.json", "uni4E_00.json"}


def test_a_build_that_stopped_half_way_is_undone_by_the_next(template):
    template.write_glyphs(BASE, {"uni4E00": WITH_PINYIN, "py_a": LETTER})
    (template.root / "generated.json").unlink()

    template.write_glyphs(BASE, {"py_b": LETTER})

    assert _glyph(template, BASE["uni4E00"]) == HANZI
    assert _files(template) == {"_notdef.json", "uni4E_00.json", "py_b.json"}


def test_two_glyphs_cannot_share_a_file(template):
    base = {**BASE, "A": "glyf/A_.json"}

    with pytest.raises(ValueError, match=r"a_.*A"):
        template.write_glyphs(base, {"a_": LETTER})


def test_a_glyph_name_that_is_no_file_name_is_refused(template):
    with pytest.raises(ValueError, match="uni4E00/x"):
        template.write_glyphs(BASE, {"uni4E00/x": LETTER})


def test_the_font_for_otfccbuild_is_written_beside_the_dump(template):
    template.write_font({"glyf": BASE, "head": {}})

    assert orjson.loads((template.root / "font.json").read_bytes()) == {
        "glyf": BASE,
        "head": {},
    }
    assert template.read_font() == {"cmap": {"19968": "uni4E00"}, "glyf": BASE}


def test_root_is_the_directory_given(tmp_path):
    assert TemplateDir(tmp_path).root == Path(tmp_path)
    assert TemplateDir(tmp_path).font_template == tmp_path / "font.template.json"


def test_one_build_at_a_time_uses_a_directory(template):
    order = []

    def second_build():
        with TemplateDir(template.root).locked():
            order.append("second")

    with template.locked():
        waiting = threading.Thread(target=second_build)
        waiting.start()
        waiting.join(timeout=0.2)
        order.append("first")
    waiting.join(timeout=5)

    assert order == ["first", "second"]


def test_the_lock_outlives_a_new_dump(template):
    with template.locked():
        shutil.rmtree(template.root)

    with template.locked():
        pass

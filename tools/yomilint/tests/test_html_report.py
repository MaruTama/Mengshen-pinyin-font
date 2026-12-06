"""The HTML report: a summary, the findings, and for a phrase that does not
read as expected the glyphs it should show beside the glyphs it shows."""

import re
from html.parser import HTMLParser
from typing import override

import pytest
from fontmaker import FontPlan
from yomilint.cli import main
from yomilint.font import FontUnderTest

VOID = {"meta", "link", "br", "hr", "img", "input"}


class Balanced(HTMLParser):
    """Checks that every tag that opens closes, in order."""

    def __init__(self):
        super().__init__()
        self.stack = []
        self.errors = []

    @override
    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append(tag)

    @override
    def handle_startendtag(self, tag, attrs):
        """`<use ... />`: opens and closes at once."""

    @override
    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"unexpected </{tag}> after {self.stack[-3:]}")
        else:
            self.stack.pop()


def html_of(built, capsys, *extra):
    code = main(
        [
            "check",
            str(built.font),
            "--spec",
            str(built.spec),
            "--format",
            "html",
            *extra,
        ]
    )
    return code, capsys.readouterr().out


def cells(out, row):
    """The `<div class="cell ...">` tags of one row ('expected'/'actual')."""
    section = re.search(rf'<section class="row {row}">(.*?)</section>', out, re.S)
    assert section, f"no {row} row"
    return re.findall(r'<div class="(cell(?: [^"]*)?)"', section.group(1))


def test_a_good_font_has_a_summary_and_no_drawing(project, capsys):
    built = project()
    code, out = html_of(built, capsys)
    assert code == 0
    assert out.lstrip().lower().startswith("<!doctype html>")
    assert str(built.font) in out
    assert "0 errors" in out
    assert "<svg" not in out


def test_the_summary_counts_each_check(project, capsys):
    built = project(plan=FontPlan(with_rclt=False, with_aalt=False))
    code, out = html_of(built, capsys)
    assert code == 1
    assert "context/phrase" in out
    assert "select/aalt-covers-readings" in out
    assert re.search(r"<td>context/phrase</td><td>1</td>", out)


def test_a_phrase_that_fails_shows_what_it_should_and_does_read(project, capsys):
    built = project(plan=FontPlan(with_rclt=False))
    _, out = html_of(built, capsys)
    expected, actual = cells(out, "expected"), cells(out, "actual")
    # 着手: 着 is the one that differs, 手 is the same.
    assert len(expected) == len(actual) == 2
    assert ["diff" in c for c in expected] == [True, False]
    assert ["diff" in c for c in actual] == [True, False]
    # Not by colour alone: the readings are written.
    assert "zhuó" in out
    assert "zhe" in out
    assert "<path" in out
    assert "<use" in out


def test_the_same_glyph_is_defined_once(project, capsys):
    built = project(plan=FontPlan(with_rclt=False))
    _, out = html_of(built, capsys)
    ids = re.findall(r'<path id="([^"]+)"', out)
    assert ids
    assert len(ids) == len(set(ids))
    # 手 is drawn in both rows through one definition.
    uses = re.findall(r'<use href="#([^"]+)"', out)
    assert len(uses) > len(set(uses))
    for used in uses:
        assert used in ids


def test_a_reading_no_glyph_shows_is_said_so(project, capsys):
    # The glyph for zhuó exists but nothing leads to it.
    built = project(
        plan=FontPlan(with_rclt=False, with_aalt=False, with_selectors=False)
    )
    _, out = html_of(built, capsys)
    expected = cells(out, "expected")
    assert ["missing" in c for c in expected] == [True, False]
    assert "no glyph for this reading" in out


def test_the_page_is_well_formed(project, capsys):
    built = project(plan=FontPlan(with_rclt=False, with_aalt=False))
    _, out = html_of(built, capsys)
    parser = Balanced()
    parser.feed(out)
    parser.close()
    assert parser.errors == []
    assert parser.stack == []


def test_the_page_fetches_nothing(project, capsys):
    built = project(plan=FontPlan(with_rclt=False))
    _, out = html_of(built, capsys)
    assert not re.findall(r"https?://", out)
    assert not re.search(r"@import|<link|<script|<img|url\(", out)


def test_the_page_follows_the_colour_scheme_and_fits_a_phone(project, capsys):
    built = project(plan=FontPlan(with_rclt=False))
    _, out = html_of(built, capsys)
    assert "prefers-color-scheme: dark" in out
    assert 'name="viewport"' in out
    assert "flex-wrap" in out


def test_a_phrase_from_the_dictionary_is_escaped(project, capsys):
    built = project(phrases=["<script>alert(1)</script>: a/b"])
    _, out = html_of(built, capsys)
    assert "<script>" not in out
    assert "alert(1)</script>" not in out
    assert "&lt;script&gt;" in out


def test_the_font_path_is_escaped(project, tmp_path, capsys):
    built = project()
    odd = tmp_path / "a<b>&c.ttf"
    odd.write_bytes(built.font.read_bytes())
    code = main(["check", str(odd), "--spec", str(built.spec), "--format", "html"])
    out = capsys.readouterr().out
    assert code == 0
    assert "a<b>" not in out
    assert "a&lt;b&gt;&amp;c.ttf" in out


def test_a_glyph_name_is_escaped(project, capsys):
    built = project(plan=FontPlan(with_rclt=False))
    name = b"uni7740.ss02"
    evil = b"<u>x</u>ss02"
    assert len(name) == len(evil)
    data = built.font.read_bytes()
    assert data.count(name) == 1
    built.font.write_bytes(data.replace(name, evil))
    _, out = html_of(built, capsys)
    assert "<u>x</u>" not in out
    assert "&lt;u&gt;x&lt;/u&gt;" in out
    # The id is a safe form, not the name.
    assert not re.search(r'id="[^"]*[<>&][^"]*"', out)


def test_a_font_that_cannot_draw_still_gets_the_words(project, capsys, monkeypatch):
    built = project(plan=FontPlan(with_rclt=False))
    monkeypatch.setattr(FontUnderTest, "glyph_path", lambda self, name: None)
    _, out = html_of(built, capsys)
    assert "<path" not in out
    assert "zhuó" in out
    assert "zhe" in out
    assert ["diff" in c for c in cells(out, "expected")] == [True, False]


def test_a_phrase_that_does_not_shape_one_glyph_per_character(
    project, capsys, monkeypatch
):
    built = project(plan=FontPlan(with_rclt=False))
    real = FontUnderTest.shape_placed
    monkeypatch.setattr(
        FontUnderTest, "shape_placed", lambda self, text: real(self, text)[:1]
    )
    _, out = html_of(built, capsys)
    # The glyphs it gives are drawn as they are, with no position compared.
    assert len(cells(out, "actual")) == 1
    assert not any("diff" in c for c in cells(out, "actual"))
    assert not any("diff" in c for c in cells(out, "expected"))
    assert "1 glyph(s) for 2 characters" in out


def test_a_phrase_that_cannot_be_compared_has_no_drawing(project, capsys):
    # Two characters, three readings: nothing to draw.
    built = project(phrases=["着手: zhuó/shǒu/x"])
    _, out = html_of(built, capsys)
    assert "has 2 characters and 3 readings" in out
    assert "<svg" not in out


def test_known_findings_are_counted_not_listed(project, tmp_path, capsys):
    built = project(plan=FontPlan(with_rclt=False))
    known = tmp_path / "known.json"
    main(["baseline", str(built.font), "--spec", str(built.spec), "-o", str(known)])
    capsys.readouterr()
    code, out = html_of(built, capsys, "--baseline", str(known))
    assert code == 0
    assert "1 known" in out
    assert "<svg" not in out


def test_a_long_list_is_cut_at_the_limit_and_the_rest_counted(project, capsys):
    built = project(plan=FontPlan(with_rclt=False))
    code, out = html_of(built, capsys, "--limit", "0")
    assert code == 1
    assert "and 1 more" in out
    assert "<svg" not in out


def test_every_failing_phrase_is_drawn_by_default(project, capsys):
    phrases = ["着手: zhuó/shǒu", "着手: zhuó/shǒu"]
    built = project(plan=FontPlan(with_rclt=False), phrases=phrases)
    _, out = html_of(built, capsys)
    assert len(re.findall(r'<section class="row actual">', out)) == 2


def test_html_of_several_fonts_is_refused(project, capsys):
    built = project()
    code = main(
        [
            "check",
            str(built.font),
            str(built.font),
            "--spec",
            str(built.spec),
            "--format",
            "html",
        ]
    )
    assert code == 2
    assert "one font" in capsys.readouterr().err


@pytest.mark.parametrize("limit", ["-1", "x"])
def test_a_limit_that_is_not_a_count_is_refused(project, limit):
    built = project()
    with pytest.raises(SystemExit):
        main(["check", str(built.font), "--spec", str(built.spec), "--limit", limit])


def test_text_uses_the_limit_too(project, capsys):
    built = project(plan=FontPlan(with_rclt=False))
    main(["check", str(built.font), "--spec", str(built.spec), "--limit", "0"])
    assert "and 1 more" in capsys.readouterr().out


def test_the_page_draws_what_the_check_saw_not_a_second_shaping(project, monkeypatch):
    # The page shows what the check judged: it does not shape the text again.
    from yomilint.html_report import as_html
    from yomilint.runner import build_context, run_checks
    from yomilint.spec import load_spec

    built = project(plan=FontPlan(with_rclt=False))
    context = build_context(built.font, load_spec(built.spec))
    findings = run_checks(context)

    def shaped_again(text):
        raise AssertionError("shaped again")

    monkeypatch.setattr(context.font, "shape_placed", shaped_again)
    out = as_html(str(built.font), findings, 0, (), context)
    assert ["diff" in c for c in cells(out, "actual")] == [True, False]


def to_cff(path):
    """Rewrites the font at `path` with its outlines in a CFF table."""
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.t2CharStringPen import T2CharStringPen
    from fontTools.ttLib import TTFont, newTable

    font = TTFont(str(path))
    glyphs = font.getGlyphSet()
    order = font.getGlyphOrder()
    charstrings = {}
    for name in order:
        # fontTools annotates the glyph set as a dict; a _TTGlyphSet works.
        pen = T2CharStringPen(
            glyphs[name].width,
            glyphs,  # ty: ignore[invalid-argument-type]
        )
        glyphs[name].draw(pen)
        charstrings[name] = pen.getCharString()
    del font["glyf"], font["loca"]
    font.sfntVersion = "OTTO"
    builder = FontBuilder(font=font)
    builder.isTTF = False
    builder.setupCFF("Test", {"FullName": "Test"}, charstrings, {})
    font["maxp"] = newTable("maxp")
    font["maxp"].tableVersion = 0x00005000
    font["maxp"].numGlyphs = len(order)
    font.save(str(path))


def test_a_cff_font_is_drawn_too(project, capsys):
    built = project(plan=FontPlan(with_rclt=False), kind="names")
    to_cff(built.font)
    from fontTools.ttLib import TTFont

    assert "CFF " in TTFont(str(built.font))
    assert "glyf" not in TTFont(str(built.font))
    code = main(
        ["check", str(built.font), "--spec", str(built.spec), "--format", "html"]
    )
    out = capsys.readouterr().out
    assert code == 1
    assert "context/phrase" in out
    assert ["diff" in c for c in cells(out, "expected")] == [True, False]
    assert ["diff" in c for c in cells(out, "actual")] == [True, False]
    paths = re.findall(r'<path id="g\d+" d="([^"]*)"', out)
    assert paths
    assert all("M" in d for d in paths)

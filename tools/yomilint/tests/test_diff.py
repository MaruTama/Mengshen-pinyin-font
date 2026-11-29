"""`yomilint diff OLD NEW`: what changed between two builds of a font."""

import json
from pathlib import Path

import pytest
from conftest import Project
from fontmaker import FontPlan
from yomilint.cli import main
from yomilint.diff import compare_fonts


def pair(tmp_path: Path, old: FontPlan, new: FontPlan):
    """An old and a new font that share one spec (the new project's)."""
    (tmp_path / "old").mkdir()
    (tmp_path / "new").mkdir()
    before = Project(tmp_path / "old", plan=old)
    after = Project(tmp_path / "new", plan=new)
    return before.font, after.font, after.spec


def diff(tmp_path: Path, old: FontPlan, new: FontPlan):
    before, after, spec = pair(tmp_path, old, new)
    return compare_fonts(before, after, spec)


# ---- nothing changed -------------------------------------------------------


def test_the_same_font_has_no_difference(tmp_path):
    result = diff(tmp_path, FontPlan(), FontPlan())
    assert not result.has_changes()
    assert result.changed_readings == []
    assert result.added_chars == [] and result.removed_chars == []
    assert result.phrases == []
    assert result.glyphs.added == [] and result.glyphs.removed == []
    assert result.glyphs.old_lookups == result.glyphs.new_lookups


# ---- default readings --------------------------------------------------------


def test_only_the_default_reading_of_one_character_changes(tmp_path):
    result = diff(tmp_path, FontPlan(), FontPlan(shown={("一", 1): "yí"}))
    assert [(c.char, c.old, c.new) for c in result.changed_readings] == [
        ("一", ("yī",), ("yí",))
    ]
    assert result.phrases == []
    # The new reading needs a letter glyph the old font has not.
    assert result.glyphs.added == ["py_alphabet_i2"]
    assert result.glyphs.removed == []
    assert result.has_changes()


def test_a_character_only_the_new_font_maps_is_added(tmp_path):
    extra = FontPlan()
    extra.readings["好"] = ["hǎo"]
    result = diff(tmp_path, FontPlan(), extra)
    assert result.added_chars == ["好"]
    assert result.removed_chars == []
    assert result.changed_readings == []


def test_a_character_only_the_old_font_maps_is_removed(tmp_path):
    extra = FontPlan()
    extra.readings["好"] = ["hǎo"]
    result = diff(tmp_path, extra, FontPlan())
    assert result.removed_chars == ["好"]
    assert result.added_chars == []


# ---- phrases -------------------------------------------------------------------


def test_a_phrase_that_starts_failing_is_a_regression(tmp_path):
    result = diff(tmp_path, FontPlan(), FontPlan(with_rclt=False))
    assert [(p.text, p.kind) for p in result.phrases] == [("着手", "pass->fail")]
    change = result.phrases[0]
    assert change.expected == ["zhuó", "shǒu"]
    assert change.old == ("zhuó", "shǒu")
    assert change.new == ("zhe", "shǒu")
    assert result.changed_readings == []


def test_a_phrase_that_starts_passing_is_fixed(tmp_path):
    result = diff(tmp_path, FontPlan(with_rclt=False), FontPlan())
    assert [(p.text, p.kind) for p in result.phrases] == [("着手", "fail->pass")]


def test_a_failing_phrase_that_reads_otherwise_is_changed(tmp_path):
    old = FontPlan(with_rclt=False)
    new = FontPlan(with_rclt=False, shown={("手", 1): "shōu"})
    result = diff(tmp_path, old, new)
    kinds = {p.text: p.kind for p in result.phrases}
    assert kinds == {"着手": "fail->fail", "背着手": "pass->fail"}


def test_a_phrase_with_a_character_missing_from_one_font_is_a_change(tmp_path):
    result = diff(tmp_path, FontPlan(), FontPlan(unmapped=["手"]))
    change = {p.text: p for p in result.phrases}["着手"]
    assert change.kind == "pass->fail"
    assert change.new is None


# ---- glyphs --------------------------------------------------------------------


def test_added_glyphs_are_counted_and_named(tmp_path):
    result = diff(tmp_path, FontPlan(), FontPlan(padding_glyphs=3))
    glyphs = result.glyphs
    assert glyphs.new_count - glyphs.old_count == 3
    assert glyphs.added == ["pad00000", "pad00001", "pad00002"]
    assert glyphs.removed == []
    assert result.changed_readings == [] and result.phrases == []
    assert glyphs.old_lookups == glyphs.new_lookups
    assert result.has_changes()


def test_removed_glyphs_are_named(tmp_path):
    result = diff(tmp_path, FontPlan(padding_glyphs=2), FontPlan())
    assert result.glyphs.removed == ["pad00000", "pad00001"]
    assert result.glyphs.added == []


def test_the_lookup_count_of_each_font_is_reported(tmp_path):
    result = diff(tmp_path, FontPlan(), FontPlan(with_rclt=False))
    assert result.glyphs.new_lookups < result.glyphs.old_lookups
    assert result.glyphs.added == [] and result.glyphs.removed == []


def test_a_font_without_gsub_has_no_lookup_count(tmp_path):
    plain = FontPlan(with_rclt=False, with_aalt=False)
    result = diff(tmp_path, plain, plain)
    assert result.glyphs.old_lookups is None and result.glyphs.new_lookups is None
    assert not result.has_changes()


# ---- command line --------------------------------------------------------------


def run_diff(tmp_path, old, new, *extra):
    before, after, spec = pair(tmp_path, old, new)
    return main(["diff", str(before), str(after), "--spec", str(spec), *extra])


def test_a_difference_alone_exits_zero(tmp_path, capsys):
    code = run_diff(tmp_path, FontPlan(), FontPlan(with_rclt=False))
    out = capsys.readouterr().out
    assert code == 0
    assert "pass->fail" in out and "着手" in out


def test_exit_code_option_exits_one_on_a_difference(tmp_path, capsys):
    code = run_diff(tmp_path, FontPlan(), FontPlan(with_rclt=False), "--exit-code")
    assert code == 1


def test_exit_code_option_exits_zero_without_a_difference(tmp_path, capsys):
    assert run_diff(tmp_path, FontPlan(), FontPlan(), "--exit-code") == 0
    assert "no difference" in capsys.readouterr().out


def test_text_lists_each_kind_of_change(tmp_path, capsys):
    new = FontPlan(shown={("一", 1): "yí"}, padding_glyphs=2)
    new.readings["好"] = ["hǎo"]
    run_diff(tmp_path, FontPlan(), new)
    out = capsys.readouterr().out
    assert "一" in out and "yī" in out and "yí" in out
    assert "好" in out
    assert "pad00000" in out


def test_text_shows_only_the_first_names_with_limit(tmp_path, capsys):
    run_diff(tmp_path, FontPlan(), FontPlan(padding_glyphs=5), "--limit", "2")
    out = capsys.readouterr().out
    assert "pad00001" in out and "pad00002" not in out
    assert "3 more" in out


def test_json_has_the_three_parts(tmp_path, capsys):
    new = FontPlan(with_rclt=False, shown={("一", 1): "yí"}, padding_glyphs=1)
    run_diff(tmp_path, FontPlan(), new, "--format", "json")
    report = json.loads(capsys.readouterr().out)
    assert report["summary"]["changed_readings"] == 1
    assert report["summary"]["phrases"] == 1
    assert report["default_readings"]["changed"] == [
        {"char": "一", "old": ["yī"], "new": ["yí"]}
    ]
    phrase = report["phrases"][0]
    assert phrase["text"] == "着手" and phrase["kind"] == "pass->fail"
    assert phrase["old"] == ["zhuó", "shǒu"] and phrase["new"] == ["zhe", "shǒu"]
    assert report["glyphs"]["added"] == ["py_alphabet_i2", "pad00000"]
    assert report["glyphs"]["old_count"] + 2 == report["glyphs"]["new_count"]


def test_json_summary_tells_a_changed_lookup_count(tmp_path, capsys):
    run_diff(tmp_path, FontPlan(), FontPlan(with_rclt=False), "--format", "json")
    report = json.loads(capsys.readouterr().out)
    assert report["summary"]["lookups_changed"] is True


def test_json_summary_tells_an_unchanged_lookup_count(tmp_path, capsys):
    run_diff(tmp_path, FontPlan(), FontPlan(), "--format", "json")
    report = json.loads(capsys.readouterr().out)
    assert report["summary"]["lookups_changed"] is False


def test_a_glyph_of_a_phrase_is_resolved_once(tmp_path, monkeypatch):
    from yomilint import diff as module
    from yomilint.checks import Context

    before, after, spec = pair(tmp_path, FontPlan(), FontPlan())
    asked = []
    real = Context.reading

    def counting(self, glyph):
        asked.append((id(self), glyph))
        return real(self, glyph)

    monkeypatch.setattr(Context, "reading", counting)
    module.compare_fonts(before, after, spec)
    assert len(asked) == len(set(asked))


def test_a_font_that_cannot_be_read_exits_two(tmp_path, capsys):
    before, after, spec = pair(tmp_path, FontPlan(), FontPlan())
    broken = tmp_path / "broken.ttf"
    broken.write_bytes(b"not a font")
    assert main(["diff", str(before), str(broken), "--spec", str(spec)]) == 2
    assert "yomilint:" in capsys.readouterr().err


def test_a_missing_font_exits_two(tmp_path, capsys):
    before, after, spec = pair(tmp_path, FontPlan(), FontPlan())
    missing = tmp_path / "missing.ttf"
    assert main(["diff", str(missing), str(after), "--spec", str(spec)]) == 2


def test_a_spec_that_cannot_be_used_exits_two(tmp_path, capsys):
    before, after, spec = pair(tmp_path, FontPlan(), FontPlan())
    spec.write_text(spec.read_text(encoding="utf-8").replace("pinyin", "klingon"))
    assert main(["diff", str(before), str(after), "--spec", str(spec)]) == 2
    assert "klingon" in capsys.readouterr().err


def test_a_negative_limit_is_refused(tmp_path):
    before, after, spec = pair(tmp_path, FontPlan(), FontPlan())
    args = ["diff", str(before), str(after), "--spec", str(spec), "--limit", "-1"]
    with pytest.raises(SystemExit):
        main(args)


def test_reading_a_glyph_does_not_decode_the_outline_of_its_character(tmp_path):
    # Decoding every outline of a big font is most of the running time.
    from yomilint.font import FontUnderTest

    before, _, _ = pair(tmp_path, FontPlan(), FontPlan())
    font = FontUnderTest(before)
    glyph = font.glyph_for("手")
    parts = font.parts(glyph)
    assert parts
    table = font.tt["glyf"]
    simple = [p.glyph for p in parts]
    assert all(hasattr(table.glyphs[name], "data") for name in simple)

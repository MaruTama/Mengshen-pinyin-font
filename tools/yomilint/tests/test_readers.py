from pathlib import Path

from fontmaker import write_dictionary, write_phrases
from yomilint.readers import Phrase, read_dictionary, read_phrases
from yomilint.spec import load_spec


def test_dictionary_lists_readings_with_the_default_first(tmp_path: Path):
    path = write_dictionary(tmp_path / "d.txt", {"着": ["zhe", "zhuó"], "一": ["yī"]})
    assert read_dictionary(path, "mengshen") == {"着": ["zhe", "zhuó"], "一": ["yī"]}


def test_dictionary_skips_blank_lines_and_comments(tmp_path: Path):
    path = tmp_path / "d.txt"
    path.write_text("# a comment\n\nU+4E00: yī  #一\n", encoding="utf-8")
    assert read_dictionary(path, "mengshen") == {"一": ["yī"]}


def test_phrases_give_one_reading_per_character(tmp_path: Path):
    path = write_phrases(tmp_path / "p.txt", ["背离: bèi/lí"])
    assert read_phrases(path, "mengshen") == [Phrase("背离", ["bèi", "lí"], 1)]


def test_a_line_may_hold_a_phrase_and_its_exceptions(tmp_path: Path):
    path = write_phrases(
        tmp_path / "p.txt", ["# note", "着手: zhuó/shǒu, 背着手: bèi/zhe/shǒu"]
    )
    assert read_phrases(path, "mengshen") == [
        Phrase("着手", ["zhuó", "shǒu"], 2),
        Phrase("背着手", ["bèi", "zhe", "shǒu"], 2),
    ]


def test_phrases_skip_blank_lines_and_heading_comments(tmp_path: Path):
    path = tmp_path / "phrases.txt"
    path.write_text(
        "# 見出し\n\n着手: zhuó/shǒu\n\n# 次の見出し\n背着手: bèi/zhe/shǒu\n",
        encoding="utf-8",
    )
    assert read_phrases(path, "mengshen") == [
        Phrase("着手", ["zhuó", "shǒu"], 3),
        Phrase("背着手", ["bèi", "zhe", "shǒu"], 6),
    ]


def test_the_mengshen_spec_reads_the_single_phrase_table():
    spec = load_spec(Path(__file__).resolve().parent.parent / "mengshen.toml")
    assert [source.path.name for source in spec.phrases] == ["phrases.txt"]
    phrases = read_phrases(spec.phrases[0].path, spec.phrases[0].format)
    texts = {phrase.text for phrase in phrases}
    assert {"着手", "背着手", "轴子", "大轴子", "压轴子", "参差"} <= texts

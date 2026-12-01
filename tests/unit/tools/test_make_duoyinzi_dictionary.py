# -*- coding: utf-8 -*-
"""tools/make_duoyinzi_dictionary.py のテスト。

docs/DUOYINZI_DICTIONARY.md は 3 つの語句表から生成する。コミット済みの文書が
生成結果と一致することを確かめて、表と文書のずれを防ぐ。
"""

import importlib.util
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SCRIPT = PROJECT_ROOT / "tools" / "make_duoyinzi_dictionary.py"
DOC = PROJECT_ROOT / "docs" / "DUOYINZI_DICTIONARY.md"
PHRASE_DIR = PROJECT_ROOT / "res" / "phonics" / "duo_yin_zi"

# make_pattern_table.py の出力（order, 字, 読み, [パターン]）
OUTPUT_ONE = (
    "1, 阿, ā, [~托品]\n"
    "2, 阿, ē, [~谀]\n"
    "1, 背, bèi, [~着手|~离]\n"
    "2, 背, bēi, [~手|大~]\n"
)
# 語句表。勾搭 は出力に無い（規則が要らない）
PATTERN_ONE = (
    "阿托品: ā/tuō/pǐn\n阿谀: ē/yú\n背着手: bèi/zhe/shǒu\n"
    "背离: bèi/lí\n背手: bēi/shǒu\n大背: dà/bēi\n勾搭: gōu/dā\n"
)
PATTERN_TWO = "占卜: zhān/bǔ\n刨子: bào/zǐ\n"
EXCEPTIONAL = "轴子: zhóu/zǐ\n大轴子: dà/zhòu/zi\n压轴子: yā/zhòu/zi\n"
# 読みの並び（先頭が既定の読み）。上の語句が 1 字置換・複数字置換・重なり語句に分かれる並びにする
READINGS = {
    "阿": "ā,ē",
    "托": "tuō",
    "品": "pǐn",
    "谀": "yú",
    "背": "bèi,bēi",
    "着": "zhe,zháo",
    "手": "shǒu",
    "离": "lí",
    "大": "dà,dài",
    "勾": "gōu,gòu",
    "搭": "dā",
    "占": "zhàn,zhān",
    "卜": "bo,bǔ",
    "刨": "páo,bào",
    "子": "zi,zǐ",
    "轴": "zhóu,zhòu",
    "压": "yā",
    "沟": "gōu",
    "通": "tōng",
}
MAPPING = "".join(f"U+{ord(c):04X}: {r}  #{c}\n" for c, r in READINGS.items())


def _load_module():
    spec = importlib.util.spec_from_file_location("make_duoyinzi_dictionary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def gen():
    return _load_module()


def _make_root(
    root: Path, one=PATTERN_ONE, two=PATTERN_TWO, exc=EXCEPTIONAL, out=OUTPUT_ONE
):
    (root / "outputs").mkdir(parents=True)
    (root / "outputs" / "duoyinzi_pattern_one.txt").write_text(out, encoding="utf-8")
    (root / "outputs" / "merged-mapping-table.txt").write_text(
        MAPPING, encoding="utf-8"
    )
    phrase_dir = root / "res" / "phonics" / "duo_yin_zi"
    phrase_dir.mkdir(parents=True)
    # 1 つの語句表。見出しと空行を混ぜる（振り分けは読みの数で決まる）
    source = f"# heading\n{two}\n{one}\n# exceptional\n{exc}"
    (phrase_dir / "phrases.txt").write_text(source, encoding="utf-8")
    (root / "docs").mkdir()
    return root


@pytest.fixture
def fixture_root(tmp_path):
    return _make_root(tmp_path)


def _rows(text: str, start: str, end: str):
    section = text.split(start)[1].split(end)[0]
    return [ln for ln in section.splitlines() if ln.startswith("|")]


class TestRender:
    def test_title_and_generated_note(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        assert text.splitlines()[0] == "# DUOYINZI_DICTIONARY"
        assert (
            "tools/make_duoyinzi_dictionary.py"
            in text.split("## Single substitution")[0]
        )

    def test_sections_in_order(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        heads = [ln for ln in text.splitlines() if ln.startswith("## ")]
        assert heads == [
            "## Single substitution",
            "## Multi substitution",
            "## Overlapping phrases",
            "## References",
        ]

    def test_pattern_one_follows_output_table(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        assert _rows(text, "## Single substitution", "### Phrases without") == [
            "|Number|hanzi|pinyin|phrase|",
            "|---:|:---|:---|:---|",
            "|1|阿|ā|阿托品|",
            "||阿|ē|阿谀|",
            "|2|背|bèi|背着手, 背离|",
            "||背|bēi|背手, 大背|",
        ]

    def test_phrases_without_rule_listed_in_table_order(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        assert _rows(text, "### Phrases without", "## Multi substitution") == [
            "|Number|phrase|pinyin|",
            "|---:|:---|:---|",
            "|1|勾搭|gōu/dā|",
        ]

    def test_unparsable_output_line_fails_loudly(self, gen, tmp_path):
        root = _make_root(tmp_path, out="1, 阿, ā\n")
        with pytest.raises(ValueError, match="1, 阿, ā"):
            gen.generate(root)

    def test_pattern_two_in_file_order(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        assert _rows(text, "## Multi substitution", "## Overlapping phrases") == [
            "|Number|phrase|pinyin|",
            "|---:|:---|:---|",
            "|1|占卜|zhān/bǔ|",
            "|2|刨子|bào/zǐ|",
        ]

    def test_exceptional_affected_and_affecting(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        assert _rows(text, "## Overlapping phrases", "## References") == [
            "|Number|be affected phrase|affect phrase|",
            "|---:|:---|:---|",
            "|1|轴子: zhóu/zǐ|大轴子: dà/zhòu/zi, 压轴子: yā/zhòu/zi|",
        ]

    def test_every_phrase_appears(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        for phrase in [
            "阿托品",
            "阿谀",
            "背着手",
            "背手",
            "勾搭",
            "占卜",
            "刨子",
            "轴子",
        ]:
            assert phrase in text

    def test_ends_with_single_newline(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        assert text.endswith("\n") and not text.endswith("\n\n")


class TestDeterminism:
    def test_same_input_same_output(self, gen, fixture_root):
        assert gen.generate(fixture_root) == gen.generate(fixture_root)

    def test_follows_source_order(self, gen, tmp_path):
        one = PATTERN_ONE + "沟通: gōu/tōng\n"
        text = gen.generate(_make_root(tmp_path, one=one))
        assert text.index("勾搭") < text.index("沟通")
        # 出力の順は語句表の順に依らない（1 字置換は出力の順）
        assert text.index("阿托品") < text.index("背着手")


class TestCheckMode:
    def test_write_then_check_passes(self, gen, fixture_root):
        assert gen.main(["--root", str(fixture_root)]) == 0
        doc = fixture_root / "docs" / "DUOYINZI_DICTIONARY.md"
        assert doc.read_text(encoding="utf-8") == gen.generate(fixture_root)
        assert gen.main(["--root", str(fixture_root), "--check"]) == 0

    def test_check_fails_on_modified_doc(self, gen, fixture_root, capsys):
        gen.main(["--root", str(fixture_root)])
        doc = fixture_root / "docs" / "DUOYINZI_DICTIONARY.md"
        doc.write_text(doc.read_text(encoding="utf-8") + "extra\n", encoding="utf-8")
        before = doc.read_text(encoding="utf-8")
        capsys.readouterr()
        assert gen.main(["--root", str(fixture_root), "--check"]) == 1
        assert "DUOYINZI_DICTIONARY.md" in capsys.readouterr().out
        assert doc.read_text(encoding="utf-8") == before  # 書き換えない

    def test_check_fails_when_doc_missing(self, gen, fixture_root):
        assert gen.main(["--root", str(fixture_root), "--check"]) == 1
        assert not (fixture_root / "docs" / "DUOYINZI_DICTIONARY.md").exists()


class TestCommittedDocument:
    def test_committed_doc_matches_generator(self, gen):
        expected = gen.generate(PROJECT_ROOT)
        actual = DOC.read_text(encoding="utf-8")
        assert actual == expected, (
            "docs/DUOYINZI_DICTIONARY.md is stale: "
            "run `python tools/make_duoyinzi_dictionary.py`"
        )

    def test_every_phrase_in_tables_appears_in_doc(self):
        doc = DOC.read_text(encoding="utf-8")
        missing = []
        text = (PHRASE_DIR / "phrases.txt").read_text(encoding="utf-8")
        for line in text.splitlines():
            if ": " in line and not line.startswith("#"):
                phrase = line.split(": ", 1)[0]
                if phrase not in doc:
                    missing.append(phrase)
        assert missing == []

    def test_every_output_row_appears_under_its_char_and_reading(self, gen):
        text = DOC.read_text(encoding="utf-8")
        section = text.split("## Single substitution")[1].split("### Phrases without")[
            0
        ]
        rows = {}
        for line in section.splitlines():
            if line.startswith("|") and not line.startswith("|---"):
                cells = line.split("|")[1:-1]
                rows[(cells[1], cells[2])] = cells[3].split(", ")
        lines = (PROJECT_ROOT / "outputs" / "duoyinzi_pattern_one.txt").read_text(
            encoding="utf-8"
        )
        for line in lines.splitlines():
            _, char, reading, patterns = line.split(", ", 3)
            for pattern in patterns.strip("[]").split("|"):
                assert pattern.replace("~", char) in rows[(char, reading)], line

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

# 字 → 読み（先頭が既定の読み）
MAPPING = {
    "阿": ["ā", "ē"],
    "背": ["bèi", "bēi"],
    "托": ["tuō"],
    "品": ["pǐn"],
    "谀": ["yú"],
    "着": ["zhe", "zhuó", "zháo"],
    "手": ["shǒu"],
    "占": ["zhān"],
    "卜": ["bǔ"],
    "刨": ["páo", "bào"],
    "子": ["zǐ", "zi"],
    "轴": ["zhóu", "zhòu"],
    "大": ["dà"],
    "压": ["yā"],
}

PATTERN_ONE = "阿托品: ā/tuō/pǐn\n背着手: bèi/zhe/shǒu\n阿谀: ē/yú\n背手: bēi/shǒu\n"
PATTERN_TWO = "占卜: zhān/bǔ\n刨子: bào/zǐ\n"
EXCEPTIONAL = "轴子: zhóu/zǐ, 大轴子: dà/zhòu/zi, 压轴子: yā/zhòu/zi\n"


def _load_module():
    spec = importlib.util.spec_from_file_location("make_duoyinzi_dictionary", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def gen():
    return _load_module()


def _make_root(root: Path, one=PATTERN_ONE, two=PATTERN_TWO, exc=EXCEPTIONAL):
    (root / "outputs").mkdir(parents=True)
    lines = [
        f"U+{ord(c):04X}: {','.join(r)}  # {c}\n" for c, r in sorted(MAPPING.items())
    ]
    (root / "outputs" / "merged-mapping-table.txt").write_text(
        "".join(lines), encoding="utf-8"
    )
    phrase_dir = root / "res" / "phonics" / "duo_yin_zi"
    phrase_dir.mkdir(parents=True)
    (phrase_dir / "phrase_of_pattern_one.txt").write_text(one, encoding="utf-8")
    (phrase_dir / "phrase_of_pattern_two.txt").write_text(two, encoding="utf-8")
    (phrase_dir / "phrase_of_exceptional_pattern.txt").write_text(exc, encoding="utf-8")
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
        assert "tools/make_duoyinzi_dictionary.py" in text.split("## pattern 1")[0]

    def test_sections_in_order(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        heads = [ln for ln in text.splitlines() if ln.startswith("## ")]
        assert heads == [
            "## pattern 1",
            "## pattern 2",
            "## Exceptional pattern",
            "## References",
        ]

    def test_pattern_one_grouped_by_character_and_reading(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        assert _rows(text, "## pattern 1", "## pattern 2") == [
            "|Number|hanzi|pinyin|phrase|",
            "|---:|:---|:---|:---|",
            # 置き換わる字が 0 個の語句は、最初の多音字の既定の読みに入る
            "|1|阿|ā|阿托品|",
            "||阿|ē|阿谀|",
            "|2|背|bèi|背着手|",
            "||背|bēi|背手|",
        ]

    def test_pattern_two_in_file_order(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        assert _rows(text, "## pattern 2", "## Exceptional pattern") == [
            "|Number|phrase|pinyin|",
            "|---:|:---|:---|",
            "|1|占卜|zhān/bǔ|",
            "|2|刨子|bào/zǐ|",
        ]

    def test_exceptional_affected_and_affecting(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        assert _rows(text, "## Exceptional pattern", "## References") == [
            "|Number|be affected phrase|affect phrase|",
            "|---:|:---|:---|",
            "|1|轴子: zhóu/zǐ|大轴子: dà/zhòu/zi, 压轴子: yā/zhòu/zi|",
        ]

    def test_every_phrase_appears(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        for phrase in ["阿托品", "阿谀", "背着手", "背手", "占卜", "刨子", "轴子"]:
            assert phrase in text

    def test_ends_with_single_newline(self, gen, fixture_root):
        text = gen.generate(fixture_root)
        assert text.endswith("\n") and not text.endswith("\n\n")


class TestDeterminism:
    def test_same_input_same_output(self, gen, fixture_root):
        assert gen.generate(fixture_root) == gen.generate(fixture_root)

    def test_follows_source_order(self, gen, tmp_path):
        reversed_one = "\n".join(reversed(PATTERN_ONE.splitlines())) + "\n"
        root = _make_root(tmp_path, one=reversed_one)
        text = gen.generate(root)
        assert text.index("背手") < text.index("阿谀")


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
        for name in (
            "phrase_of_pattern_one.txt",
            "phrase_of_pattern_two.txt",
            "phrase_of_exceptional_pattern.txt",
        ):
            text = (PHRASE_DIR / name).read_text(encoding="utf-8")
            for line in text.splitlines():
                for item in line.split(", "):
                    if ": " in item:
                        phrase = item.split(": ", 1)[0]
                        if phrase not in doc:
                            missing.append(phrase)
        assert missing == []

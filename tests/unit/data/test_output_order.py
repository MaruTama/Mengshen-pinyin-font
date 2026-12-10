"""生成物（duoyinzi_single / multi / overlap）の順が phrases.txt の行の順に
依らないことのテスト。

順の規則:

- single と multi: 語が長い順、同じ長さなら語の文字コード順
- overlap: 族の中は長い語が先（同じ長さは文字コード順）。族どうしは
  「族の最長の語」を同じ規則で並べる
"""

import random
from pathlib import Path

import pytest

from mengshen.phonics import make_pattern_table, phrase_source

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SOURCE_FILE = PROJECT_ROOT / "res" / "phonics" / "duo_yin_zi" / "phrases.txt"
MAPPING_FILE = PROJECT_ROOT / "outputs" / "merged-mapping-table.txt"

TABLE = {
    "着": ["zháo", "zhù", "zhāo", "zhuó", "zhe", "zhuo"],
    "手": ["shǒu"],
    "背": ["bèi", "bēi"],
    "轴": ["zhóu", "zhòu", "zhú"],
    "子": ["zǐ", "zi"],
    "大": ["dà", "dài", "tài"],
    "压": ["yā", "yà"],
    "阿": ["ā", "ē", "à", "á", "ǎ", "a"],
    "谀": ["yú"],
    "参": ["cān", "shēn", "cēn", "sān"],
    "差": ["chà", "chā", "chāi", "cī", "cuō"],
    "得": ["dé", "de", "děi"],
    "起": ["qǐ"],
    "禁": ["jìn", "jīn"],
}

LINES = [
    "阿谀: ē/yú",
    "着手: zhuó/shǒu",
    "背着手: bèi/zhe/shǒu",
    "轴子: zhóu/zǐ",
    "大轴子: dà/zhòu/zi",
    "压轴子: yā/zhòu/zi",
    "得起: dé/qǐ",  # 禁得起 と 得 の読みが食い違うので族になる
    "禁得起: jīn/de/qǐ",
    "参差: cēn/cī",
    "差参: chā/shēn",
    "背着: bēi/zhe",
]


@pytest.fixture(scope="module")
def ps():
    return phrase_source


@pytest.fixture(scope="module")
def mpt(ps):
    return make_pattern_table


def texts(items):
    return [p.text for p in items]


def rule_key(text):
    return (-len(text), text)


class TestClassifyOrder:
    @pytest.mark.parametrize("seed", range(6))
    def test_classification_does_not_depend_on_the_line_order(self, ps, seed):
        lines = LINES[:]
        random.Random(seed).shuffle(lines)
        result = ps.classify(ps.parse_phrases("\n".join(lines) + "\n"), TABLE)
        base = ps.classify(ps.parse_phrases("\n".join(LINES) + "\n"), TABLE)
        assert texts(result.single) == texts(base.single)
        assert texts(result.multi) == texts(base.multi)
        assert [texts(f) for f in result.overlap] == [texts(f) for f in base.overlap]

    def test_single_and_multi_are_longest_first_then_by_code_point(self, ps):
        items = ps.parse_phrases(
            "\n".join(
                [
                    "阿谀: ē/yú",
                    "参差: cēn/cī",
                    "差参: chā/shēn",
                    "背着: bēi/zhe",
                    "阿谀谀: ē/yú/yú",
                ]
            )
            + "\n"
        )
        result = ps.classify(items, TABLE)
        for group in (result.single, result.multi):
            assert texts(group) == sorted(texts(group), key=rule_key)
        assert texts(result.single)[0] == "阿谀谀"

    def test_families_are_ordered_by_their_longest_phrase(self, ps):
        items = ps.parse_phrases("\n".join(LINES) + "\n")
        result = ps.classify(items, TABLE)
        assert [texts(f) for f in result.overlap] == [
            ["压轴子", "大轴子", "轴子"],
            ["禁得起", "得起"],
            ["背着手", "着手", "背着"],
        ]
        heads = [f[0].text for f in result.overlap]
        assert heads == sorted(heads, key=rule_key)

    def test_equal_length_members_of_a_family_follow_code_point_order(self, ps):
        for lines in (
            ["大轴子: dà/zhòu/zi", "压轴子: yā/zhòu/zi", "轴子: zhóu/zǐ"],
            ["轴子: zhóu/zǐ", "压轴子: yā/zhòu/zi", "大轴子: dà/zhòu/zi"],
        ):
            result = ps.classify(ps.parse_phrases("\n".join(lines) + "\n"), TABLE)
            assert [texts(f) for f in result.overlap] == [["压轴子", "大轴子", "轴子"]]


class TestGeneratedOutputs:
    def build(self, mpt, ps, lines):
        phrases = ps.parse_phrases("\n".join(lines) + "\n")
        return mpt.build_outputs(ps.classify(phrases, mpt.PINYIN_MAPPING_TABLE))

    @pytest.fixture(autouse=True)
    def real_table(self, mpt, ps):
        saved = mpt.PINYIN_MAPPING_TABLE
        mpt.PINYIN_MAPPING_TABLE = ps.load_reading_table(MAPPING_FILE)
        yield
        mpt.PINYIN_MAPPING_TABLE = saved

    def real_lines(self):
        return [
            line
            for line in SOURCE_FILE.read_text(encoding="utf-8").split("\n")
            if line.strip() and not line.startswith("#")
        ]

    def test_reversed_source_gives_identical_outputs(self, mpt, ps):
        lines = self.real_lines()
        assert self.build(mpt, ps, lines) == self.build(mpt, ps, lines[::-1])

    @pytest.mark.parametrize("seed", range(3))
    def test_shuffled_source_gives_identical_outputs(self, mpt, ps, seed):
        lines = self.real_lines()
        shuffled = lines[:]
        random.Random(seed).shuffle(shuffled)
        assert self.build(mpt, ps, lines) == self.build(mpt, ps, shuffled)

    def test_main_writes_identical_files_for_a_reordered_source(self, mpt, tmp_path):
        lines = self.real_lines()
        outputs = {}
        for name, order in (("a", lines), ("b", lines[::-1])):
            source = tmp_path / f"{name}.txt"
            source.write_text("\n".join(order) + "\n", encoding="utf-8")
            out_dir = tmp_path / f"out_{name}"
            out_dir.mkdir()
            code = mpt.main(
                [
                    "--source",
                    str(source),
                    "--mapping",
                    str(MAPPING_FILE),
                    "--out-dir",
                    str(out_dir),
                ]
            )
            assert code == 0
            outputs[name] = {p.name: p.read_bytes() for p in sorted(out_dir.iterdir())}
        assert set(outputs["a"]) == {
            "duoyinzi_single.txt",
            "duoyinzi_multi.json",
            "duoyinzi_overlap.json",
        }
        assert outputs["a"] == outputs["b"]

    def test_main_scans_the_containments_once(self, mpt, ps, monkeypatch, tmp_path):
        """含み合いの走査（語句の数の 2 乗）は 1 回の生成で 1 回だけ。"""
        calls = []
        scan = ps.containment_pairs

        def counting(phrases):
            calls.append(len(phrases))
            return scan(phrases)

        monkeypatch.setattr(ps, "containment_pairs", counting)
        code = mpt.main(["--mapping", str(MAPPING_FILE), "--out-dir", str(tmp_path)])
        assert code == 0
        assert len(calls) == 1

    def test_committed_outputs_match_the_source(self, mpt, ps):
        phrases = ps.load_phrases(SOURCE_FILE)
        generated = mpt.build_outputs(ps.classify(phrases, mpt.PINYIN_MAPPING_TABLE))
        for name, text in generated.items():
            committed = (PROJECT_ROOT / "outputs" / name).read_text(encoding="utf-8")
            assert committed == text, name

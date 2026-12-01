# -*- coding: utf-8 -*-
"""duoyinzi pattern テーブルと merged-mapping-table.txt の読み順整合性テスト。

規約: ssNN = merged-mapping-table.txt の読みリストの readings[NN-1]
（glyph_manager.py と同じ。ss01 = 標準読み = readings[0]）

- duoyinzi_pattern_one.txt の order 列は「読みの index + 1」でなければならない
- duoyinzi_exceptional_pattern.json の ss 番号も現行読み順に一致しなければならない
"""

import importlib
import json
import os
import re
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SCRIPTS_DIR = PROJECT_ROOT / "res" / "phonics" / "duo_yin_zi" / "scripts"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"


def load_mapping_table():
    """outputs/merged-mapping-table.txt を {漢字: [読み,...]} で読み込む。"""
    table = {}
    with open(OUTPUTS_DIR / "merged-mapping-table.txt", encoding="utf-8") as f:
        for line in f:
            str_unicode = line.split(":")[0]
            hanzi = chr(int(str_unicode[2:], 16))
            pinyins = line.split(" ")[1].split(",")
            table[hanzi] = pinyins
    return table


@pytest.fixture(scope="module")
def mapping_table():
    return load_mapping_table()


@pytest.fixture(scope="module")
def make_pattern_table_module():
    """スクリプトを import する（相対パス依存のため cwd を切り替える）。"""
    old_cwd = os.getcwd()
    os.chdir(SCRIPTS_DIR)
    sys.path.insert(0, str(SCRIPTS_DIR))
    try:
        module = importlib.import_module("make_pattern_table")
        yield module
    finally:
        sys.path.remove(str(SCRIPTS_DIR))
        os.chdir(old_cwd)


class TestExportPatternOneTable:
    """export_pattern_one_table の order 番号付けの単体テスト。"""

    def test_order_uses_true_reading_index(
        self, make_pattern_table_module, monkeypatch, tmp_path
    ):
        """パターンの無い読みを飛ばしても order は読みの index + 1 になる。

        例: 着 = [zháo, zhù, zhāo, zhuó, zhe, zhuo] で zhù にパターンが
        無い場合、zhāo は 2 ではなく 3（= index 2 + 1）でなければならない。
        """
        mpt = make_pattern_table_module
        fake_mapping = {"着": ["zháo", "zhù", "zhāo", "zhuó", "zhe", "zhuo"]}
        monkeypatch.setattr(mpt, "PINYIN_MAPPING_TABLE", fake_mapping)

        pattern_table = {
            "着": {
                "pinyin": fake_mapping["着"],
                "patterns": {
                    "zháo": ["~急"],
                    "zhāo": ["没~了"],
                    "zhuó": ["~陆"],
                    "zhe": ["穿~"],
                },
            }
        }
        out_file = tmp_path / "pattern_one.txt"
        mpt.export_pattern_one_table(pattern_table, str(out_file))

        lines = out_file.read_text(encoding="utf-8").splitlines()
        orders = {}
        for line in lines:
            order, hanzi, pinyin, _ = line.split(", ", 3)
            orders[pinyin] = int(order)

        assert orders == {"zháo": 1, "zhāo": 3, "zhuó": 4, "zhe": 5}


class TestCompressPatternOneTable:
    """compress_pattern_one_table: 読みが 1 種類だけの漢字の扱い。"""

    FAKE_MAPPING = {
        "个": ["ge", "gè", "gě"],
        "别": ["bié", "biè"],
        "累": ["lèi", "léi"],
    }

    def _table(self):
        return {
            "个": {
                "pinyin": self.FAKE_MAPPING["个"],
                "patterns": {"gè": ["~别"]},
            },
            "别": {
                "pinyin": self.FAKE_MAPPING["别"],
                "patterns": {"bié": ["个~"], "biè": ["~扭"]},
            },
        }

    def test_nonstandard_only_pattern_is_kept(
        self, make_pattern_table_module, monkeypatch
    ):
        """標準でない読み（个 の gè）だけのパターンは表に残す。

        消すと 个别 が標準の読み ge で描かれ、規則が失われる。
        """
        mpt = make_pattern_table_module
        monkeypatch.setattr(mpt, "PINYIN_MAPPING_TABLE", self.FAKE_MAPPING)

        result = mpt.compress_pattern_one_table(self._table())

        assert result["个"]["patterns"] == {"gè": ["~别"]}

    def test_partner_standard_pattern_does_not_absorb_it(
        self, make_pattern_table_module, monkeypatch
    ):
        """残した語句を、相手（别）の標準の読みのパターンへ移さない。"""
        mpt = make_pattern_table_module
        monkeypatch.setattr(mpt, "PINYIN_MAPPING_TABLE", self.FAKE_MAPPING)
        table = self._table()
        table["别"]["patterns"] = {"bié": ["~扭"], "biè": ["~字"]}

        result = mpt.compress_pattern_one_table(table)

        assert result["别"]["patterns"]["bié"] == ["~扭"]

    def test_standard_only_pattern_is_moved_to_partner(
        self, make_pattern_table_module, monkeypatch
    ):
        """標準の読みだけのパターンは従来どおり相手へ移して表から外す。"""
        mpt = make_pattern_table_module
        monkeypatch.setattr(mpt, "PINYIN_MAPPING_TABLE", self.FAKE_MAPPING)
        table = {
            "累": {
                "pinyin": self.FAKE_MAPPING["累"],
                "patterns": {"lèi": ["~别"]},
            },
            "别": {
                "pinyin": self.FAKE_MAPPING["别"],
                "patterns": {"bié": ["~扭"], "biè": ["~字"]},
            },
        }

        result = mpt.compress_pattern_one_table(table)

        assert "累" not in result
        assert "累~" in result["别"]["patterns"]["bié"]


OUTPUT_NAMES = (
    "duoyinzi_pattern_one.txt",
    "duoyinzi_pattern_two.json",
    "duoyinzi_exceptional_pattern.json",
)
SOURCE_FILE = PROJECT_ROOT / "res" / "phonics" / "duo_yin_zi" / "phrases.txt"


@pytest.fixture(scope="module")
def generated(make_pattern_table_module):
    """phrases.txt から作った 3 つの出力（ファイル名 -> 中身）。"""
    mpt = make_pattern_table_module
    phrases = mpt.phrase_source.load_phrases(SOURCE_FILE)
    return mpt.build_outputs(phrases)


class TestGenerateFromSource:
    """phrases.txt から 3 つの出力を作る。"""

    @pytest.mark.parametrize("name", OUTPUT_NAMES)
    def test_committed_output_equals_fresh_generation(self, generated, name):
        """outputs/ のコミット済みのファイルは、今の phrases.txt から作ったものと同じ。"""
        committed = (OUTPUTS_DIR / name).read_text(encoding="utf-8")
        assert (
            generated[name] == committed
        ), f"outputs/{name} is stale: run make_pattern_table.py"

    def _write_source(self, tmp_path, text):
        path = tmp_path / "phrases.txt"
        path.write_text(text, encoding="utf-8")
        return path

    def test_main_writes_all_outputs(self, make_pattern_table_module, tmp_path):
        source = self._write_source(tmp_path, "# x\n\n阿谀: ē/yú\n参差: cēn/cī\n")
        out_dir = tmp_path / "out"
        out_dir.mkdir()

        status = make_pattern_table_module.main(
            ["--source", str(source), "--out-dir", str(out_dir)]
        )

        assert status == 0
        assert sorted(p.name for p in out_dir.iterdir()) == sorted(OUTPUT_NAMES)

    @pytest.mark.parametrize(
        "text",
        [
            "阿谀: ē/yú\n阿谀: ē/yú\n",  # 重複
            "阿谀: ē/yú\n胶阿谀: jiāo/ē/yú\n",  # パターン 1 の含み合い
            "阿谀: xxx/yú\n",  # 表に無い読み
            "阿谀 ē/yú\n",  # 書式
        ],
        ids=["duplicate", "containment", "unknown-reading", "format"],
    )
    def test_invalid_source_fails_without_writing(
        self, make_pattern_table_module, tmp_path, capsys, text
    ):
        """検査で止まると終了コードは 0 でなく、outputs を 1 つも書かない。"""
        source = self._write_source(tmp_path, text)
        out_dir = tmp_path / "out"
        out_dir.mkdir()

        status = make_pattern_table_module.main(
            ["--source", str(source), "--out-dir", str(out_dir)]
        )

        assert status != 0
        assert list(out_dir.iterdir()) == []
        assert "Error" in capsys.readouterr().out


class TestExceptionalPattern:
    """例外パターンの ss 番号は今の読みの並びに合う。"""

    def test_ss_numbers_match_current_mapping_table(self, generated, mapping_table):
        """着手の 着 は zhuó、轴子の 轴 は zhòu を指す ss 番号であること。"""
        data = json.loads(generated["duoyinzi_exceptional_pattern.json"])

        lookup = data["lookup_table"]["lookup_pattern_20"]
        expected_zhuo_ss = mapping_table["着"].index("zhuó") + 1
        expected_zhou_ss = mapping_table["轴"].index("zhòu") + 1
        assert lookup["着"] == f"着.ss{expected_zhuo_ss:02d}"
        assert lookup["轴"] == f"轴.ss{expected_zhou_ss:02d}"


class TestExceptionalPatternSubstitutions:
    """例外パターンが期待どおりの読みへ替えること（yomilint context/phrase 由来）。"""

    @pytest.fixture
    def exceptional(self, generated):
        return json.loads(generated["duoyinzi_exceptional_pattern.json"])

    @staticmethod
    def _substituted_glyphs(data, phrase):
        """語句の規則が各位置で替えるグリフ名（替えない位置は None）。"""
        glyphs = []
        for entry in data["patterns"][phrase]["pattern"]:
            ((hanzi, lookup_name),) = entry.items()
            glyphs.append(
                data["lookup_table"][lookup_name][hanzi] if lookup_name else None
            )
        return glyphs

    @staticmethod
    def _ss(mapping_table, hanzi, reading):
        return f"{hanzi}.ss{mapping_table[hanzi].index(reading) + 1:02d}"

    def test_beizhuoshou_substitutes_zhe(self, exceptional, mapping_table):
        """背着手 の 着 は zhe のグリフへ替える。"""
        assert self._substituted_glyphs(exceptional, "背着手") == [
            None,
            self._ss(mapping_table, "着", "zhe"),
            None,
        ]

    def test_beizhuoshou_rule_precedes_zhuoshou(self, exceptional):
        """最初に一致した規則だけが働くので 背着手 は 着手 より前に並ぶ。"""
        phrases = list(exceptional["patterns"])
        assert phrases.index("背着手") < phrases.index("着手")

    def test_zhuoshou_has_no_ignore(self, exceptional):
        """背着手 の規則が先に効くので 着手 に ignore は要らない。"""
        assert exceptional["patterns"]["着手"]["ignore"] is None

    @pytest.mark.parametrize("phrase,first", [("大轴子", "大"), ("压轴子", "压")])
    def test_zhouzi_substitutes_zhou_and_zi(
        self, exceptional, mapping_table, phrase, first
    ):
        """大轴子・压轴子 は 轴→zhòu と 子→zi の両方を替える。"""
        assert self._substituted_glyphs(exceptional, phrase) == [
            None,
            self._ss(mapping_table, "轴", "zhòu"),
            self._ss(mapping_table, "子", "zi"),
        ]


class TestGeneratedOutputConsistency:
    """outputs/ の生成済みファイルが現行 mapping table と整合しているか。"""

    def test_pattern_one_orders_match_mapping_table(self, mapping_table):
        """duoyinzi_pattern_one.txt の全行: order == 読みの index + 1。"""
        mismatches = []
        path = OUTPUTS_DIR / "duoyinzi_pattern_one.txt"
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if not line:
                    continue
                order, hanzi, pinyin, _ = line.split(", ", 3)
                expected = mapping_table[hanzi].index(pinyin) + 1
                if int(order) != expected:
                    mismatches.append(
                        f"{hanzi} {pinyin}: order={order}, expected={expected}"
                    )
        assert mismatches == []

    def test_pattern_two_ss_numbers_within_reading_range(self, mapping_table):
        """duoyinzi_pattern_two.json の ssNN が読み数の範囲内であること。"""
        path = OUTPUTS_DIR / "duoyinzi_pattern_two.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        for lookup_name, subs in data["lookup_table"].items():
            for hanzi, glyph in subs.items():
                m = re.fullmatch(re.escape(hanzi) + r"\.ss(\d{2})", glyph)
                assert m, f"{lookup_name}: 不正なグリフ名 {glyph}"
                ss = int(m.group(1))
                assert 2 <= ss <= len(mapping_table[hanzi]), (
                    f"{lookup_name}: {hanzi} の ss{ss:02d} が"
                    f" 読み数 {len(mapping_table[hanzi])} を超過"
                )

    def test_exceptional_pattern_ss_numbers_match_mapping_table(self, mapping_table):
        """duoyinzi_exceptional_pattern.json: 着手→zhuó, 轴子→zhòu。"""
        path = OUTPUTS_DIR / "duoyinzi_exceptional_pattern.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        lookup = data["lookup_table"]["lookup_pattern_20"]
        expected_zhuo_ss = mapping_table["着"].index("zhuó") + 1
        expected_zhou_ss = mapping_table["轴"].index("zhòu") + 1
        assert lookup["着"] == f"着.ss{expected_zhuo_ss:02d}"
        assert lookup["轴"] == f"轴.ss{expected_zhou_ss:02d}"

"""validate_phrase.py（コマンド）のテスト。

終了コード、表示する要約、誤りの出力、--source / --mapping を確かめる。
検査と振り分けそのもの（phrase_source.check / classify など）は
test_phrase_source.py が合成した読みの表で確かめる。

実データに依存するのは test_real_source_passes だけで、コミット済みの
phrases.txt と outputs/merged-mapping-table.txt を読む（書き換えない）。
"""

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SCRIPTS_DIR = PROJECT_ROOT / "res" / "phonics" / "duo_yin_zi" / "scripts"
SOURCE_FILE = PROJECT_ROOT / "res" / "phonics" / "duo_yin_zi" / "phrases.txt"

# 小さな合成の読みの表（--mapping に渡す。先頭の読みが既定）
MAPPING = (
    "U+7740: zháo,zhuó,zhe  #着\n"
    "U+624B: shǒu  #手\n"
    "U+80CC: bèi,bēi  #背\n"
    "U+5947: jī,qí  #奇\n"
    "U+6570: shù,shǔ,shuò  #数\n"
)


@pytest.fixture(scope="module")
def vp():
    sys.path.insert(0, str(SCRIPTS_DIR))
    try:
        import validate_phrase

        yield validate_phrase
    finally:
        sys.path.remove(str(SCRIPTS_DIR))


@pytest.fixture
def mapping(tmp_path):
    path = tmp_path / "mapping.txt"
    path.write_text(MAPPING, encoding="utf-8")
    return path


def write_source(tmp_path, *lines):
    path = tmp_path / "phrases.txt"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


class TestRealSource:
    def test_real_source_passes(self, vp, capsys):
        assert vp.main(["--source", str(SOURCE_FILE)]) == 0
        out = capsys.readouterr().out
        assert "success!" in out
        assert "Error" not in out
        assert "single substitution: " in out
        assert "multi substitution: " in out
        assert "overlapping phrases: 背着手, 着手" in out


class TestSummary:
    def test_prints_counts_and_overlap_families(self, vp, tmp_path, mapping, capsys):
        source = write_source(
            tmp_path,
            "# 見出し",
            "背手: bèi/shǒu",  # 0
            "奇数: qí/shù",  # 1
            "着着: zhe/zhuó",  # 2
            "着手: zhuó/shǒu",
            "背着手: bèi/zhe/shǒu",
        )

        status = vp.main(["--source", str(source), "--mapping", str(mapping)])

        assert status == 0
        assert capsys.readouterr().out.splitlines() == [
            "success!",
            "single substitution: 2 phrases",
            "multi substitution: 1 phrases",
            "overlapping phrases: 背着手, 着手",
        ]

    def test_mapping_option_is_used(self, vp, tmp_path, mapping, capsys):
        """読みの表に無い字は、--mapping で渡した表に従って止まる。"""
        source = write_source(tmp_path, "你手: nǐ/shǒu")

        assert vp.main(["--source", str(source), "--mapping", str(mapping)]) == 1
        assert "你" in capsys.readouterr().out


class TestErrors:
    def test_duplicate_fails_with_non_zero_status(self, vp, tmp_path, mapping, capsys):
        source = write_source(tmp_path, "奇数: qí/shù", "奇数: jī/shù")

        assert vp.main(["--source", str(source), "--mapping", str(mapping)]) == 1
        out = capsys.readouterr().out
        assert out.splitlines()[0] == f"Error: {source}"
        assert "duplicate phrase 奇数" in out
        assert "success!" not in out

    def test_format_error_fails_with_non_zero_status(
        self, vp, tmp_path, mapping, capsys
    ):
        source = write_source(tmp_path, "累累: léiléi")

        assert vp.main(["--source", str(source), "--mapping", str(mapping)]) == 1
        out = capsys.readouterr().out
        assert "Error" in out
        assert "累累" in out

    def test_every_error_is_listed(self, vp, tmp_path, mapping, capsys):
        source = write_source(tmp_path, "奇数: qí/shù", "奇数: jī/shù", "你手: nǐ/shǒu")

        assert vp.main(["--source", str(source), "--mapping", str(mapping)]) == 1
        out = capsys.readouterr().out
        assert "duplicate phrase 奇数" in out
        assert "你" in out

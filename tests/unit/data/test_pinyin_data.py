"""The readings the build takes from outputs/merged-mapping-table.txt."""

from typing import cast

import pytest

from mengshen.config import ProjectPaths
from mengshen.data import PinyinDataManager
from mengshen.data.pinyin_data import MergedMappingPinyinDataSource


@pytest.fixture
def source(tmp_path):
    (tmp_path / "outputs").mkdir()
    (tmp_path / "outputs" / "merged-mapping-table.txt").write_text(
        "U+4E00: yī  #一\nU+4E2D: zhōng,zhòng  #中\n", encoding="utf-8"
    )
    return MergedMappingPinyinDataSource(ProjectPaths(tmp_path))


def test_gives_the_readings_of_a_character(source):
    manager = PinyinDataManager(source)

    assert manager.get_pinyin("中") == ["zhōng", "zhòng"]
    assert manager.get_pinyin("行") is None
    assert manager.get_all_mappings() == {"一": ["yī"], "中": ["zhōng", "zhòng"]}


def test_all_mappings_are_one_read_only_table(source):
    mappings = source.get_all_mappings()

    assert source.get_all_mappings() is mappings
    with pytest.raises(TypeError):
        cast("dict[str, list[str]]", mappings)["行"] = ["xíng"]


def test_a_missing_table_is_reported(tmp_path):
    source = MergedMappingPinyinDataSource(ProjectPaths(tmp_path))

    with pytest.raises(FileNotFoundError, match=r"merged-mapping-table\.txt"):
        source.get_pinyin("中")

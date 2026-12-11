"""Where the files of the project are, and the files of each style."""

from mengshen.config import ProjectPaths


def test_the_directories_are_under_the_root(tmp_path):
    paths = ProjectPaths(tmp_path)

    assert paths.resources_dir == tmp_path / "res"
    assert paths.fonts_dir == tmp_path / "res" / "fonts"
    assert paths.json_temp_dir == tmp_path / "tmp" / "json"
    assert paths.outputs_dir == tmp_path / "outputs"


def test_the_files_of_a_style_are_in_tmp_json(tmp_path):
    paths = ProjectPaths(tmp_path)

    json_dir = tmp_path / "tmp" / "json"
    assert paths.template_dir("serif") == json_dir / "template_serif"
    assert paths.alphabet_file("serif") == json_dir / "alphabet_for_pinyin_serif.json"

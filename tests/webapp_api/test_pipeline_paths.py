"""Per-project template path resolution and legacy fallback."""

import pytest

from webapp.backend.services import pipeline


@pytest.fixture
def scoped_settings(store, tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline.settings, "PROJECTS_DIR", store.projects_dir)
    monkeypatch.setattr(pipeline.settings, "JSON_TEMP_DIR", tmp_path / "shared_json")
    (tmp_path / "shared_json").mkdir()
    return store


class TestTemplatePaths:
    def test_defaults_to_project_scoped_paths(self, scoped_settings):
        project = scoped_settings.create("Test")
        paths = pipeline.template_paths_for(project)
        json_dir = scoped_settings.json_dir(project.id)
        assert paths["template"] == json_dir / "template"
        assert paths["template_main"] == json_dir / "template" / "font.template.json"
        assert paths["alphabet_pinyin"] == json_dir / "alphabet_for_pinyin.json"

    def test_falls_back_to_the_shared_files(self, scoped_settings):
        project = scoped_settings.create("Test")
        style = pipeline.style_for(project)
        legacy = pipeline.settings.JSON_TEMP_DIR / f"template_main_{style}.json"
        legacy.write_text("{}")

        paths = pipeline.template_paths_for(project)
        assert paths["template_main"] == legacy
        # The dumped font and a file with no shared copy stay project-scoped
        json_dir = scoped_settings.json_dir(project.id)
        assert paths["template"] == json_dir / "template"
        assert paths["alphabet_pinyin"].parent == json_dir

    def test_project_file_wins_over_the_shared_one(self, scoped_settings):
        project = scoped_settings.create("Test")
        style = pipeline.style_for(project)
        (pipeline.settings.JSON_TEMP_DIR / f"template_main_{style}.json").write_text(
            "{}"
        )
        template = scoped_settings.json_dir(project.id) / "template"
        template.mkdir(parents=True)
        new_path = template / "font.template.json"
        new_path.write_text("{}")

        assert pipeline.template_paths_for(project)["template_main"] == new_path

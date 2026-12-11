"""A build reports its progress from what FontBuilder logs."""

import logging
from pathlib import Path

import pytest

from mengshen.generation import font_builder
from webapp.backend.schemas import FontRef
from webapp.backend.services import pipeline


class LoggingBuilder:
    """Stands in for FontBuilder: logs one stage the way it does."""

    def __init__(self, **_):
        pass

    def build(self, output_path: Path) -> None:
        logging.getLogger(font_builder.__name__).info("Adding GSUB table...")


@pytest.fixture
def prepared_project(store, tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline.settings, "PROJECTS_DIR", store.projects_dir)
    monkeypatch.setattr(pipeline.settings, "JSON_TEMP_DIR", tmp_path / "shared")
    monkeypatch.setattr(pipeline.settings, "OUTPUTS_DIR", tmp_path / "outputs")
    monkeypatch.setattr(pipeline, "FontBuilder", LoggingBuilder)
    project = store.create("Test")
    project.base_font = FontRef(
        source="builtin:serif", path="base.ttf", original_filename="", sha256=""
    )
    json_dir = pipeline.project_json_dir(project)
    (json_dir / "template").mkdir(parents=True)
    (json_dir / "template" / "font.template.json").write_text("{}")
    (json_dir / "alphabet_for_pinyin.json").write_text("{}")
    return project


@pytest.fixture
def builder_logger():
    """The logger of FontBuilder, put back as it was after the test."""
    logger = logging.getLogger(font_builder.__name__)
    level = logger.level
    yield logger
    logger.setLevel(level)


def test_progress_follows_the_stages_the_font_builder_logs(prepared_project, caplog):
    caplog.set_level(logging.INFO, logger=font_builder.__name__)
    progress = []

    pipeline.run_build(prepared_project, lambda stage, _: progress.append(stage))

    assert progress == ["gsub"]


def test_progress_is_reported_when_the_server_logs_only_warnings(
    prepared_project, builder_logger
):
    # uvicorn leaves the loggers at WARNING, where INFO records are never made
    builder_logger.setLevel(logging.WARNING)
    progress = []

    pipeline.run_build(prepared_project, lambda stage, _: progress.append(stage))

    assert progress == ["gsub"]
    assert builder_logger.level == logging.WARNING

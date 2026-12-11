"""Where the files of the project are."""

from pathlib import Path

# The checkout this package is in
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent


class ProjectPaths:
    """The layout of the project under one root, the checkout by default."""

    def __init__(self, project_root: Path | None = None):
        self.project_root = project_root or PROJECT_ROOT

    @property
    def resources_dir(self) -> Path:
        return self.project_root / "res"

    @property
    def fonts_dir(self) -> Path:
        return self.resources_dir / "fonts"

    @property
    def temp_dir(self) -> Path:
        return self.project_root / "tmp"

    @property
    def json_temp_dir(self) -> Path:
        return self.temp_dir / "json"

    @property
    def outputs_dir(self) -> Path:
        return self.project_root / "outputs"

    def template_dir(self, style: str) -> Path:
        """Where make_template_jsons keeps the dump of the style's base font."""
        return self.json_temp_dir / f"template_{style}"

    def alphabet_file(self, style: str) -> Path:
        """The pinyin letters of the style, as retrieve_latin_alphabet writes them."""
        return self.json_temp_dir / f"alphabet_for_pinyin_{style}.json"

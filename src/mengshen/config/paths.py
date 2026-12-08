"""Simplified path configuration management."""

from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent

RES_DIR = PROJECT_ROOT / "res"
FONTS_DIR = RES_DIR / "fonts"
TEMP_DIR = PROJECT_ROOT / "tmp"
JSON_TEMP_DIR = TEMP_DIR / "json"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"

# Font-specific directories
HAN_SERIF_FONT_DIR = FONTS_DIR / "han-serif"
HANDWRITTEN_FONT_DIR = FONTS_DIR / "handwritten"


class ProjectPaths:
    """Simplified path management for backward compatibility."""

    def __init__(self, project_root: Path | None = None):
        """Initialize project paths."""
        self.project_root = project_root or PROJECT_ROOT

    @property
    def resources_dir(self) -> Path:
        """Resources directory."""
        return self.project_root / "res"

    @property
    def fonts_dir(self) -> Path:
        """Fonts directory."""
        return self.resources_dir / "fonts"

    @property
    def temp_dir(self) -> Path:
        """Temporary directory."""
        return self.project_root / "tmp"

    @property
    def json_temp_dir(self) -> Path:
        """JSON temporary directory."""
        return self.temp_dir / "json"

    @property
    def outputs_dir(self) -> Path:
        """Outputs directory."""
        return self.project_root / "outputs"

    def get_output_path(self, filename: str) -> Path:
        """Get output path for a given filename."""
        return self.outputs_dir / filename

    def get_temp_json_path(self, filename: str) -> Path:
        """Get temp JSON path for a given filename."""
        return self.json_temp_dir / filename


DIR_TEMP = str(JSON_TEMP_DIR)  # Point to json temp dir for backward compatibility

"""The cmap of the template font: which glyph a character maps to."""

from pathlib import Path
from typing import Self

import orjson

from ..font_types import CmapTable


class MappingDataManager:
    """Looks up the glyph of a character in the template font's cmap table."""

    def __init__(self, cmap_table: CmapTable):
        self._cmap_table = cmap_table

    @classmethod
    def from_template(cls, template_path: Path) -> Self:
        """Read the cmap table of a template JSON that otfccdump wrote."""
        if not template_path.exists():
            raise FileNotFoundError(f"Template JSON not found: {template_path}")

        cmap_table = orjson.loads(template_path.read_bytes()).get("cmap")
        if not isinstance(cmap_table, dict):
            raise RuntimeError(f"No cmap table in {template_path}")
        return cls(cmap_table)

    def get_cmap_table(self) -> CmapTable:
        return self._cmap_table

    def convert_hanzi_to_cid(self, hanzi: str) -> str | None:
        """Glyph name of one character, or None when the font lacks it."""
        if len(hanzi) != 1:
            return None
        return self._cmap_table.get(str(ord(hanzi)))

    def has_glyph_for_character(self, hanzi: str) -> bool:
        return self.convert_hanzi_to_cid(hanzi) is not None

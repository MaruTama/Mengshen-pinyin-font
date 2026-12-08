"""The files one font build reads."""

from dataclasses import dataclass, fields
from pathlib import Path


@dataclass(frozen=True)
class BuildInputs:
    """Paths of the template and the phrase tables of one build.

    `template` is the directory of the dumped base font (TemplateDir).
    """

    template: Path
    alphabet_pinyin: Path
    single_table: Path
    multi_table: Path
    overlap_table: Path

    def missing(self) -> list[str]:
        """Each file that does not exist, as `name: path`."""
        named = ((field.name, getattr(self, field.name)) for field in fields(self))
        return [f"{name}: {path}" for name, path in named if not path.exists()]

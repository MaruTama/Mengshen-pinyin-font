"""The base font as `otfccdump --format v2` writes it, and the build's glyphs in it.

The dump is a directory: one JSON for the font and one file per glyph under
`glyf/`. otfccbuild reads glyphs only from that `glyf/`, so a build writes its
glyphs into the dump. To keep the dump usable for the next build:

- `font.template.json` is the font as dumped; a build writes `font.json`,
- a template glyph a build replaces is first moved to `orig/`,
- `generated.json` lists the glyphs the last build wrote, with a hash of each.
  The next build writes only the glyphs whose hash changed. The list is removed
  while a build writes, so a build that stopped half way is undone by the next.

A dump can be shared: several checkouts may link to one. `locked()` lets one
build at a time use it.
"""

import hashlib
import os
import re
from collections.abc import Generator, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import cast, override

try:
    import fcntl
except ImportError:  # Windows: builds are not kept apart there
    fcntl = None

import orjson

from ..font_types import FontData, GlyphData

FONT_TEMPLATE = "font.template.json"
FONT_JSON = "font.json"
GLYPH_DIR = "glyf"
ORIGINAL_DIR = "orig"
GENERATED = "generated.json"

_FILE_NAME_SAFE = re.compile(r"[A-Za-z0-9._-]+")


def glyph_file(glyph_name: str) -> str:
    """The file of a glyph, named as otfcc-rs names it (the UFO convention).

    `_` follows each capital, so two names that differ only in case get
    different files on a file system that ignores case.
    """
    if not _FILE_NAME_SAFE.fullmatch(glyph_name):
        raise ValueError(f"Glyph name cannot be a file name: {glyph_name}")
    stem = "".join(c + "_" if c.isupper() else c for c in glyph_name)
    if stem.startswith("."):
        stem = "_" + stem[1:]
    return f"{GLYPH_DIR}/{stem}.json"


class TemplateDir:
    """One dumped base font."""

    def __init__(self, root: Path):
        # Resolved: a link to a shared dump is locked and emptied as that dump.
        self.root = root.resolve()
        self.font_template = self.root / FONT_TEMPLATE
        self.font_json = self.root / FONT_JSON
        self._originals = self.root / ORIGINAL_DIR
        self._generated = self.root / GENERATED

    @contextmanager
    def locked(self) -> Generator[None]:
        """Hold the directory for one dump or build; another waits.

        The lock file is beside the directory, which a new dump removes.
        """
        lock_path = self.root.with_name(self.root.name + ".lock")
        with open(lock_path, "wb") as lock:
            if fcntl is not None:
                fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def read_font(self) -> FontData:
        """The font as dumped. Its `glyf` maps each glyph name to its file."""
        return cast(FontData, orjson.loads(self.font_template.read_bytes()))

    def write_font(self, font_data: FontData) -> None:
        """Write the font otfccbuild reads from this directory."""
        self.font_json.write_bytes(orjson.dumps(font_data))

    def read_glyph(self, path: str) -> GlyphData:
        """The glyph at `path` as dumped, whether or not a build replaced it."""
        original = self._originals / Path(path).name
        source = original if original.exists() else self.root / path
        return cast(GlyphData, orjson.loads(source.read_bytes()))

    def write_glyphs(
        self, base: Mapping[str, str], generated: Mapping[str, GlyphData]
    ) -> dict[str, str]:
        """Make the glyph files those of the template plus `generated`.

        `base` is the `glyf` of the dumped font. Returns the `glyf` of the
        font to build: `base` and a file for each new glyph.
        """
        paths = _with_new_glyphs(base, generated)
        written = self._take_generated_list(base)
        hashes: dict[str, str] = {}
        for name, glyph in generated.items():
            data = orjson.dumps(glyph)
            hashes[name] = hashlib.blake2b(data, digest_size=16).hexdigest()
            if written.get(name) == hashes[name]:
                continue
            target = self.root / paths[name]
            if name in base:
                self._set_aside(target)
            target.write_bytes(data)
        for name in written.keys() - hashes.keys():
            self._undo(name, base)
        self._generated.write_bytes(orjson.dumps(hashes))
        return paths

    def _take_generated_list(self, base: Mapping[str, str]) -> dict[str, str]:
        """What the last build wrote; nothing, on a clean dump, if that is unknown."""
        try:
            written = cast(dict[str, str], orjson.loads(self._generated.read_bytes()))
        except FileNotFoundError:
            self._restore_dump(base)
            return {}
        self._generated.unlink()
        return written

    def _restore_dump(self, base: Mapping[str, str]) -> None:
        if self._originals.is_dir():
            for original in self._originals.iterdir():
                os.replace(original, self.root / GLYPH_DIR / original.name)
        dumped = {Path(path).name for path in base.values()}
        for entry in os.scandir(self.root / GLYPH_DIR):
            if entry.name not in dumped:
                os.unlink(entry.path)

    def _set_aside(self, glyph_path: Path) -> None:
        original = self._originals / glyph_path.name
        if not original.exists():
            self._originals.mkdir(exist_ok=True)
            os.replace(glyph_path, original)

    def _undo(self, name: str, base: Mapping[str, str]) -> None:
        if name in base:
            target = self.root / base[name]
            os.replace(self._originals / target.name, target)
        else:
            (self.root / glyph_file(name)).unlink(missing_ok=True)


def _with_new_glyphs(
    base: Mapping[str, str], names: Mapping[str, object]
) -> dict[str, str]:
    paths = dict(base)
    owner = {path.casefold(): name for name, path in base.items()}
    for name in names:
        if name in paths:
            continue
        path = glyph_file(name)
        other = owner.setdefault(path.casefold(), name)
        if other != name:
            raise ValueError(f"Glyphs {name} and {other} would share {path}")
        paths[name] = path
    return paths


class TemplateGlyphs(Mapping[str, GlyphData]):
    """The glyphs of a dumped font, each read from its file when first asked for."""

    def __init__(self, template: TemplateDir, paths: Mapping[str, str]):
        self._template = template
        self._paths = paths
        self._read: dict[str, GlyphData] = {}

    @override
    def __getitem__(self, name: str) -> GlyphData:
        if name not in self._read:
            self._read[name] = self._template.read_glyph(self._paths[name])
        return self._read[name]

    @override
    def __contains__(self, name: object) -> bool:
        return name in self._paths

    @override
    def __iter__(self) -> Iterator[str]:
        return iter(self._paths)

    @override
    def __len__(self) -> int:
        return len(self._paths)


def glyph_paths(font_data: FontData) -> dict[str, str]:
    """The `glyf` of a dumped font: glyph name to file."""
    return cast(dict[str, str], font_data["glyf"])

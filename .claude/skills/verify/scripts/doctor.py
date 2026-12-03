#!/usr/bin/env python
"""Read-only check: can this checkout build Mengshen fonts, and are the built
fonts in DIR worth shaping?

    python .claude/skills/verify/scripts/doctor.py [--otfcc-bin DIR] [--fonts DIR ...]

Checks the toolchain (Python, HarfBuzz safe for fonts over 32,768 glyphs,
fontTools, jq, otfcc-rs), whether outputs/merged-mapping-table.txt is current
with overwrite.txt, and for each --fonts DIR (a phrase_check.py build dir):
which commit it was built from, numGlyphs within the 65,535 a maxp can hold,
GSUB parses in fontTools, and 银行 shapes to háng. Prints one PASS/FAIL/INFO
line per check; exits 1 if any FAIL. Run from the repo root. Writes nothing.
"""

# cspell:words uharfbuzz maxp

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess  # nosec B404 - fixed argv lists, no shell
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "reading-triage" / "scripts"))
sys.path.insert(0, str(HERE))
import phrase_check  # noqa: E402

MAX_NUM_GLYPHS = 65535  # maxp.numGlyphs is a uint16
STYLE_FILES = {
    "han_serif": ("han_serif.ttf", "Mengshen-HanSerif.ttf"),
    "handwritten": ("handwritten.ttf", "Mengshen-Handwritten.ttf"),
}
failed = False


def report(status: str, what: str, detail: str = "") -> None:
    global failed
    failed |= status == "FAIL"
    print(f"{status:4} {what}{': ' + detail if detail else ''}")


def check_toolchain(otfcc_bin: str | None, build_needed: bool) -> None:
    v = sys.version_info
    report("PASS" if v >= (3, 11) else "FAIL", "python", f"{v.major}.{v.minor}")
    try:
        import uharfbuzz as hb

        ver = hb.version_string()
        num = tuple(int(p) for p in ver.split(".")[:3])
        bad = phrase_check.UNRELIABLE_FROM <= num < phrase_check.RELIABLE_FROM
        report(
            "FAIL" if bad else "PASS",
            "harfbuzz",
            f"{ver} (uharfbuzz {hb.__version__})"
            + (
                '; mis-shapes fonts over 32,768 glyphs, run `uv pip install --python .venv/bin/python "uharfbuzz>=0.56.3"`'
                if bad
                else ""
            ),
        )
    except ImportError as e:
        report("FAIL", "harfbuzz", f"uharfbuzz not importable ({e})")
    try:
        import fontTools

        report("PASS", "fonttools", fontTools.version)
    except ImportError as e:
        report("FAIL", "fonttools", str(e))
    jq = shutil.which("jq")
    report("PASS" if jq else "FAIL", "jq", jq or "not on PATH")

    d = otfcc_bin or os.environ.get("OTFCC_BIN")
    if not d:
        report(
            "FAIL" if build_needed else "INFO",
            "otfcc-rs",
            "no --otfcc-bin or OTFCC_BIN; get it with "
            'OTFCC_BIN="$(sh .claude/skills/verify/scripts/otfcc.sh)"',
        )
        return
    build = Path(d).expanduser() / "otfccbuild"
    ok = (
        build.exists()
        and subprocess.run(  # nosec B603
            [str(build), "--version"], capture_output=True
        ).returncode
        == 0
    )
    report("PASS" if ok else "FAIL", "otfcc-rs", str(build))


def check_data() -> None:
    stale = phrase_check.stale_lines(Path.cwd())
    report(
        "FAIL" if stale else "PASS",
        "mapping table",
        (
            f"{len(stale)} overwrite.txt lines differ from {phrase_check.MERGED}; regenerate"
            if stale
            else f"{phrase_check.MERGED} matches overwrite.txt"
        ),
    )


def check_fonts(font_dir: Path) -> None:
    from fontTools.ttLib import TTFont
    from shape import shape_rows

    info = font_dir / "info.json"
    if info.exists():
        meta = json.loads(info.read_text(encoding="utf-8"))
        report("INFO", f"{font_dir} built from", f"{meta['src']} {meta['sha']}")
    for style, names in STYLE_FILES.items():
        path = next((font_dir / n for n in names if (font_dir / n).exists()), None)
        if path is None:
            report("INFO", f"{font_dir} {style}", "not built")
            continue
        tt = TTFont(str(path), lazy=True)
        n = tt["maxp"].numGlyphs
        report(
            "PASS" if n <= MAX_NUM_GLYPHS else "FAIL",
            f"{path.name} glyphs",
            f"{n}, spare {MAX_NUM_GLYPHS - n}",
        )
        try:
            lookups = len(tt["GSUB"].table.LookupList.Lookup)
            report("PASS", f"{path.name} GSUB", f"{lookups} lookups parse")
        except Exception as e:  # any parse error means a broken GSUB
            report("FAIL", f"{path.name} GSUB", f"fontTools cannot parse it ({e})")
        shaper = phrase_check.Shaper(path, {})
        got = [r["reading"] for r in shape_rows(shaper, "银行")]
        report(
            "PASS" if got == ["yín", "háng"] else "FAIL",
            f"{path.name} 银行",
            "/".join(str(g) for g in got),
        )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--otfcc-bin", help="dir with otfcc-rs otfccbuild (or $OTFCC_BIN)")
    ap.add_argument("--fonts", action="append", default=[], help="build dir to check")
    args = ap.parse_args(argv)
    check_toolchain(args.otfcc_bin, build_needed=not args.fonts)
    check_data()
    for d in args.fonts:
        check_fonts(Path(d))
    print("RESULT:", "FAIL" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

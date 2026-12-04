#!/usr/bin/env python
"""Shape text with HarfBuzz on built Mengshen fonts and print the pinyin a
reader sees above each character.

    python .claude/skills/verify/scripts/shape.py --font F.ttf [--font G.ttf] \\
        TEXT [TEXT ...] [--expect TEXT=py/py/...] [--out rows.json]

TEXT may spell a variation selector as {U+E01E2}. Each row is one cluster
(a character plus any selector after it): its text, glyph names, and the
reading decoded from the glyph's py_alphabet_* components (null when the glyph
shows no pinyin, e.g. after {U+E01E0}). Rows go to stdout as JSON, and to
--out when given.

--expect TEXT=r1/r2/... shapes TEXT too and compares every cluster with the
reading at the same position ("-" for no pinyin). Exit 1 if any expectation
fails on any font, 2 on bad input.

Reuses Shaper and the HarfBuzz version guard from
.claude/skills/reading-triage/scripts/phrase_check.py (uharfbuzz >= 0.56.3).
"""

# cspell:words uharfbuzz

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "reading-triage" / "scripts")
)
from phrase_check import Shaper  # noqa: E402

ESCAPE = re.compile(r"\{U\+([0-9A-Fa-f]{4,6})\}")


def unescape(text: str) -> str:
    return ESCAPE.sub(lambda m: chr(int(m.group(1), 16)), text)


def label(text: str) -> str:
    """Spell selectors back as {U+XXXX} so rows stay readable."""
    return "".join(
        f"{{U+{ord(c):04X}}}" if 0xE0100 <= ord(c) <= 0xE01EF else c for c in text
    )


def shape_rows(shaper: Shaper, text: str) -> list[dict]:
    buf = shaper.hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    shaper.hb.shape(shaper.font, buf, {})
    infos = buf.glyph_infos
    starts = sorted({i.cluster for i in infos})
    # clusters are UTF-32 offsets for add_str; a cluster ends where the next begins
    bounds = dict(zip(starts, starts[1:] + [len(text)]))
    rows: dict[int, dict] = {}
    for info in infos:
        name = shaper.order[info.codepoint]
        row = rows.setdefault(
            info.cluster,
            {
                "text": label(text[info.cluster : bounds[info.cluster]]),
                "glyphs": [],
                "reading": None,
            },
        )
        row["glyphs"].append(name)
        if row["reading"] is None:
            row["reading"] = shaper.reading_of(name)
    return [rows[c] for c in starts]


def parse_expect(spec: str) -> tuple[str, list[str | None]]:
    if "=" not in spec:
        sys.exit(f"--expect needs TEXT=r1/r2/...: {spec!r}")
    text, readings = spec.split("=", 1)
    want = [
        None if r == "-" else unicodedata.normalize("NFC", r)
        for r in readings.split("/")
    ]
    return unescape(text), want


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--font", action="append", required=True, help="built .ttf")
    ap.add_argument("text", nargs="*", help="text to shape ({U+XXXX} escapes)")
    ap.add_argument("--expect", action="append", default=[], metavar="TEXT=r/r")
    ap.add_argument("--out", help="also write the JSON rows here")
    args = ap.parse_args(argv)

    expects = [parse_expect(e) for e in args.expect]
    texts = [unescape(t) for t in args.text] + [t for t, _ in expects]
    if not texts:
        ap.error("give TEXT or --expect")

    results, failures = [], 0
    for font in args.font:
        shaper = Shaper(Path(font), {})  # exits on an unreliable HarfBuzz
        shaped = {t: shape_rows(shaper, t) for t in texts}
        for t in texts:
            results.append(
                {
                    "font": Path(font).name,
                    "glyph_count": shaper.num_glyphs,
                    "text": label(t),
                    "rows": shaped[t],
                }
            )
        for t, want in expects:
            got = [r["reading"] for r in shaped[t]]
            ok = got == want
            failures += not ok
            print(
                f"{'PASS' if ok else 'FAIL'} {Path(font).name} {label(t)} "
                f"want={'/'.join(w or '-' for w in want)} "
                f"got={'/'.join(g or '-' for g in got)}",
                file=sys.stderr,
            )

    payload = json.dumps(results, ensure_ascii=False, indent=1)
    print(payload)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(payload + "\n", encoding="utf-8")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

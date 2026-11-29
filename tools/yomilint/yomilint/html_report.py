"""Findings as one self-contained HTML page.

For a phrase that does not read as expected the page draws, side by side, the
glyphs the font shows and the glyphs it should show. The outlines are inline
SVG paths: each glyph is defined once and used where it is drawn, so the page
stays small although the font has tens of thousands of glyphs, and nothing
is fetched from anywhere.

Everything that comes from the font, the dictionary or the phrases is
escaped; a glyph name is never used as an id (a glyph's number is).
"""

from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from .checks import CHECKS, Context, Finding, shown
from .report import summary

# The phrases of one check drawn before the rest are only counted.
DEFAULT_LIMIT = 100
PHRASE_CHECK = "context/phrase"


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


@dataclass(frozen=True)
class Cell:
    """One glyph of a row, or the hole where the glyph for a reading is
    missing."""

    char: str
    glyph: Optional[str]
    reading: Optional[str]
    advance: int
    x_offset: int = 0
    y_offset: int = 0
    differs: bool = False
    missing: bool = False


@dataclass(frozen=True)
class PhraseView:
    text: str
    expected: List[Cell]
    actual: List[Cell]
    wanted: List[str]
    got: List[Optional[str]]
    comparable: bool


def _glyph_for_reading(context: Context, char: str, reading: str) -> Optional[str]:
    """The first glyph the font can show for `char` that reads `reading`:
    the default one, a variation sequence's, or an alternate of `aalt`."""
    for glyph in context.glyphs_of(char):
        if context.reading(glyph) == reading:
            return glyph
    return None


def phrase_view(context: Context, text: str) -> Optional[PhraseView]:
    """What the phrase `text` should show and what it shows, or None when
    there is nothing to draw (no readings to match its characters, or a
    character the font does not have)."""
    font = context.font
    for item in context.phrases:
        if item.text != text:
            continue
        wanted = [context.profile.normalize(r) for r in item.readings]
        if len(wanted) != len(text):
            continue
        if any(font.glyph_for(c) is None for c in text):
            continue
        placed = context.failed_phrases.get(text) or font.shape_placed(text)
        got = [context.reading(p.glyph) for p in placed]
        if got == wanted:
            continue
        # One glyph for each character: only then is a position a character.
        comparable = len(placed) == len(text)
        actual = [
            Cell(
                text[i] if comparable else "",
                p.glyph,
                got[i],
                p.x_advance,
                p.x_offset,
                p.y_offset,
                differs=comparable and got[i] != wanted[i],
            )
            for i, p in enumerate(placed)
        ]
        expected: List[Cell] = []
        for i, char in enumerate(text):
            glyph = _glyph_for_reading(context, char, wanted[i])
            default = font.glyph_for(char)
            shape = glyph if glyph is not None else default
            expected.append(
                Cell(
                    char,
                    glyph,
                    wanted[i],
                    font.advance(shape) if shape is not None else 0,
                    differs=comparable and got[i] != wanted[i],
                    missing=glyph is None,
                )
            )
        return PhraseView(text, expected, actual, wanted, got, comparable)
    return None


class Drawing:
    """The glyphs drawn so far, each defined once."""

    def __init__(self, context: Context) -> None:
        self.font = context.font
        self.low, self.high = self.font.vertical_extent()
        self._ids: Dict[str, Optional[str]] = {}
        self._paths: List[Tuple[str, str]] = []

    def glyph_id(self, glyph: str) -> Optional[str]:
        """The id of `glyph`'s definition, defining it on first use; None
        when it cannot be drawn or draws nothing."""
        if glyph not in self._ids:
            path = self.font.glyph_path(glyph)
            if not path:
                self._ids[glyph] = None
            else:
                number = self.font.tt.getGlyphID(glyph)
                self._ids[glyph] = f"g{number}"
                self._paths.append((f"g{number}", path))
        return self._ids[glyph]

    def definitions(self) -> str:
        if not self._paths:
            return ""
        paths = "".join(f'<path id="{i}" d="{esc(d)}"/>' for i, d in self._paths)
        return (
            '<svg class="defs" width="0" height="0" aria-hidden="true" '
            f'focusable="false"><defs>{paths}</defs></svg>'
        )

    def svg(self, cell: Cell, label: str) -> str:
        """The picture of one cell: its glyph where the shaping puts it."""
        width = max(cell.advance, 1)
        height = max(self.high - self.low, 1)
        frame = f'viewBox="0 {-self.high} {width} {height}"'
        style = f'style="--r:{width / height:.4f}"'
        head = f'<svg class="g" {style} {frame} role="img" aria-label="{esc(label)}">'
        if cell.missing or cell.glyph is None:
            hole = (
                f'<rect class="hole" x="{width * 0.06:.0f}" '
                f'y="{-self.high + height * 0.06:.0f}" '
                f'width="{width * 0.88:.0f}" height="{height * 0.88:.0f}"/>'
            )
            return f"{head}{hole}</svg>"
        glyph_id = self.glyph_id(cell.glyph)
        if glyph_id is None:
            return f"{head}</svg>"
        place = f"translate({cell.x_offset} {-cell.y_offset}) scale(1 -1)"
        return f'{head}<use href="#{glyph_id}" transform="{place}"/></svg>'


def _cell_html(cell: Cell, drawing: Drawing) -> str:
    classes = ["cell"]
    if cell.differs:
        classes.append("diff")
    if cell.missing:
        classes.append("missing")
    label = f"{cell.char} {shown(cell.reading)}".strip()
    parts = [f'<div class="{" ".join(classes)}">']
    parts.append(drawing.svg(cell, label))
    parts.append(f'<span class="rd">{esc(shown(cell.reading))}</span>')
    if cell.missing:
        parts.append('<span class="note">no glyph for this reading</span>')
    elif cell.glyph is not None:
        parts.append(f'<code class="gn">{esc(cell.glyph)}</code>')
    if cell.differs:
        parts.append('<span class="tag">differs</span>')
    parts.append("</div>")
    return "".join(parts)


def _readings_line(cells: Sequence[Cell]) -> str:
    return " / ".join(
        (
            f"<strong>{esc(shown(c.reading))}</strong>"
            if c.differs
            else esc(shown(c.reading))
        )
        for c in cells
    )


def _row(title: str, kind: str, cells: Sequence[Cell], drawing: Drawing) -> str:
    return (
        f'<section class="row {kind}"><h4>{esc(title)}</h4>'
        f'<p class="line">{_readings_line(cells)}</p>'
        f'<div class="cells">{"".join(_cell_html(c, drawing) for c in cells)}</div>'
        "</section>"
    )


def _pair(view: PhraseView, drawing: Drawing) -> str:
    note = ""
    if not view.comparable:
        note = (
            f'<p class="note">the phrase shapes to {len(view.actual)} glyph(s) '
            f"for {len(view.wanted)} characters: the glyphs are drawn as shaped "
            "and no position is compared</p>"
        )
    return (
        f'<div class="pair">{note}'
        f'{_row("expected", "expected", view.expected, drawing)}'
        f'{_row("actual", "actual", view.actual, drawing)}</div>'
    )


def _finding_item(
    finding: Finding, context: Optional[Context], drawing: Optional[Drawing]
) -> str:
    text = f"<strong>{esc(finding.subject)}</strong>: {esc(finding.message)}"
    if finding.check == PHRASE_CHECK and context is not None and drawing is not None:
        view = phrase_view(context, finding.subject)
        if view is not None:
            return f"<li>{text}{_pair(view, drawing)}</li>"
    return f"<li>{text}</li>"


STYLE = """
:root{color-scheme:light dark;--bg:#fff;--fg:#1c1c1e;--muted:#6b6b70;--line:#d6d6db;
--card:#f6f6f8;--ink:#1c1c1e;--bad:#c0262d;--warn:#9a6700;--ok:#1a7f37;--mark:#fdecee}
@media (prefers-color-scheme: dark){:root{--bg:#161618;--fg:#ececf0;--muted:#a0a0a8;
--line:#3a3a40;--card:#212125;--ink:#f2f2f5;--bad:#ff6b73;--warn:#e3b341;
--ok:#56d364;--mark:#3b1f22}}
*{box-sizing:border-box}
body{margin:0;padding:16px;background:var(--bg);color:var(--fg);
font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;overflow-wrap:anywhere}
main{max-width:64rem;margin:0 auto}
h1{font-size:1.25rem;margin:0 0 .25rem}h2{font-size:1.05rem;margin:1.5rem 0 .25rem}
h4{margin:0;font-size:.8rem;text-transform:uppercase;letter-spacing:.04em;
color:var(--muted)}
code{font-family:ui-monospace,Menlo,monospace;font-size:.85em}
table{border-collapse:collapse;margin:.5rem 0}
td,th{border-bottom:1px solid var(--line);padding:.25rem .75rem .25rem 0;text-align:left}
.totals{font-weight:600}.muted,.why,.note{color:var(--muted)}
.sev{font-size:.75rem;font-weight:700;padding:0 .4rem;border-radius:.25rem;
border:1px solid currentColor}
.sev.ERROR{color:var(--bad)}.sev.WARN{color:var(--warn)}
ul{padding-left:1.2rem}li{margin:.5rem 0}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:.75rem;margin-top:.5rem}
.pair>.note{grid-column:1/-1;margin:0}
@media (max-width:40rem){.pair{grid-template-columns:1fr}}
.row{background:var(--card);border:1px solid var(--line);border-radius:.5rem;
padding:.5rem .75rem;min-width:0}
.line{margin:.1rem 0 .5rem}
.cells{display:flex;flex-wrap:wrap;gap:.35rem}
.cell{display:flex;flex-direction:column;align-items:center;max-width:7rem;
padding:.2rem;border:2px solid transparent;border-radius:.4rem;text-align:center}
.cell.diff{border-color:var(--bad);background:var(--mark)}
.cell.missing{border-style:dashed}
.cell .rd{font-weight:600}.cell .gn{color:var(--muted);font-size:.7rem}
.cell .note{font-size:.7rem}
.cell .tag{font-size:.7rem;font-weight:700;color:var(--bad)}
svg.g{height:4.5rem;width:calc(4.5rem*var(--r,1));max-width:100%;fill:var(--ink)}
svg.g .hole{fill:none;stroke:var(--muted);stroke-width:12;stroke-dasharray:40 30}
svg.defs{position:absolute}
"""


def as_html(
    font: str,
    findings: List[Finding],
    known: int = 0,
    gone: Sequence[Tuple[str, str]] = (),
    context: Optional[Context] = None,
    limit: Optional[int] = None,
) -> str:
    """The page for `findings`; with `context`, failing phrases are drawn."""
    limit = DEFAULT_LIMIT if limit is None else limit
    drawing = Drawing(context) if context is not None else None
    by_check: Dict[str, List[Finding]] = {}
    for finding in findings:
        by_check.setdefault(finding.check, []).append(finding)
    rationale = {check.id: check.rationale for check in CHECKS}
    counts = summary(findings)

    totals = f"{counts['errors']} errors, {counts['warnings']} warnings"
    if known or gone:
        totals += f", {known} known"
    body = [
        f"<h1>yomilint: {esc(font)}</h1>",
        f'<p class="totals">{esc(totals)}</p>',
    ]
    if by_check:
        rows = "".join(
            f'<tr><td><span class="sev {esc(found[0].severity)}">'
            f"{esc(found[0].severity)}</span></td>"
            f"<td>{esc(check_id)}</td><td>{len(found)}</td></tr>"
            for check_id, found in by_check.items()
        )
        body.append(
            "<table><thead><tr><th>severity</th><th>check</th><th>findings</th>"
            f"</tr></thead><tbody>{rows}</tbody></table>"
        )
    else:
        body.append('<p class="muted">no findings</p>')

    for check_id, found in by_check.items():
        items = "".join(_finding_item(f, context, drawing) for f in found[:limit])
        more = (
            f'<p class="muted">... and {len(found) - limit} more</p>'
            if len(found) > limit
            else ""
        )
        body.append(
            f'<section><h2><span class="sev {esc(found[0].severity)}">'
            f"{esc(found[0].severity)}</span> {esc(check_id)} ({len(found)})</h2>"
            f'<p class="why">{esc(rationale.get(check_id, ""))}</p>'
            f"<ul>{items}</ul>{more}</section>"
        )
    if gone:
        listed = "".join(
            f"<li>{esc(check_id)} {esc(subject)}</li>" for check_id, subject in gone
        )
        body.append(
            f"<section><h2>known but no longer found</h2><ul>{listed}</ul></section>"
        )
    definitions = drawing.definitions() if drawing is not None else ""
    return (
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>yomilint: {esc(font)}</title><style>{STYLE}</style></head>"
        f"<body>{definitions}<main>{''.join(body)}</main></body></html>"
    )

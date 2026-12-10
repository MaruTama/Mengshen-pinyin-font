# Mengshen Font Studio (webapp)

A local web app that runs the pinyin font build pipeline from a browser.

## Layout

- `backend/` — FastAPI. Reuses the existing `src/mengshen` pipeline
- `frontend/` — Vite + React 19 + TypeScript + Tailwind CSS (dark theme)

## Requirements

- Python 3.14+ and Node.js 24+: `mise install`, then `mise run setup` (see [Tools (mise)](../docs/dev/BUILD.md#tools-mise) in the Build Guide). The frontend's `vite ^8.3.5` requires `node ^20.19.0 || >=22.12.0`, so it cannot be built with Node 18.
- `otfccdump` / `otfccbuild` (font conversion. Put the pinned [otfcc-rs](https://github.com/u21d4e/otfcc-rs) release first on PATH: `export PATH="$(scripts/otfcc-rs.sh):$PATH"`. See "otfcc (otfcc-rs)" in the [Build Guide](../docs/dev/BUILD.md).)

## Starting

```bash
# First time only: build the frontend
cd webapp/frontend && npm install && npm run build && cd ../..

# Start the server (from the repository root)
./scripts/webapp.sh
# or
PYTHONPATH=src python -m uvicorn webapp.backend.main:app --port 8000
```

Open <http://localhost:8000>. The port of `./scripts/webapp.sh` can be changed with the `PORT` environment variable (for example `PORT=8080 ./scripts/webapp.sh`).

During development, run the frontend with Vite (`/api` is proxied to :8000):

```bash
PYTHONPATH=src python -m uvicorn webapp.backend.main:app --port 8000 --reload &
cd webapp/frontend && npm run dev   # http://localhost:5173
```

## Workflow

1. **Font selection** — pick a bundled preset (Source Han Serif / Xiaolai) or upload any TTF/OTF
2. **License check** — shows the name table (nameID 0/1/4/5/7/8/13/14) and records the approval
3. **Position adjustment** — adjust the PinyinCanvas (width/height/base_line/tracking) and the overlap avoidance with sliders.
   The SVG preview uses the production placement code (`PinyinGlyphGenerator`) as is and updates at once
4. **Glyph list** — browse every glyph with search and a category filter; go from a glyph's details to reading editing
5. **Polyphonic characters / GSUB** — shows the reading combinations of the supported polyphonic characters and the rules of the rclt (GSUB) table.
   The GSUB tab switches between ルール一覧 (Rule list) and グラフ (Graph), which shows context → lookup → reading for each character.
   The リンク (Links) tab draws the rclt rules of every character in a short text as char → context → lookup → reading paths; hovering lights up only the related paths, the rules that fired glow, and ▶ replays the rclt stages in order.
   The 検証 (Verify) tab simulates every phrase in the phrase table in res/phonics/duo_yin_zi and
   checks whether the generated GSUB shows the expected readings (details below)
6. **Reading editing** — replace or add the pinyin of a character (applied at build time)
7. **Build** — template preparation (otfccdump) → full build (otfccbuild) → TTF download

## Saved data per project

Each project is saved, self-contained, under `tmp/projects/<id>/` (ignored by git):

| Path | Contents |
| --- | --- |
| `tmp/projects/<id>/project.json` | Project state (font selection, license agreement, canvas, reading changes, tasks) |
| `tmp/projects/<id>/fonts/` | Uploaded / normalized fonts |
| `tmp/projects/<id>/json/` | Intermediate files (the pinyin letters, and `template/`: the dumped base font, which the build writes its glyphs into) |
| `tmp/projects/<id>/glyph_index.json` | Index cache for the glyph list |
| `outputs/webapp/<id>/<family>.ttf` | Build output |

The プロジェクトの保存データ (Project data) card on the build screen lists the files and their sizes.
Deleting a project deletes all of them (the build output included).
prepare dumps the base font into the project's `template/` and moves the pinyin letters there from the shared `tmp/json/`.
Until a project has been prepared, the screens that only need the character map or the letters read the per-style files in the shared `tmp/json/`
(`template_main_<style>.json`, `alphabet_for_pinyin_<style>.json`). A build needs prepare.

## Statuses on the GSUB 検証 (Verify) tab

The 多音字 / GSUB (Homographs / GSUB) → 検証 tab applies the phrase table (expected readings) in
`res/phonics/duo_yin_zi/` to the GSUB (rclt) table that was actually generated, the same way an
OpenType shaper does, and sorts each character into one of three statuses (`webapp/backend/services/gsub_checker.py`):

| Status | Meaning | Action needed |
| --- | --- | --- |
| **一致** (Match) | The reading shown is the expected one | None |
| **GSUB未設定** (Not in GSUB) | GSUB has no substitution rule for this phrase or character yet (a very few are held back on purpose by a "do not substitute" exception rule, for example 着 in 背着手). The character is shown with its standard reading (readings[0]). This is missing support (a coverage gap), not a bug | Optional (adding to the pattern tables extends the coverage) |
| **誤置換** (Wrong substitution) | A rule fired, but it substituted a reading other than the expected one | **Must fix**. The ss numbers in the pattern tables (`outputs/duoyinzi_single.txt` and the others) are most likely out of step with the reading order in the current `outputs/merged-mapping-table.txt` |

For how to fix 誤置換, see "webapp の「誤置換」の直し方" in `docs/agent-notes/font-facts.md`.

## Tests

The tests also need the `dev` extra (pytest and others): `uv sync --all-extras` installs both.

```bash
python -m pytest tests/webapp_api
cd webapp/frontend && npx tsc --noEmit && npm run build
```

# Font Studio

Font Studio is a local web app (FastAPI backend in `webapp/backend`, React frontend in `webapp/frontend`) for building a pinyin font from a preset or uploaded font: projects, license check, pinyin placement, glyph list, polyphones and GSUB, reading edits, build. This map covers launching it and the read-only home page. Every step past the home page writes project state, and none of it is mapped yet.

## Sub-features

- `studio-launch` starts the backend with the built frontend on a private port and reports healthy.
- `studio-home` shows the title, the language picker, the `New project` button, and the project list or its empty state.
- `studio-language` switches the UI text between 日本語, English and 中文.
- `studio-presets` lists the two preset fonts, Source Han Serif and Xiaolai.

## How to get to it (user POV)

- Run `./scripts/webapp.sh` and open `http://localhost:8000`.
- Use the language picker in the header.

## Driving it with curl and the built-in browser

Preconditions:

- Baseline `PATH`, `OTFCC_BIN` and `RUN` from the skill's Launch section. Fonts need not be built.
- Port 8765 is free: `lsof -nP -iTCP:8765 -sTCP:LISTEN` prints nothing.
- Node 20.19 or later (`node --version`).

- **Build the frontend.** Run `npm --prefix webapp/frontend ci --no-audit --no-fund` and `npm --prefix webapp/frontend run build`. The last lines list `dist/index.html` and `✓ built`.
- **Start the backend.** Run `mkdir -p "$RUN/evidence/font-studio"`, then `(PATH="$OTFCC_BIN:$PATH" PYTHONPATH=src nohup python -m uvicorn webapp.backend.main:app --host 127.0.0.1 --port 8765 > "$RUN/evidence/font-studio/uvicorn.log" 2>&1 & echo $! > "$RUN/uvicorn.pid")`, then `until curl -fsS http://127.0.0.1:8765/api/health; do sleep 1; done`. It prints `{"status":"ok","missing_tools":[]}`.
- **Doctor.** `lsof -nP -iTCP:8765 -sTCP:LISTEN -t` prints the PID in `$RUN/uvicorn.pid`, and `curl -s http://127.0.0.1:8765/ | grep -c '<title>Mengshen Font Studio</title>'` prints `1`.
- **Presets.** Run `curl -fsS http://127.0.0.1:8765/api/builtin-fonts > "$RUN/evidence/font-studio/builtin-fonts.json"` and `curl -fsS http://127.0.0.1:8765/api/projects > "$RUN/evidence/font-studio/projects.json"`. `fonts.serif.label` is `Source Han Serif (宋体)`, `fonts.handwritten.label` is `Xiaolai (手写体)`, and projects is `[]` in a checkout that never created one.
- **Home page.** Open `http://127.0.0.1:8765/` with the built-in browser's navigate tool and read the page. The banner has heading `Mengshen Font Studio`, combobox `日本語` labelled `言語`, and button `新規プロジェクト`. With no projects the body reads `プロジェクトがありません。「新規プロジェクト」から始めましょう。`.
- **Language.** Set the combobox labelled `言語` to `en` with the browser's form input tool and read the page again. The subtitle is `Create pinyin fonts in your browser`, the button `New project`, the empty state `No projects yet. Start with "New project".`. Save the page read as `$RUN/evidence/font-studio/home-en.aria.txt` and a screenshot beside it.
- **Restore.** Run `localStorage.removeItem('lang')` in the page, so the next run starts in Japanese.

## Gotchas

- The backend mounts the frontend only if `webapp/frontend/dist` exists when it starts. Build first, or `/` returns 404 until a restart.
- `/api/health` checks only that `otfccdump` and `otfccbuild` are on `PATH`. Homebrew's caryll otfcc passes it. Prepend `OTFCC_BIN` so a build from the UI uses otfcc-rs.
- The project list reads `tmp/projects/` of the checkout the server runs in. Another worktree's projects do not show.
- The language choice persists in `localStorage` key `lang` for the origin, so a later run on the same port starts in that language.
- `.claude/launch.json`'s `font-studio` entry runs `scripts/webapp.sh` on port 8000 with otfcc-rs and `.venv/bin` first on `PATH`. A worktree has no `.venv`, and 8000 is the user's instance. Use port 8765 as above.
- Proven live only through the home page, the language picker and the two read-only API calls. Creating a project, uploading a font, and the license, placement, glyph, GSUB, reading and build screens were not driven, because each writes `tmp/projects/<id>/` or `outputs/webapp/<id>/`.
- Stop the server with `kill "$(cat "$RUN/uvicorn.pid")"`, never by process name.

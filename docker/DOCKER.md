# Building the fonts with Docker

The Docker setup builds both fonts (`han_serif`, `handwritten`) on Linux x64 without installing otfcc-rs, jq or Python on the host.
CI and the release workflow build the fonts this way.

## Prerequisites

- Docker with the Compose plugin (`docker compose`).
- An x64 host, or x64 emulation: both stages of `docker/Dockerfile` pin `--platform=linux/amd64`.
- The `res/pinyin-data` submodule checked out. The mapping script only prints a warning when `res/pinyin-data/pinyin.txt` is missing.

The image builds otfcc-rs from source at the commit pinned by `OTFCC_RS_REF` in `docker/Dockerfile`.
Why otfcc-rs and not caryll otfcc is explained in [otfcc (otfcc-rs)](../docs/dev/BUILD.md#otfcc-otfcc-rs).

## Build both fonts

Run from the `docker/` folder, the same way `.github/workflows/release.yml` does:

```bash
cd docker
docker compose -f docker-compose.yml up --exit-code-from pipeline-all pipeline-all
```

The first run builds the image. `pipeline-all` then runs, in order:

1. `make_unicode_pinyin_map_table.py` and `make_pattern_table.py` (regenerates `outputs/merged-mapping-table.txt` and `outputs/duoyinzi_*`),
2. `make_template_jsons` and `retrieve_latin_alphabet` for each style (writes `tmp/json/`),
3. `refactored.cli.main -t han_serif` and `-t handwritten`.

## Build one style

```bash
cd docker
docker compose -f docker-compose.yml up --exit-code-from pipeline-han-serif pipeline-han-serif
docker compose -f docker-compose.yml up --exit-code-from pipeline-handwritten pipeline-handwritten
```

These run the same steps as `pipeline-all` for one style. `.github/workflows/ci-pipeline.yml` runs them on every pull request.

## Services

All services in `docker/docker-compose.yml` use the same image, with `/app` as the working folder and `PYTHONPATH=/app/src`.

| Service | Runs | Mounts (host folder from the repo root) |
| --- | --- | --- |
| `pipeline-all` | Full pipeline, both styles | `src` read-only; `res`, `outputs`, `tmp` writable |
| `pipeline-han-serif`, `pipeline-handwritten` | Full pipeline, one style | as `pipeline-all` |
| `han-serif`, `handwritten` | Only `refactored.cli.main -t <style>` | as `pipeline-all` |
| `mengshen-font` | Image default: `refactored.cli.main --help` | as `pipeline-all` |
| `dev` | Interactive `bash` | `src` and `tests` writable; `res` read-only; `outputs`, `tmp` writable |

`han-serif` and `handwritten` skip the template steps. `tmp/json/template_main_<style>.json` is tracked, but `tmp/json/template_glyf_<style>.json` is in `.gitignore`, so in a fresh clone run a `pipeline-*` service first.

## Where the outputs land

The fonts are written to `outputs/Mengshen-HanSerif.ttf` and `outputs/Mengshen-Handwritten.ttf` on the host through the `outputs` mount.
The pipeline services also rewrite tracked files (`outputs/merged-mapping-table.txt`, `outputs/duoyinzi_*`, `tmp/json/*.json`). Run `git status` afterwards.
The image has no `USER`, so on a Linux host the files it writes are owned by root.

## Development container

```bash
cd docker
docker compose -f docker-compose.yml run --rm dev
```

Inside, run the commands from the root `CLAUDE.md` without the `PYTHONPATH=src` prefix, for example `python -m refactored.cli.main -t handwritten --verbose`.
The CLI flags are `-t/--style`, `-o/--output`, `-v/--verbose` and `--dry-run` (`src/refactored/cli/main.py`).
`res` is read-only here, so files in `res/` cannot be changed from the container.

## CI

`.github/workflows/ci-pipeline.yml` builds each style with its `pipeline-*` service on every pull request and then runs `scripts/check-built-fonts.sh` on the font.
`.github/workflows/release.yml` checks out the release tag, builds both fonts with `pipeline-all` and checks them before it publishes the release.
On GitHub's runners the Docker build job took about 4 to 5 minutes per style on 2026-12-04.

## Troubleshooting

- The image fails at `cargo build`: the otfcc-rs commit or Rust toolchain changed. See `OTFCC_RS_REF` in `docker/Dockerfile` and [otfcc (otfcc-rs)](../docs/dev/BUILD.md#otfcc-otfcc-rs).
- `han-serif` or `handwritten` stops with `FileNotFoundError` on `template_glyf_<style>.json`: run the matching `pipeline-*` service.
- Readings are missing from the font: check that `res/pinyin-data/pinyin.txt` exists, that is, the submodule is checked out.
- After a change to `docker/Dockerfile` or `pyproject.toml`, rebuild with `docker compose -f docker-compose.yml build`.

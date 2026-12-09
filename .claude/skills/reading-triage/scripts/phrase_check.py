#!/usr/bin/env python
"""Build Mengshen fonts for two states and HarfBuzz-check phrase readings.

Subcommands (run from the repo root with the project venv python):

  build <ref|dir> --out DIR
      Build fonts from a git ref (temporary `git worktree` under DIR, removed
      afterwards unless --keep-worktree) or from an existing checkout dir.
      Writes DIR/<style>.ttf, DIR/build_<style>.log and a data snapshot
      DIR/data/ (merged table, phrase files) used by `compare`.
  compare --base DIR --head DIR
      For each style: numGlyphs (and spare to 65,535), sanity shaping (银行),
      standalone default of every char whose default/reading set changed, and
      every phrase of base+head phrases.txt (for a ref from before the single
      phrase table: phrase_of_pattern_one/two + phrase_of_exceptional_pattern)
      (+ --extra files).
      Prints newly broken (pass on base, fail on head) and fixed lists; exits 1
      when something newly broke or numGlyphs changed (unless
      --allow-glyph-change).
  all --base <ref|dir> --head <ref|dir> --work DIR
      build both into DIR/base, DIR/head, then compare.

HarfBuzz: a font of more than 32768 glyphs (both Mengshen fonts) is shaped
differently by what was shaped before it on HarfBuzz 12.3.0 to 14.5.0
(uharfbuzz 0.53.2 to 0.56.2; MaruTama/Mengshen-pinyin-font#93), so `compare`
stops there. Use uharfbuzz >= 0.56.3.

otfcc: the build needs otfcc-rs (caryll otfcc 0.10.4 breaks the big aalt
lookup). Pass --otfcc-bin <dir with otfccbuild/otfccdump> or set OTFCC_BIN.

Phrase file lines are "<word>: <py>/<py>/..." (blank and "#" lines skipped); the
old phrase_of_exceptional_pattern.txt holds several per line ("着手: zhuó/shǒu, 背着手: bèi/zhe/shǒu"). Only polyphonic chars (per the
font's own merged table) are compared. Readings are decoded from the
py_alphabet_* components of the shaped glyphs and NFC-normalized.

    .venv/bin/python .claude/skills/reading-triage/scripts/phrase_check.py all \\
        --base origin/master --head . --work <scratchpad>/pc --otfcc-bin <otfcc-rs>/target/release
"""

# cspell:words uharfbuzz maxp worktrees

import argparse
import json
import os
import re
import shutil
import subprocess  # nosec B404 - fixed argv lists, no shell
import sys
import time
import unicodedata
from pathlib import Path

STYLES = ("serif", "handwritten")
MERGED = "outputs/merged-mapping-table.txt"
DUO = "res/phonics/duo_yin_zi"
# phrases.txt is the single phrase table; the other names are read only for
# trees from before it existed.
PHRASE_FILES = (
    "phrases.txt",
    "phrase_of_pattern_one.txt",
    "phrase_of_pattern_two.txt",
)
EXCEPTIONAL_FILE = "phrase_of_exceptional_pattern.txt"
SNAPSHOT_FILES = (*PHRASE_FILES, EXCEPTIONAL_FILE)
OVERWRITE = "res/phonics/unicode_mapping_table/overwrite.txt"
LINE = re.compile(r"^U\+([0-9A-Fa-f]+):\s*([^#]*?)\s*#")
TONE = {"1": "̄", "2": "́", "3": "̌", "4": "̀"}
LETTER = {"v": "ü", "eh": "ê"}
GLYPH_LIMIT = 65535
# HarfBuzz 12.3.0 to 14.5.0 take glyph n for glyph n + 32768 in a cache of
# their contextual lookups; 12.2.0 and earlier and 14.6.0 and later are fine.
SHAPER_CACHE_GLYPHS = 32768
UNRELIABLE_FROM, RELIABLE_FROM = (12, 3, 0), (14, 6, 0)


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s.strip())


def load_table(path: Path) -> dict[str, list[str]]:
    t = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = LINE.match(line)
        if m:
            t[chr(int(m.group(1), 16))] = [
                nfc(x) for x in m.group(2).split(",") if x.strip()
            ]
    return t


def load_phrases(path: Path) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    if not path.exists():  # a tree has either phrases.txt or the old tables
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if ": " not in line or line.startswith("#"):
            continue
        w, p = line.split(": ", 1)
        w = w.strip()
        if " " in w or "->" in p or "," in p:
            continue
        out[w] = [nfc(x) for x in p.split("/")]
    return out


def load_exceptional(path: Path) -> dict[str, list[str]]:
    """phrase_of_exceptional_pattern.txt: several "<word>: <py>/..." per line."""
    out: dict[str, list[str]] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        for entry in line.split(","):
            if ": " not in entry:
                continue
            w, p = entry.split(": ", 1)
            w = w.strip()
            if w and " " not in w:
                out[w] = [nfc(x) for x in p.split("/")]
    return out


def check_shaper(version: str, glyph_count: int) -> None:
    """Stop when HarfBuzz `version` cannot shape a font of `glyph_count` glyphs
    the same way every time. A version that cannot be read is trusted."""
    if glyph_count <= SHAPER_CACHE_GLYPHS:
        return
    try:
        number = tuple(int(part) for part in version.split(".")[:3])
    except ValueError:
        return
    if UNRELIABLE_FROM <= number < RELIABLE_FROM:
        sys.exit(
            f"HarfBuzz {version} gives wrong glyphs for a font of {glyph_count} "
            f"glyphs (more than {SHAPER_CACHE_GLYPHS}; "
            "MaruTama/Mengshen-pinyin-font#93). "
            "Install uharfbuzz >= 0.56.3 (HarfBuzz >= 14.6.0): "
            '`uv pip install --python .venv/bin/python "uharfbuzz>=0.56.3"`'
        )


def run(argv, cwd=None, env=None, log=None):
    if log:
        with open(log, "w", encoding="utf-8") as f:
            return subprocess.run(
                argv, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT
            ).returncode  # nosec
    return subprocess.run(argv, cwd=cwd, env=env).returncode  # nosec B603


def git(*args, cwd=None) -> str:
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)  # nosec B603 B607
    if out.returncode:
        sys.exit(f"git {' '.join(args)} failed: {out.stderr.strip()}")
    return out.stdout.strip()


def otfcc_dir(arg: str | None) -> Path:
    d = arg or os.environ.get("OTFCC_BIN")
    if not d:
        sys.exit(
            "otfcc-rs not given: pass --otfcc-bin <dir containing otfccbuild> or set OTFCC_BIN "
            "(see docs/dev/BUILD.md 'otfcc (otfcc-rs)'; caryll otfcc 0.10.4 breaks aalt)"
        )
    p = Path(d).expanduser().resolve()
    if not (p / "otfccbuild").exists():
        sys.exit(f"{p}/otfccbuild not found")
    return p


def stale_lines(tree: Path) -> list[str]:
    ow, mt = load_table(tree / OVERWRITE), load_table(tree / MERGED)
    return [c for c, r in ow.items() if c in mt and mt[c] != r]


def tree_style(tree: Path, style: str) -> str:
    """The name `tree` gives `style`: trees from before 3.0.0 call serif han_serif."""
    if style == "serif" and (tree / "res" / "fonts" / "han-serif").is_dir():
        return "han_serif"
    return style


def prepare_templates(
    tree: Path, py: str, env: dict, styles, cache: Path, temp_tree: bool
) -> None:
    """Dump each style's base font where the build in `tree` reads it.

    A temporary worktree links tmp/json/template_<style> to the template cache:
    the build then writes only the glyphs that differ from the last build
    there. make_template_jsons keeps a dump of the same font by the same
    otfcc-rs, and dumps again otherwise.
    """
    if not (tree / "src" / "mengshen" / "generation" / "template_dir.py").exists():
        prepare_split_templates(tree, py, env, styles, cache, temp_tree)
        return
    for style in styles:
        st = tree_style(tree, style)
        dst = tree / "tmp" / "json" / f"template_{st}"
        if temp_tree:
            cache.mkdir(parents=True, exist_ok=True)
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.is_symlink():
                dst.unlink()
            os.symlink((cache / dst.name).resolve(), dst)
        rc = run(
            [py, "-m", "mengshen.scripts.make_template_jsons", "--style", st],
            cwd=tree,
            env=env,
        )
        if rc:
            sys.exit(f"make_template_jsons --style {st} failed")


def prepare_split_templates(
    tree: Path, py: str, env: dict, styles, cache: Path, temp_tree: bool
) -> None:
    """For a tree from before the template became a directory (TemplateDir).

    Fresh worktrees lack the untracked tmp/json/template_glyf_*.json.

    Link a valid copy from the template cache; a stub (< 1 MB) does not count.
    A link left by an earlier run that points outside this cache is dropped: it
    can be a dump by another otfcc-rs release. Otherwise run
    make_template_jsons in the tree, restore the tracked template_main json it
    rewrites, and keep a copy in the cache for the next build.
    """
    for style in styles:
        st = tree_style(tree, style)
        dst = tree / "tmp" / "json" / f"template_glyf_{st}.json"
        cached = cache / dst.name
        if dst.is_symlink() and dst.resolve() != cached.resolve():
            dst.unlink()
        if dst.exists() and dst.stat().st_size > 1_000_000:
            continue
        src = cached if cached.exists() and cached.stat().st_size > 1_000_000 else None
        if src and src.resolve() != dst.resolve():
            if dst.exists() or dst.is_symlink():
                dst.unlink()
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(src.resolve(), dst)
            print(f"  linked {dst.name} from {src.parent}")
            continue
        print(f"  generating {dst.name} (make_template_jsons --style {st})")
        rc = run(
            [py, "-m", "mengshen.scripts.make_template_jsons", "--style", st],
            cwd=tree,
            env=env,
        )
        if rc or not dst.exists():
            sys.exit(f"make_template_jsons --style {st} failed")
        if temp_tree:
            run(
                ["git", "checkout", "--", f"tmp/json/template_main_{st}.json"], cwd=tree
            )
        cache.mkdir(parents=True, exist_ok=True)
        shutil.copy(dst, cache / dst.name)


def cmd_build(args) -> Path:  # noqa: C901
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    styles = args.styles.split(",")
    bin_dir = otfcc_dir(args.otfcc_bin)
    py = args.python or sys.executable
    src = args.src
    worktree = None
    if os.path.isdir(src):
        tree = Path(src).resolve()
        sha = git("rev-parse", "HEAD", cwd=tree) + " (+ working tree)"
    else:
        sha = git("rev-parse", src)
        worktree = out / "wt"
        if worktree.exists():
            git("worktree", "remove", "--force", str(worktree))
        git("worktree", "add", "--detach", "-q", str(worktree), sha)
        tree = worktree
    print(f"build {src} ({sha}) in {tree}")
    stale = stale_lines(tree)
    if stale and not args.force:
        sys.exit(
            f"{len(stale)} overwrite.txt lines differ from {MERGED}: regenerate first "
            f"(python -m mengshen.phonics.make_unicode_pinyin_map_table, then python -m mengshen.phonics.make_pattern_table) or pass --force: {''.join(stale[:20])}"
        )
    env = dict(
        os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}", PYTHONPATH="src"
    )
    try:
        prepare_templates(
            tree,
            py,
            env,
            styles,
            (
                Path(args.template_cache)
                if args.template_cache
                else out.parent / "templates"
            ),
            worktree is not None,
        )
        for st in styles:  # sequential: builds share tmp/json intermediates
            t0 = time.time()
            ttf = out / f"{st}.ttf"
            rc = run(
                [
                    py,
                    "-m",
                    "mengshen.cli.main",
                    "-t",
                    tree_style(tree, st),
                    "-o",
                    str(ttf),
                ],
                cwd=tree,
                env=env,
                log=out / f"build_{st}.log",
            )
            print(f"  {st}: rc={rc} {time.time() - t0:.0f}s -> {ttf}")
            if rc:
                sys.exit(f"build failed, see {out / f'build_{st}.log'}")
        data = out / "data"
        data.mkdir(exist_ok=True)
        shutil.copy(tree / MERGED, data / "merged-mapping-table.txt")
        for f in SNAPSHOT_FILES:
            if (tree / DUO / f).exists():
                shutil.copy(tree / DUO / f, data / f)
        (out / "info.json").write_text(
            json.dumps({"src": src, "sha": sha, "styles": styles}), encoding="utf-8"
        )
        if worktree is None:
            st = git("status", "--short", "--", "tmp/json", cwd=tree)
            if st:
                print(
                    f"  NOTE tracked tmp/json changed in {tree} (restore with git checkout --):\n{st}"
                )
    finally:
        if worktree is not None and not args.keep_worktree:
            git("worktree", "remove", "--force", str(worktree))
            print(f"  removed worktree {worktree}")
    return out


class Shaper:
    def __init__(self, font: Path, table: dict[str, list[str]]):
        import uharfbuzz as hb
        from fontTools.ttLib import TTFont

        self.hb = hb
        self.tt = TTFont(str(font))
        self.glyf = self.tt["glyf"]
        self.order = self.tt.getGlyphOrder()
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(str(font))))
        self.table = table
        self.num_glyphs = self.tt["maxp"].numGlyphs
        check_shaper(hb.version_string(), self.num_glyphs)

    def reading_of(self, name: str, depth: int = 0) -> str | None:
        g = self.glyf[name]
        if not g.isComposite():
            return None
        out = ""
        for c in g.components:
            n = c.glyphName
            if n.startswith("py_alphabet_"):
                body = n[len("py_alphabet_") :]
                tone = body[-1] if body[-1] in TONE else ""
                letters = body[:-1] if tone else body
                out += LETTER.get(letters, letters) + TONE.get(tone, "")
            elif depth < 3 and not out:
                r = self.reading_of(n, depth + 1)
                if r:
                    return r
        return unicodedata.normalize("NFC", out) if out else None

    def shape(self, text: str) -> list[str | None]:
        buf = self.hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        self.hb.shape(self.font, buf, {})
        return [self.reading_of(self.order[i.codepoint]) for i in buf.glyph_infos]

    def ok(self, word: str, exp: list[str]) -> tuple[bool, list[str | None]]:
        got = self.shape(word)
        if len(got) != len(exp):
            return False, got
        for c, e, g in zip(word, exp, got):
            if len(self.table.get(c, [])) > 1 and g != e:
                return False, got
        return True, got


def cmd_compare(args) -> int:  # noqa: C901
    base_dir, head_dir = Path(args.base), Path(args.head)
    bt = load_table(base_dir / "data" / "merged-mapping-table.txt")
    ht = load_table(head_dir / "data" / "merged-mapping-table.txt")
    phrases: dict[str, list[str]] = {}
    for d in (base_dir, head_dir):  # head expectations win
        for f in PHRASE_FILES:
            phrases.update(load_phrases(d / "data" / f))
        phrases.update(load_exceptional(d / "data" / EXCEPTIONAL_FILE))
    for f in args.extra or []:
        phrases.update(load_phrases(Path(f)))
    changed = sorted(
        c for c in ht if c in bt and (ht[c][0] != bt[c][0] or set(ht[c]) != set(bt[c]))
    )
    singles = {c: [ht[c][0]] for c in changed + [c for c in args.chars if c in ht]}
    print(
        f"phrases: {len(phrases)}; standalone chars (default/set changed + --chars): {len(singles)}"
    )

    status = 0
    styles = [
        s
        for s in args.styles.split(",")
        if (base_dir / f"{s}.ttf").exists() and (head_dir / f"{s}.ttf").exists()
    ]
    if not styles:
        sys.exit("no style built in both dirs")
    for st in styles:
        b, h = Shaper(base_dir / f"{st}.ttf", bt), Shaper(head_dir / f"{st}.ttf", ht)
        print(f"\n== {st}")
        print(
            f"numGlyphs base {b.num_glyphs} (spare {GLYPH_LIMIT - b.num_glyphs}) / "
            f"head {h.num_glyphs} (spare {GLYPH_LIMIT - h.num_glyphs})"
        )
        if b.num_glyphs != h.num_glyphs:
            print(f"  numGlyphs changed by {h.num_glyphs - b.num_glyphs:+d}")
            if not args.allow_glyph_change:
                status = 1
        for s in (b, h):
            got = s.shape("银行")
            if got[1:] != ["háng"]:
                print(f"  SANITY FAIL: 银行 -> {got} (GSUB broken? otfcc-rs used?)")
                status = 1
        for label, items in (("standalone", singles), ("phrases", phrases)):
            broken, fixed, still = [], [], []
            for w, exp in items.items():
                ok_h, got_h = h.ok(w, exp)
                ok_b, _ = b.ok(w, exp)
                if not ok_h and ok_b:
                    broken.append(
                        f"{w}\texp={'/'.join(exp)}\tgot={'/'.join(str(x) for x in got_h)}"
                    )
                elif ok_h and not ok_b:
                    fixed.append(w)
                elif not ok_h:
                    still.append(
                        f"{w} exp={'/'.join(exp)} got={'/'.join(str(x) for x in got_h)}"
                    )
            print(
                f"  {label}: {len(items)} checked, newly broken {len(broken)}, fixed {len(fixed)}, failing in both {len(still)}"
            )
            for x in broken[: args.limit]:
                print(f"    BROKEN {x}")
            if fixed:
                print(f"    fixed: {' '.join(fixed[: args.limit])}")
            for x in still[: args.limit]:
                print(f"    failing in both: {x}")
            if broken:
                status = 1
            if args.out:
                Path(args.out).mkdir(parents=True, exist_ok=True)
                Path(args.out, f"{st}_{label}_broken.txt").write_text(
                    "".join(x + "\n" for x in broken), encoding="utf-8"
                )
    print("\nRESULT:", "OK" if status == 0 else "CHECK FAILED")
    return status


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    def build_opts(p):
        p.add_argument("--styles", default=",".join(STYLES))
        p.add_argument(
            "--otfcc-bin", help="dir with otfcc-rs otfccbuild/otfccdump (or $OTFCC_BIN)"
        )
        p.add_argument(
            "--python", help="python for the build (default: this interpreter)"
        )
        p.add_argument("--keep-worktree", action="store_true")
        p.add_argument(
            "--force", action="store_true", help="build even if outputs look stale"
        )
        p.add_argument(
            "--template-cache",
            help="dir to keep the dumped base fonts (default: <out>/../templates)",
        )

    def compare_opts(p):
        p.add_argument("--extra", nargs="*", help="more phrase files (word: py/py)")
        p.add_argument(
            "--chars",
            default="",
            help="also check these chars standalone (head default)",
        )
        p.add_argument("--allow-glyph-change", action="store_true")
        p.add_argument("--limit", type=int, default=40)

    pb = sub.add_parser("build")
    pb.add_argument("src", help="git ref or checkout dir")
    pb.add_argument("--out", required=True)
    build_opts(pb)

    pc = sub.add_parser("compare")
    pc.add_argument("--base", required=True, help="build dir")
    pc.add_argument("--head", required=True, help="build dir")
    pc.add_argument("--styles", default=",".join(STYLES))
    pc.add_argument("--out", help="write <style>_<kind>_broken.txt here")
    compare_opts(pc)

    pa = sub.add_parser("all")
    pa.add_argument("--base", required=True, help="git ref or checkout dir")
    pa.add_argument("--head", required=True, help="git ref or checkout dir")
    pa.add_argument("--work", required=True)
    build_opts(pa)
    compare_opts(pa)

    args = ap.parse_args(argv)
    if args.cmd == "build":
        cmd_build(args)
        return 0
    if args.cmd == "compare":
        return cmd_compare(args)
    work = Path(args.work).resolve()
    for name in ("base", "head"):
        ns = argparse.Namespace(
            **vars(args), src=getattr(args, name), out=str(work / name)
        )
        cmd_build(ns)
    ns = argparse.Namespace(
        **{
            **vars(args),
            "base": str(work / "base"),
            "head": str(work / "head"),
            "out": str(work),
        }
    )
    return cmd_compare(ns)


if __name__ == "__main__":
    sys.exit(main())

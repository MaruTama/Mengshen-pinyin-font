#!/usr/bin/env python
"""Draw the README introduction images from the built fonts.

Each image is an HTML page that loads a built font and is captured by headless
Chrome, so the pinyin in the image is what the font itself produces.

    python tools/make_intro_images.py

Build both fonts first. Chrome is found in the usual places; set CHROME to the
binary to use another one.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
WIDTH, HEIGHT = 1200, 848

CHROME_CANDIDATES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
)

CHARACTER_LISTS = {
    "tgscc": (ROOT / "res/pinyin-data/kMandarin_8105.txt", r"^U\+([0-9A-F]+):"),
    "big5": (
        ROOT / "res/download_unicode_tables/big5_2003-u2b.txt",
        r"^0x[0-9A-F]+\s+0x([0-9A-F]+)",
    ),
    "joyo": (
        ROOT / "res/phonics/unicode_mapping_table/joyokanjihyo_20101130.txt",
        r"^([0-9A-F]{5}):",
    ),
}

BASE_CSS = """
@font-face{font-family:M;src:url('%(font)s')}
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:%(width)dpx;height:%(height)dpx;overflow:hidden}
body{position:relative;font-family:M;font-feature-settings:'rclt' 1}
.zh{white-space:nowrap}
em{font-style:normal}
"""

NOTEBOOK_CSS = """
body{background:#fffdf5;color:#2b2b33;padding:44px 90px;
background-image:linear-gradient(#cfe4f5 1.5px,transparent 1.5px),
linear-gradient(90deg,#cfe4f5 1.5px,transparent 1.5px);background-size:40px 40px}
body:before{content:"";position:absolute;left:58px;top:0;bottom:0;
border-left:3px solid #ff8f8f}
h1{font-size:100px;font-weight:400;line-height:1.5}
h1 span{background:linear-gradient(transparent 62%,#ffe45c 62%,#ffe45c 92%,
transparent 92%)}
.sub{font-size:32px;line-height:1.5;color:#55606e}
.list{margin-top:22px;font-size:40px;line-height:1.72}
.list b{font-weight:400;color:#2f7fd6;margin-right:14px}
.note{position:absolute;width:280px;padding:14px 26px 20px;font-size:50px;
line-height:1.72;box-shadow:4px 8px 14px rgba(0,0,0,.18)}
.n1{background:#ffd4e0;right:170px;top:150px;transform:rotate(4deg)}
.n2{background:#c9f0d2;right:70px;top:400px;transform:rotate(-3deg)}
.note em{color:#e23d6d}
.note small{display:block;font-size:20px;color:#666;line-height:1.5}
.sample{position:absolute;left:90px;bottom:128px;font-size:46px;
line-height:1.7;border-bottom:3px dashed #2f7fd6;padding:0 6px}
.sample em{color:#e23d6d}
.foot{position:absolute;left:90px;bottom:44px}
.pill{display:inline-block;border:3px solid #2b2b33;border-radius:14px;
padding:0 14px 2px;font-size:24px;line-height:1.75;margin-right:8px;background:#fff}
"""

NOTEBOOK_BODY = """
<h1 class=zh><span>萌神 明朝体</span></h1>
<p class=sub>A font that writes pinyin for you.</p>
<div class=list>
<p class=zh><b>✓</b>汉字上面有拼音</p>
<p class=zh><b>✓</b>自动处理多音字</p>
<p class=zh><b>✓</b>简体字和繁体字</p>
</div>
<div class="note n1"><small>same character</small>
<p class=zh>银<em>行</em></p><p class=zh><em>行</em>走</p></div>
<div class="note n2"><small>different reading</small>
<p class=zh>快<em>乐</em></p><p class=zh>音<em>乐</em></p></div>
<p class="sample zh"><em>长</em>大以后，我想去<em>长</em>江。</p>
<div class=foot><span class="pill zh">通用规范汉字表 {tgscc}</span>
<span class="pill zh">Big5 {big5}</span>
<span class="pill zh">常用漢字表 {joyo}</span>
<span class=pill>SIL OFL 1.1</span></div>
"""

PASTEL_CSS = """
body{background:#ffe9f1;color:#5a4458;padding:40px 70px;
background-image:radial-gradient(#ffc6da 3px,transparent 3.5px);
background-size:38px 38px}
.blob{position:absolute;border-radius:50%}
.b1{width:340px;height:340px;background:#c9f2e4;right:-70px;top:-90px}
.b2{width:260px;height:260px;background:#fff3b8;left:-80px;bottom:-90px}
.b3{width:120px;height:120px;background:#d9d2ff;right:60px;bottom:90px}
.card{position:relative;background:#fff;border-radius:44px;
padding:14px 50px 26px;box-shadow:0 10px 0 #ffb6d0;border:4px solid #5a4458}
h1{font-size:122px;font-weight:400;line-height:1.5;text-align:center}
h1 i{font-style:normal;color:#ff6fa5}
.sub{text-align:center;font-size:36px;line-height:1.8}
.bub{position:relative;display:flex;gap:30px;margin-top:34px;
justify-content:center}
.bub div{border:4px solid #5a4458;border-radius:32px;padding:4px 34px 12px;
font-size:66px;line-height:1.72}
.bub div:nth-child(1){background:#c9f2e4;transform:rotate(-3deg)}
.bub div:nth-child(2){background:#fff3b8;transform:rotate(2deg)}
.bub div:nth-child(3){background:#d9d2ff;transform:rotate(-2deg)}
.bub em,.sample em{color:#ff4f93}
.sample{position:relative;text-align:center;font-size:44px;line-height:1.7;
margin-top:26px}
.foot{position:absolute;left:0;right:0;bottom:30px;text-align:center;
font-size:24px;line-height:1.75}
.foot b{font-weight:400;background:#5a4458;color:#fff;border-radius:99px;
padding:16px 20px 8px;margin:0 5px}
"""

PASTEL_BODY = """
<div class="blob b1"></div><div class="blob b2"></div><div class="blob b3"></div>
<div class=card><h1 class=zh>萌神 <i>手写</i>体</h1>
<p class="sub zh">每个汉字上面都有拼音</p></div>
<div class=bub><div class=zh>银<em>行</em></div><div class=zh>音<em>乐</em></div>
<div class=zh><em>长</em>大</div></div>
<p class="sample zh"><em>长</em>大以后，我想去<em>长</em>江。</p>
<div class="foot zh"><b>通用规范汉字表 {tgscc}</b><b>Big5 {big5}</b>
<b>常用漢字表 {joyo}</b><b>SIL OFL 1.1</b></div>
"""


@dataclass(frozen=True)
class Page:
    """One image: the font it shows and the page that shows it."""

    name: str
    font: str
    css: str
    body: str


PAGES = (
    Page("explain_han_serif", "Mengshen-HanSerif.ttf", NOTEBOOK_CSS, NOTEBOOK_BODY),
    Page("explain_handwritten", "Mengshen-Handwritten.ttf", PASTEL_CSS, PASTEL_BODY),
)


def is_hanzi(code_point: int) -> bool:
    """Tell whether the code point is a CJK ideograph."""
    return (
        0x3400 <= code_point <= 0x9FFF
        or 0xF900 <= code_point <= 0xFAFF
        or 0x20000 <= code_point <= 0x3FFFF
    )


def coverage(font: Path) -> dict[str, str]:
    """Count the characters of each list that the font has, as "have / all"."""
    best = TTFont(font, lazy=True).getBestCmap()
    if best is None:
        raise ValueError(f"{font} has no Unicode cmap")
    cmap = set(best)
    counts = {}
    for key, (path, pattern) in CHARACTER_LISTS.items():
        found = (
            re.match(pattern, line)
            for line in path.read_text(encoding="utf-8").splitlines()
        )
        listed = {int(m.group(1), 16) for m in found if m}
        listed = {c for c in listed if is_hanzi(c)}
        counts[key] = f"{len(listed & cmap)} / {len(listed)}"
    return counts


def find_chrome() -> str:
    """Return the Chrome binary, or exit with what to do."""
    for candidate in (os.environ.get("CHROME"), *CHROME_CANDIDATES):
        if not candidate:
            continue
        found = candidate if Path(candidate).is_file() else shutil.which(candidate)
        if found:
            return found
    sys.exit("Chrome was not found. Set CHROME to the path of a Chrome binary.")


def render(page: Page, fonts: Path, out: Path, chrome: str, work: Path) -> Path:
    """Write the page, capture it and return the image path."""
    font = fonts / page.font
    if not font.is_file():
        sys.exit(f"{font} does not exist. Build the fonts first.")
    base = BASE_CSS % {
        "font": font.resolve().as_uri(),
        "width": WIDTH,
        "height": HEIGHT,
    }
    css = base + page.css
    body = page.body.format(**coverage(font))
    html = work / f"{page.name}.html"
    html.write_text(
        f"<!doctype html><meta charset=utf-8><style>{css}</style>{body}",
        encoding="utf-8",
    )
    image = out / f"{page.name}.png"
    subprocess.run(
        [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--force-device-scale-factor=1",
            f"--user-data-dir={work / 'profile'}",
            f"--window-size={WIDTH},{HEIGHT}",
            "--virtual-time-budget=8000",
            f"--screenshot={image.resolve()}",
            html.as_uri(),
        ],
        check=True,
        capture_output=True,
    )
    return image


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fonts", type=Path, default=ROOT / "outputs")
    parser.add_argument("--out", type=Path, default=ROOT / "imgs")
    args = parser.parse_args()
    chrome = find_chrome()
    with tempfile.TemporaryDirectory() as tmp:
        for page in PAGES:
            print(render(page, args.fonts, args.out, chrome, Path(tmp)))


if __name__ == "__main__":
    main()

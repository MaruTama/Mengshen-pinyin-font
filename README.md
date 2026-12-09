# Mengshen Pinyin Font

[![version](https://img.shields.io/github/v/release/u21d4e/Mengshen-pinyin-font?label=Version&color=brightgreen)](https://github.com/u21d4e/Mengshen-pinyin-font/releases/latest)
![updated](https://img.shields.io/github/release-date/u21d4e/Mengshen-pinyin-font?label=Updated&color=green)

OpenSource Pinyin font and creation tool that supports homographs (多音字).

支持多音字的 OSS 拼音字体及其制作工具。

OSS の多音字に対応した拼音フォント及びその作成ツールです。

English | [简体中文](./README_zh.md) | [日本語](./README_ja.md)

## Font preview

![explain_serif](./imgs/explain_serif.png)
![explain_handwritten](./imgs/explain_handwritten.png)

## Download and install

**[Download](https://github.com/u21d4e/Mengshen-pinyin-font/releases)**

From a release's Assets, download `Mengshen-Serif.ttf` (serif), `Mengshen-Handwritten.ttf` (handwritten) or `Mengshen-Sans.ttf` (sans).
The version shown inside the font matches the release: "Version 2.001" is release 2.0.1.

In the font menu they are **Mengshen Serif**, **Mengshen Handwritten** and **Mengshen Sans** (in Chinese 萌神宋体, 萌神手写体 and 萌神黑体, in Japanese 萌神明朝体, 萌神手書き体 and 萌神ゴシック体).
Before 3.0.0 the serif font was `Mengshen-HanSerif.ttf`, named "Mengshen-HanSerif" ("Mengshen-Regular" on Windows), and the handwritten font was named "Mengshen-Handwritten". Uninstall the old fonts, install the new ones, and choose the new names again in your documents.

How to install a font:

- [macOS](https://support.apple.com/en-us/HT201749)
- [Windows](https://support.microsoft.com/en-us/help/314960/how-to-install-or-remove-a-font-in-windows)
- [Linux/Unix-based systems](https://github.com/adobe-fonts/source-code-pro/issues/17#issuecomment-8967116)
- [Android](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md)

## Features

A font that displays Japanese, Simplified Chinese, and Traditional Chinese characters.
Pinyin is automatically annotated for Simplified and Traditional Chinese characters.
Homographs (多音字), characters with multiple readings, are automatically switched based on context.
Intended for learners of Chinese and Japanese.

- Automatic pinyin for 16,029 characters
- Context-aware homograph (多音字) switching
- Manual switching via Unicode IVS
- Simplified, Traditional, Japanese, Hiragana, Katakana
- Three styles (Serif, Handwritten, Sans)

| Font | Style | Based on |
| :-: | :-: | :-: |
| Mengshen Serif | Serif | Source Han Serif + M+ M Type-1 |
| Mengshen Handwritten | Handwritten | Xiaolai Mono SC + SetoFontSP |
| Mengshen Sans | Sans | Sarasa Gothic SC |

## How homographs work

To support homographs (多音字), contextual replacement via OpenType GSUB ("rclt" feature) is implemented.
You can also manually switch readings using Unicode IVS (Ideographic Variant Selector).
See the [IVS Setup Guide](./docs/guide/IVS_SETUP_GUIDE.md) for details.

![using_contextual_replacing](./imgs/using_contextual_replacing.gif)
![using_ideographic_variant_selector](./imgs/using_ideographic_variant_selector.gif)

### Use cases

You can use this font in Weibo, Netflix, lyrics, news, MS Word, and more.

Combined with [Language Learning with Netflix](https://chrome.google.com/webstore/detail/language-learning-with-ne/hoombieeljmmljlkjmnheibnpciblicm?hl=en), Chinese subtitles can be shown with pinyin annotations.

![An-example-of-how-to-use](./imgs/An-example-of-how-to-use.png)

- [Microsoft Word Setup](./docs/guide/MICROSOFT_WORD_SETUP.md)

## OS compatibility

|Platform|Automatic pinyin switching (contextual replacement)|Manual pinyin switching (IVS)|Notes|
|:-:|:-:|:-:|:-:|
|Windows|<video src="https://github.com/user-attachments/assets/7478707f-091b-43e5-ab6f-117281ba67ee">Your browser does not support the video tag.</video>|<video src="https://github.com/user-attachments/assets/19b9a839-2504-4f44-96ea-ec28b3836865">Your browser does not support the video tag.</video>|[IME Pad for IVS](./docs/guide/IVS_SETUP_GUIDE.md)|
|Mac|<video src="https://github.com/user-attachments/assets/9d791b54-76f4-43ba-bd1b-dd5db270bf5b">Your browser does not support the video tag.</video>|<video src="https://github.com/user-attachments/assets/62c5567e-5ba0-48b0-b196-fd3db5322dae">Your browser does not support the video tag.</video>|[Character Viewer for IVS](./docs/guide/IVS_SETUP_GUIDE.md)|
|Android|![android-chrome-rclt](imgs/android-chrome-rclt.png)|Magisk module, Chrome only|・[zFont Setup Guide](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md) ・[Magisk module](https://github.com/u21d4e/magisk-module-mengshen-font) (root required, IVS works in Chrome only)|

### Limitations

- Horizontal text only.
- Apps that do not apply the OpenType "rclt" feature always show a homograph's default reading (Microsoft Word needs a setting, see [Word Setup](./docs/guide/MICROSOFT_WORD_SETUP.md)).

## Guides

| Guide | English |
| :-: | :-: |
| Build Guide | [English](./docs/dev/BUILD.md) |
| IVS Setup | [English](./docs/guide/IVS_SETUP_GUIDE.md) |
| Word Setup | [English](./docs/guide/MICROSOFT_WORD_SETUP.md) |
| Android Install | [English](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md) |
| All Documents | [English](./docs/README.md) |

- [Homograph List](./docs/DUOYINZI_DICTIONARY.md)

## Reporting a wrong reading

If a character shows a wrong reading, please report it in [Issues](https://github.com/u21d4e/Mengshen-pinyin-font/issues) (with the character, the word it appears in, and the correct reading).

## Building the fonts

`scripts/build-fonts.sh` builds both styles into `outputs/`. It needs Python with the project's dependencies (`uv sync`), and downloads the otfcc-rs tools it uses (Linux x64 and macOS arm64).

```bash
git submodule update --init res/pinyin-data
uv sync
uv run scripts/build-fonts.sh
```

To build one style only, name it:

```bash
uv run scripts/build-fonts.sh serif
uv run scripts/build-fonts.sh handwritten
uv run scripts/build-fonts.sh sans
```

See the [Build Guide](./docs/dev/BUILD.md) for details and other platforms.

## Font Studio (web app)

The repository also ships **Mengshen Font Studio**, a web app that runs on your own machine. In the browser you can select the fonts, review the license, adjust the pinyin position with a live preview, browse glyphs, inspect homographs and the GSUB table, edit the reading of each character, and export a TTF. No command line is needed after it starts.

![Font Studio: outline detail](./imgs/webapp_font_studio_outline_detail.png)
![Font Studio: homographs](./imgs/webapp_font_studio_duoyinzi.png)

```bash
pip install -e ".[webapp]"
./scripts/webapp.sh
```

Then open <http://localhost:8000>. See [webapp/README.md](./webapp/README.md) for details.

## License

This project is licensed under the SIL Open Font License, Version 1.1. See [LICENSE](./LICENSE) for the full text.

## Acknowledgments

Thank you to the following people and repositories.

- [@NightFurySL2001](https://github.com/NightFurySL2001)-san
- [@lanyizi](https://github.com/lanyizi)-san
- [BPMF IVS](https://github.com/ButTaiwan/bpmfvs)
- [kose-font](https://github.com/lxgw/kose-font)
- [SetoFontSP](https://ja.osdn.net/projects/setofont/releases/p14368)
- [Source-Han-TrueType](https://github.com/Pal3love/Source-Han-TrueType)
- [M+ M Type-1](https://mplus-fonts.osdn.jp/about.html)

## About

We are a group dedicated to learning and promoting the Chinese language.

- [萌神PROJECT](https://mengshen-project.com/)
- [「萌神フォント」誕生しました！](https://note.com/geekzhongwen/n/n7a6f26a885d1)
- [「萌神フォント」Ver.2ができました！](https://note.com/geekzhongwen/n/nf9552d4bdf66)
- [メイカーのための中国語入門 フォント指定だけで拼音がつく萌神フォント開発秘話編](https://booth.pm/ja/items/1888270)

## Donate

[Donation page](./docs/guide/DONATE.md)

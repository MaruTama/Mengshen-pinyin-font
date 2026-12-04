# Mengshen Pinyin Font（萌神拼音字体）

支持多音字的 OSS 拼音字体及其制作工具。

OpenSource Pinyin font and creation tool that supports homographs (多音字).

[![version](https://img.shields.io/github/v/release/MaruTama/Mengshen-pinyin-font?label=Version&color=brightgreen)](https://github.com/MaruTama/Mengshen-pinyin-font/releases/latest)
![updated](https://img.shields.io/github/release-date/MaruTama/Mengshen-pinyin-font?label=Updated&color=green)

> 日本語版: [README_ja.md](./README_ja.md)

----

## 目录 / Contents

- [字体预览 / Font Preview](#字体预览--font-preview)
- [特点 / Features](#特点--features)
- [字体变体 / Font Variants](#字体变体--font-variants)
- [下载 / Download](#下载--download)
- [安装方法 / Installation](#安装方法--installation)
- [使用示例 / Use Cases](#使用示例--use-cases)
- [多音字原理 / How Homographs Work](#多音字原理--how-homographs-work)
- [平台兼容性 / OS Compatibility](#平台兼容性--os-compatibility)
- [限制 / Limitations](#限制--limitations)
- [指南 / Guides](#指南--guides)
- [支持的多音字列表 / Homograph List](#支持的多音字列表--homograph-list)
- [构建字体 / Building the Fonts](#构建字体--building-the-fonts)
- [网页应用 / Web App](#网页应用--web-app)
- [反馈读音错误 / Reporting a Wrong Reading](#反馈读音错误--reporting-a-wrong-reading)
- [许可证 / License](#许可证--license)
- [关于项目 / About](#关于项目--about)
- [致谢 / Acknowledgments](#致谢--acknowledgments)
- [打赏 / Donate](#打赏--donate)

----

## 字体预览 / Font Preview

![explain_han_serif](./imgs/explain_han_serif.png)
![explain_handwritten](./imgs/explain_handwritten.png)
![characteristic_point](./imgs/characteristic_point.png)

----

## 特点 / Features

支持日语、简体中文、繁体中文显示的字体。
简体字和繁体字自动标注拼音。
多音字（同一汉字有多个读音）根据上下文自动切换读音。
主要面向中文、日语学习者。

A font that displays Japanese, Simplified Chinese, and Traditional Chinese characters.
Pinyin is automatically annotated for Simplified and Traditional Chinese characters.
Homographs (多音字) — characters with multiple readings — are automatically switched based on context.
Intended for learners of Chinese and Japanese.

- 16,029个汉字自动标注拼音 / Automatic pinyin for 16,029 characters
- 多音字根据上下文自动切换 / Context-aware homograph (多音字) switching
- 支持通过 IVS 手动切换 / Manual switching via Unicode IVS
- 支持简体字、繁体字、日语汉字、平假名、片假名 / Simplified, Traditional, Japanese, Hiragana, Katakana
- 两种风格（宋体、手写体） / Two styles (Serif, Handwritten)

----

## 字体变体 / Font Variants

| 变体 / Variant | 风格 / Style | 基础字体 / Based on |
| :-: | :-: | :-: |
| Mengshen-HanSerif | 宋体 / Serif | Source Han Serif + M+ M Type-1 |
| Mengshen-Handwritten | 手写体 / Handwritten | Xiaolai Mono SC + SetoFontSP |

----

## 下载 / Download

**[Download/下载](https://github.com/MaruTama/Mengshen-pinyin-font/releases)**

在发布页面的 Assets 中下载 `Mengshen-HanSerif.ttf`（宋体）或 `Mengshen-Handwritten.ttf`（手写体）。
字体内显示的版本号与发布版本对应：例如 "Version 2.001" 即发布版 2.0.1。

From a release's Assets, download `Mengshen-HanSerif.ttf` (serif) or `Mengshen-Handwritten.ttf` (handwritten).
The version shown inside the font matches the release: "Version 2.001" is release 2.0.1.

----

## 安装方法 / Installation

- [macOS](https://support.apple.com/en-us/HT201749)
- [Windows](https://support.microsoft.com/en-us/help/314960/how-to-install-or-remove-a-font-in-windows)
- [Linux/Unix-based systems](https://github.com/adobe-fonts/source-code-pro/issues/17#issuecomment-8967116)
- [Android](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md)

----

## 使用示例 / Use Cases

可在微博、Netflix、歌词、新闻、MS Word 等场景中使用。

You can use this font in Weibo, Netflix, Lyrics, News, MS Word, and more.

与 [Language Learning with Netflix](https://chrome.google.com/webstore/detail/language-learning-with-ne/hoombieeljmmljlkjmnheibnpciblicm?hl=en) 配合使用，可在字幕中同时显示汉字和拼音。

Combined with [Language Learning with Netflix](https://chrome.google.com/webstore/detail/language-learning-with-ne/hoombieeljmmljlkjmnheibnpciblicm?hl=en), Chinese subtitles can be shown with pinyin annotations.

![An-example-of-how-to-use](./imgs/An-example-of-how-to-use.png)

- [Microsoft Word 设置 / Word Setup](./docs/guide/MICROSOFT_WORD_SETUP.md)

----

## 多音字原理 / How Homographs Work

为支持多音字，本字体实现了 OpenType 的上下文替换功能（GSUB 表的 "rclt" 特性）。
也可通过 Unicode IVS（表意文字变体选择器）手动切换读音。
详情请参阅 [IVS 设置指南](./docs/guide/IVS_SETUP_GUIDE.md)。

To support homographs (多音字), contextual replacement via OpenType GSUB ("rclt" feature) is implemented.
You can also manually switch readings using Unicode IVS (Ideographic Variant Selector).
See the [IVS Setup Guide](./docs/guide/IVS_SETUP_GUIDE.md) for details.

![using_contextual_replacing](./imgs/using_contextual_replacing.gif)
![using_ideographic_variant_selector](./imgs/using_ideographic_variant_selector.gif)

----

## 平台兼容性 / OS Compatibility

|平台 / Platform|自动切换读音（上下文替换） / Automatic pinyin switching (Contextual Replacement)|手动切换读音（IVS） / Manual pinyin switching (IVS)|备注 / Notes|
|:-:|:-:|:-:|:-:|
|Windows|<video src="https://github.com/user-attachments/assets/7478707f-091b-43e5-ab6f-117281ba67ee">Your browser does not support the video tag.</video>|<video src="https://github.com/user-attachments/assets/19b9a839-2504-4f44-96ea-ec28b3836865">Your browser does not support the video tag.</video>|[用 IME Pad 输入 IVS / IME Pad for IVS](./docs/guide/IVS_SETUP_GUIDE.md)|
|Mac|<video src="https://github.com/user-attachments/assets/9d791b54-76f4-43ba-bd1b-dd5db270bf5b">Your browser does not support the video tag.</video>|<video src="https://github.com/user-attachments/assets/62c5567e-5ba0-48b0-b196-fd3db5322dae">Your browser does not support the video tag.</video>|[用字符检视器输入 IVS / Character Viewer for IVS](./docs/guide/IVS_SETUP_GUIDE.md)|
|Android|![android-chrome-rclt](imgs/android-chrome-rclt.png)|仅 Magisk 模块 + Chrome / Magisk module, Chrome only|・[zFont 设置指南 / zFont Setup Guide](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md) ・[Magisk 模块 / Magisk module](https://github.com/MaruTama/magisk-module-mengshen-font)（需要 root，IVS 仅在 Chrome 中有效 / root required, IVS works in Chrome only）|

----

## 限制 / Limitations

- 仅支持横排。 / Horizontal text only.
- 不应用 OpenType "rclt" 特性的软件中，多音字始终显示默认读音（Microsoft Word 需要设置，见 [Word 设置](./docs/guide/MICROSOFT_WORD_SETUP.md)）。 / Apps that do not apply the OpenType "rclt" feature always show a homograph's default reading (Microsoft Word needs a setting, see [Word Setup](./docs/guide/MICROSOFT_WORD_SETUP.md)).

----

## 指南 / Guides

| 文档 / Document | 中文 | English |
| :-: | :-: | :-: |
| 字体构建指南 / Build Guide | - | [English](./docs/dev/BUILD.md) |
| IVS 手动切换指南 / IVS Setup | - | [English](./docs/guide/IVS_SETUP_GUIDE.md) |
| Word 设置 / Word Setup | - | [English](./docs/guide/MICROSOFT_WORD_SETUP.md) |
| Android 安装 / Android Install | - | [English](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md) |
| 全部文档 / All Documents | - | [English](./docs/README.md) |

----

## 支持的多音字列表 / Homograph List

- [Homograph List](./docs/DUOYINZI_DICTIONARY.md)

----

## 构建字体 / Building the Fonts

```bash
# Docker 构建（推荐） / Docker generation (recommended)
docker compose -f docker/docker-compose.yml up pipeline-all          # 两种风格 / both styles
docker compose -f docker/docker-compose.yml up pipeline-han-serif    # 仅宋体 / serif only
docker compose -f docker/docker-compose.yml up pipeline-handwritten  # 仅手写体 / handwritten only
```

详情请参阅 [Build Guide (English)](./docs/dev/BUILD.md)。

----

## 网页应用 / Web App

除了命令行构建方式，本仓库还提供本地网页应用 **Mengshen Font Studio**：
可在浏览器中选择字体、确认许可、调整拼音位置（附实时预览）、浏览字形、
查看/验证多音字与 GSUB 表、编辑各字读音，并生成 TTF 文件下载，全程无需使用命令行。

As an alternative to the CLI build, this repo also ships a local web app,
**Mengshen Font Studio**: select fonts, review the license, adjust pinyin
position with a live preview, browse glyphs, inspect/verify homographs and
the GSUB table, edit per-character readings, and export a TTF — all from
the browser, no command line required.

![webapp_font_studio_outline_detail](./imgs/webapp_font_studio_outline_detail.png)
![webapp_font_studio_duoyinzi](./imgs/webapp_font_studio_duoyinzi.png)

```bash
uv venv && uv pip install -e ".[webapp]"
./scripts/webapp.sh
```

浏览器打开 <http://localhost:8000>。详情请参阅 [webapp/README.md](./webapp/README.md)。

Open <http://localhost:8000> in your browser. See [webapp/README.md](./webapp/README.md) for details.

----

## 反馈读音错误 / Reporting a Wrong Reading

发现读音错误时，请在 [Issues](https://github.com/MaruTama/Mengshen-pinyin-font/issues) 中报告（请附上汉字、所在词语和正确读音）。

If a character shows a wrong reading, please report it in [Issues](https://github.com/MaruTama/Mengshen-pinyin-font/issues) (with the character, the word it appears in, and the correct reading).

----

## 许可证 / License

本项目采用 SIL Open Font License 1.1 授权，全文见 [LICENSE](./LICENSE)。

This project is licensed under the SIL Open Font License, Version 1.1. See [LICENSE](./LICENSE) for the full text.

----

## 关于项目 / About

我们是一个致力于学习和推广中文的团队。

We are a group dedicated to learning and promoting the Chinese language.

- [萌神PROJECT](https://mengshen-project.com/)
- [「萌神フォント」誕生しました！](https://note.com/geekzhongwen/n/n7a6f26a885d1)
- [「萌神フォント」Ver.2ができました！](https://note.com/geekzhongwen/n/nf9552d4bdf66)
- [メイカーのための中国語入門 フォント指定だけで拼音がつく萌神フォント開発秘話編](https://booth.pm/ja/items/1888270)

----

## 致谢 / Acknowledgments

感谢以下各位与仓库。

Thank you to the following people and repositories.

- [@NightFurySL2001](https://github.com/NightFurySL2001)-san
- [@lanyizi](https://github.com/lanyizi)-san
- [BPMF IVS](https://github.com/ButTaiwan/bpmfvs)
- [kose-font](https://github.com/lxgw/kose-font)
- [SetoFontSP](https://ja.osdn.net/projects/setofont/releases/p14368)
- [Source-Han-TrueType](https://github.com/Pal3love/Source-Han-TrueType)
- [M+ M Type-1](https://mplus-fonts.osdn.jp/about.html)

----

## 打赏 / Donate

[点击进入打赏页面](./docs/guide/DONATE.md)

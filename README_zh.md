# Mengshen Pinyin Font（萌神拼音字体）

[![version](https://img.shields.io/github/v/release/u21d4e/Mengshen-pinyin-font?label=Version&color=brightgreen)](https://github.com/u21d4e/Mengshen-pinyin-font/releases/latest)
![updated](https://img.shields.io/github/release-date/u21d4e/Mengshen-pinyin-font?label=Updated&color=green)

OpenSource Pinyin font and creation tool that supports homographs (多音字).

支持多音字的 OSS 拼音字体及其制作工具。

OSS の多音字に対応した拼音フォント及びその作成ツールです。

[English](./README.md) | 简体中文 | [日本語](./README_ja.md)

## 字体预览

![explain_serif](./imgs/explain_serif.png)
![explain_handwritten](./imgs/explain_handwritten.png)

## 下载与安装

**[下载](https://github.com/u21d4e/Mengshen-pinyin-font/releases)**

在发布页面的 Assets 中下载 `Mengshen-Serif.ttf`（宋体）、`Mengshen-Handwritten.ttf`（手写体）或 `Mengshen-Sans.ttf`（黑体）。
字体内显示的版本号与发布版本对应：例如 "Version 2.001" 即发布版 2.0.1。

在字体列表中显示为 **萌神宋体**、**萌神手写体** 和 **萌神黑体**（英文环境下为 Mengshen Serif、Mengshen Handwritten 和 Mengshen Sans）。
3.0.0 之前，宋体文件为 `Mengshen-HanSerif.ttf`，字体名为“Mengshen-HanSerif”（Windows 上为“Mengshen-Regular”），手写体的字体名为“Mengshen-Handwritten”。请先删除旧字体再安装新字体，并在文档中重新选择新的字体名。

安装方法：

- [macOS](https://support.apple.com/en-us/HT201749)
- [Windows](https://support.microsoft.com/en-us/help/314960/how-to-install-or-remove-a-font-in-windows)
- [Linux/Unix-based systems](https://github.com/adobe-fonts/source-code-pro/issues/17#issuecomment-8967116)
- [Android](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md)

## 特点

支持日语、简体中文、繁体中文显示的字体。
简体字和繁体字自动标注拼音。
多音字（同一汉字有多个读音）根据上下文自动切换读音。
主要面向中文、日语学习者。

- 16,029个汉字自动标注拼音
- 多音字根据上下文自动切换
- 支持通过 IVS 手动切换
- 支持简体字、繁体字、日语汉字、平假名、片假名
- 三种风格（宋体、手写体、黑体）

| 变体 | 风格 | 基础字体 |
| :-: | :-: | :-: |
| Mengshen Serif（萌神宋体） | 宋体 | Source Han Serif + M+ M Type-1 |
| Mengshen Handwritten（萌神手写体） | 手写体 | Xiaolai Mono SC + SetoFontSP |
| Mengshen Sans（萌神黑体） | 黑体 | Sarasa Gothic SC |

## 多音字原理

为支持多音字，本字体实现了 OpenType 的上下文替换功能（GSUB 表的 "rclt" 特性）。
也可通过 Unicode IVS（表意文字变体选择器）手动切换读音。
详情请参阅 [IVS 设置指南](./docs/guide/IVS_SETUP_GUIDE.md)。

![using_contextual_replacing](./imgs/using_contextual_replacing.gif)
![using_ideographic_variant_selector](./imgs/using_ideographic_variant_selector.gif)

### 使用示例

可在微博、Netflix、歌词、新闻、MS Word 等场景中使用。

与 [Language Learning with Netflix](https://chrome.google.com/webstore/detail/language-learning-with-ne/hoombieeljmmljlkjmnheibnpciblicm?hl=en) 配合使用，可在字幕中同时显示汉字和拼音。

![An-example-of-how-to-use](./imgs/An-example-of-how-to-use.png)

- [Microsoft Word 设置](./docs/guide/MICROSOFT_WORD_SETUP.md)

## 平台兼容性

|平台|自动切换读音（上下文替换）|手动切换读音（IVS）|备注|
|:-:|:-:|:-:|:-:|
|Windows|<video src="https://github.com/user-attachments/assets/7478707f-091b-43e5-ab6f-117281ba67ee">您的浏览器不支持 video 标签。</video>|<video src="https://github.com/user-attachments/assets/19b9a839-2504-4f44-96ea-ec28b3836865">您的浏览器不支持 video 标签。</video>|[用 IME Pad 输入 IVS](./docs/guide/IVS_SETUP_GUIDE.md)|
|Mac|<video src="https://github.com/user-attachments/assets/9d791b54-76f4-43ba-bd1b-dd5db270bf5b">您的浏览器不支持 video 标签。</video>|<video src="https://github.com/user-attachments/assets/62c5567e-5ba0-48b0-b196-fd3db5322dae">您的浏览器不支持 video 标签。</video>|[用字符检视器输入 IVS](./docs/guide/IVS_SETUP_GUIDE.md)|
|Android|![android-chrome-rclt](imgs/android-chrome-rclt.png)|仅 Magisk 模块 + Chrome|・[zFont 设置指南](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md) ・[Magisk 模块](https://github.com/u21d4e/magisk-module-mengshen-font)（需要 root，IVS 仅在 Chrome 中有效）|

### 限制

- 仅支持横排。
- 不应用 OpenType "rclt" 特性的软件中，多音字始终显示默认读音（Microsoft Word 需要设置，见 [Word 设置](./docs/guide/MICROSOFT_WORD_SETUP.md)）。

## 指南

| 文档 | 中文 | English |
| :-: | :-: | :-: |
| 字体构建指南 | - | [English](./docs/dev/BUILD.md) |
| IVS 手动切换指南 | - | [English](./docs/guide/IVS_SETUP_GUIDE.md) |
| Word 设置 | - | [English](./docs/guide/MICROSOFT_WORD_SETUP.md) |
| Android 安装 | - | [English](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md) |
| 全部文档 | - | [English](./docs/README.md) |

- [支持的多音字列表](./docs/DUOYINZI_DICTIONARY.md)

## 反馈读音错误

发现读音错误时，请在 [Issues](https://github.com/u21d4e/Mengshen-pinyin-font/issues) 中报告（请附上汉字、所在词语和正确读音）。

## 构建字体

`scripts/build-fonts.sh` 会把两种风格的字体生成到 `outputs/`。需要安装了项目依赖的 Python（`uv sync`）。脚本会自动下载所需的 otfcc-rs 工具（Linux x64 和 macOS arm64）。

```bash
git submodule update --init res/pinyin-data
uv sync
uv run scripts/build-fonts.sh
```

只构建一种风格时，指定风格名：

```bash
uv run scripts/build-fonts.sh serif
uv run scripts/build-fonts.sh handwritten
uv run scripts/build-fonts.sh sans
```

详情及其他平台的步骤请参阅 [字体构建指南（英文）](./docs/dev/BUILD.md)。

## Font Studio（网页应用）

除了命令行构建方式，本仓库还提供本地网页应用 **Mengshen Font Studio**：可在浏览器中选择字体、确认许可、调整拼音位置（附实时预览）、浏览字形、查看/验证多音字与 GSUB 表、编辑各字读音，并生成 TTF 文件下载，全程无需使用命令行。

![Font Studio: outline detail](./imgs/webapp_font_studio_outline_detail.png)
![Font Studio: homographs](./imgs/webapp_font_studio_duoyinzi.png)

```bash
pip install -e ".[webapp]"
./scripts/webapp.sh
```

浏览器打开 <http://localhost:8000>。详情请参阅 [webapp/README.md](./webapp/README.md)。

## 许可证

本项目采用 SIL Open Font License 1.1 授权，全文见 [LICENSE](./LICENSE)。

## 致谢

感谢以下各位与仓库。

- [@NightFurySL2001](https://github.com/NightFurySL2001)-san
- [@lanyizi](https://github.com/lanyizi)-san
- [BPMF IVS](https://github.com/ButTaiwan/bpmfvs)
- [kose-font](https://github.com/lxgw/kose-font)
- [SetoFontSP](https://ja.osdn.net/projects/setofont/releases/p14368)
- [Source-Han-TrueType](https://github.com/Pal3love/Source-Han-TrueType)
- [M+ M Type-1](https://mplus-fonts.osdn.jp/about.html)

## 关于项目

我们是一个致力于学习和推广中文的团队。

- [萌神PROJECT](https://mengshen-project.com/)
- [「萌神フォント」誕生しました！](https://note.com/geekzhongwen/n/n7a6f26a885d1)
- [「萌神フォント」Ver.2ができました！](https://note.com/geekzhongwen/n/nf9552d4bdf66)
- [メイカーのための中国語入門 フォント指定だけで拼音がつく萌神フォント開発秘話編](https://booth.pm/ja/items/1888270)

## 打赏

[点击进入打赏页面](./docs/guide/DONATE.md)

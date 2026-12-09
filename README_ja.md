# Mengshen Pinyin Font（萌神拼音フォント）

[![version](https://img.shields.io/github/v/release/u21d4e/Mengshen-pinyin-font?label=Version&color=brightgreen)](https://github.com/u21d4e/Mengshen-pinyin-font/releases/latest)
![updated](https://img.shields.io/github/release-date/u21d4e/Mengshen-pinyin-font?label=Updated&color=green)

OpenSource Pinyin font and creation tool that supports homographs (多音字).

支持多音字的 OSS 拼音字体及其制作工具。

OSS の多音字に対応した拼音フォント及びその作成ツールです。

[English](./README.md) | [简体中文](./README_zh.md) | 日本語

## フォントのプレビュー

![explain_serif](./imgs/explain_serif.png)
![explain_handwritten](./imgs/explain_handwritten.png)

## ダウンロードとインストール

**[ダウンロード](https://github.com/u21d4e/Mengshen-pinyin-font/releases)**

リリースの Assets から `Mengshen-Serif.ttf`（宋体）か `Mengshen-Handwritten.ttf`（手書き）か `Mengshen-Sans.ttf`（ゴシック）をダウンロードしてください。
フォントの中に表示されるバージョンはリリースと対応します。たとえば "Version 2.001" はリリース 2.0.1 です。

フォントの一覧では **萌神明朝体**・**萌神手書き体**・**萌神ゴシック体**（英語の環境では Mengshen Serif・Mengshen Handwritten・Mengshen Sans）と表示されます。
3.0.0 より前の宋体は `Mengshen-HanSerif.ttf` で、名前は「Mengshen-HanSerif」（Windows では「Mengshen-Regular」）、手書き体の名前は「Mengshen-Handwritten」でした。古いフォントを削除してから新しいフォントを入れ、文書のフォントを新しい名前で選び直してください。

インストール方法:

- [macOS](https://support.apple.com/en-us/HT201749)
- [Windows](https://support.microsoft.com/en-us/help/314960/how-to-install-or-remove-a-font-in-windows)
- [Linux/Unix-based systems](https://github.com/adobe-fonts/source-code-pro/issues/17#issuecomment-8967116)
- [Android](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md)

## 特徴

日本語・簡体字・繁体字の表示に対応したフォントです。
簡体字・繁体字には拼音（ピンイン）を自動で付与します。
多音字（同じ文字で複数の発音がある漢字）は、文脈に応じて自動的に読みを切り替えます。
中国語・日本語の学習者を主な対象としています。

- 16,029字の漢字に拼音を自動付与
- 多音字を文脈で自動切替
- IVS で手動切替も可能
- 簡体字・繁体字・日本語漢字・ひらがな・カタカナに対応
- 3スタイル（宋体・手書き・ゴシック）

| バリアント | スタイル | ベースフォント |
| :-: | :-: | :-: |
| Mengshen Serif（萌神明朝体） | 宋体 | Source Han Serif + M+ M Type-1 |
| Mengshen Handwritten（萌神手書き体） | 手書き | Xiaolai Mono SC + SetoFontSP |
| Mengshen Sans（萌神ゴシック体） | ゴシック | Sarasa Gothic SC |

## 多音字の仕組み

多音字をサポートするため、OpenType の文脈置換（GSUB テーブルの "rclt" 機能）を実装しています。
また、Unicode IVS（表意文字バリアントセレクター）で手動切替も可能です。
詳細は [IVS セットアップガイド](./docs/guide/IVS_SETUP_GUIDE.md) を参照してください。

![using_contextual_replacing](./imgs/using_contextual_replacing.gif)
![using_ideographic_variant_selector](./imgs/using_ideographic_variant_selector.gif)

### 使用例

微博、Netflix、歌詞、ニュース、MS Word などでご利用いただけます。

[Language Learning with Netflix](https://chrome.google.com/webstore/detail/language-learning-with-ne/hoombieeljmmljlkjmnheibnpciblicm?hl=en) と組み合わせることで、字幕に漢字と拼音を同時表示できます。

![An-example-of-how-to-use](./imgs/An-example-of-how-to-use.png)

- [Microsoft Word での設定](./docs/guide/MICROSOFT_WORD_SETUP.md)

## 各OSでの動作

|プラットフォーム|自動拼音切替（文脈置換）|手動拼音切替（IVS）|備考|
|:-:|:-:|:-:|:-:|
|Windows|<video src="https://github.com/user-attachments/assets/7478707f-091b-43e5-ab6f-117281ba67ee">お使いのブラウザは video タグに対応していません。</video>|<video src="https://github.com/user-attachments/assets/19b9a839-2504-4f44-96ea-ec28b3836865">お使いのブラウザは video タグに対応していません。</video>|[IME パッドで IVS 入力](./docs/guide/IVS_SETUP_GUIDE.md)|
|Mac|<video src="https://github.com/user-attachments/assets/9d791b54-76f4-43ba-bd1b-dd5db270bf5b">お使いのブラウザは video タグに対応していません。</video>|<video src="https://github.com/user-attachments/assets/62c5567e-5ba0-48b0-b196-fd3db5322dae">お使いのブラウザは video タグに対応していません。</video>|[文字ビューアで IVS 入力](./docs/guide/IVS_SETUP_GUIDE.md)|
|Android|![android-chrome-rclt](imgs/android-chrome-rclt.png)|Magisk モジュール + Chrome のみ|・[zFont 設定ガイド](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md) ・[Magisk モジュール](https://github.com/u21d4e/magisk-module-mengshen-font)（root 必要、IVS は Chrome のみ対応）|

### 制限

- 横書きのみに対応しています。
- OpenType の "rclt" 機能を適用しないアプリでは、多音字はいつも既定の読みで表示されます（Microsoft Word は設定が必要です。[Word での設定](./docs/guide/MICROSOFT_WORD_SETUP.md) を参照）。

## ガイド

| ドキュメント | 日本語 | English |
| :-: | :-: | :-: |
| フォントの生成方法 | - | [English](./docs/dev/BUILD.md) |
| IVS 手動切替ガイド | - | [English](./docs/guide/IVS_SETUP_GUIDE.md) |
| Word での設定 | - | [English](./docs/guide/MICROSOFT_WORD_SETUP.md) |
| Android へのインストール | - | [English](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md) |
| ドキュメント一覧 | - | [English](./docs/README.md) |

- [対応多音字一覧](./docs/DUOYINZI_DICTIONARY.md)

## 読みの誤りの報告

読みの誤りを見つけたら、[Issues](https://github.com/u21d4e/Mengshen-pinyin-font/issues) で報告してください（漢字、その字を含む語句、正しい読みを添えてください）。

## フォントの生成

`scripts/build-fonts.sh` が 2 書体を `outputs/` に生成します。プロジェクトの依存パッケージを入れた Python（`uv sync`）が必要です。otfcc-rs のツールはスクリプトがダウンロードします（Linux x64 と macOS arm64）。

```bash
git submodule update --init res/pinyin-data
uv sync
uv run scripts/build-fonts.sh
```

1 書体だけ生成するときは、書体を指定します。

```bash
uv run scripts/build-fonts.sh serif
uv run scripts/build-fonts.sh handwritten
uv run scripts/build-fonts.sh sans
```

詳細とほかの環境での手順は [フォント生成ガイド（英語）](./docs/dev/BUILD.md) を参照してください。

## Font Studio（Web アプリ）

このリポジトリには、手元のマシンで動く Web アプリ **Mengshen Font Studio** も入っています。ブラウザで、フォントの選択、ライセンスの確認、拼音の位置の調整（プレビュー付き）、グリフの閲覧、多音字と GSUB テーブルの確認、字ごとの読みの編集、TTF の書き出しができます。起動したあとはコマンドラインを使いません。

![Font Studio: outline detail](./imgs/webapp_font_studio_outline_detail.png)
![Font Studio: homographs](./imgs/webapp_font_studio_duoyinzi.png)

```bash
pip install -e ".[webapp]"
./scripts/webapp.sh
```

起動したら <http://localhost:8000> を開きます。詳細は [webapp/README.md](./webapp/README.md) を参照してください。

## ライセンス

このプロジェクトは SIL Open Font License 1.1 で提供しています。全文は [LICENSE](./LICENSE) を参照してください。

## 謝辞

以下の方々・リポジトリに感謝します。

- [@NightFurySL2001](https://github.com/NightFurySL2001)-san
- [@lanyizi](https://github.com/lanyizi)-san
- [BPMF IVS](https://github.com/ButTaiwan/bpmfvs)
- [kose-font](https://github.com/lxgw/kose-font)
- [SetoFontSP](https://ja.osdn.net/projects/setofont/releases/p14368)
- [Source-Han-TrueType](https://github.com/Pal3love/Source-Han-TrueType)
- [M+ M Type-1](https://mplus-fonts.osdn.jp/about.html)

## プロジェクトについて

私達は中国語の学習や普及を目的としているグループです。

- [萌神PROJECT](https://mengshen-project.com/)
- [「萌神フォント」誕生しました！](https://note.com/geekzhongwen/n/n7a6f26a885d1)
- [「萌神フォント」Ver.2ができました！](https://note.com/geekzhongwen/n/nf9552d4bdf66)
- [メイカーのための中国語入門 フォント指定だけで拼音がつく萌神フォント開発秘話編](https://booth.pm/ja/items/1888270)

## カンパ

[カンパページはこちら](./docs/guide/DONATE.md)

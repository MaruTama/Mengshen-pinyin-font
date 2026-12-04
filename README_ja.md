# Mengshen Pinyin Font（萌神拼音フォント）

OSS の多音字に対応した拼音フォント及びその作成ツールです。

[![version](https://img.shields.io/github/v/release/MaruTama/Mengshen-pinyin-font?label=Version&color=brightgreen)](https://github.com/MaruTama/Mengshen-pinyin-font/releases/latest)
![updated](https://img.shields.io/github/release-date/MaruTama/Mengshen-pinyin-font?label=Updated&color=green)

> 英語・中国語版: [README.md](./README.md)

----

## 目次

- [フォントのプレビュー](#フォントのプレビュー)
- [特徴](#特徴)
- [フォントの種類](#フォントの種類)
- [ダウンロード](#ダウンロード)
- [インストール方法](#インストール方法)
- [使用例](#使用例)
- [多音字の仕組み](#多音字の仕組み)
- [各OSでの動作](#各osでの動作)
- [制限](#制限)
- [ガイド](#ガイド)
- [対応多音字一覧](#対応多音字一覧)
- [生成方法](#生成方法)
- [Webアプリ](#webアプリ)
- [読みの誤りの報告](#読みの誤りの報告)
- [ライセンス](#ライセンス)
- [プロジェクトについて](#プロジェクトについて)
- [謝辞](#謝辞)
- [カンパ](#カンパ)

----

## フォントのプレビュー

![explain_han_serif](./imgs/explain_han_serif.png)
![explain_handwritten](./imgs/explain_handwritten.png)
![characteristic_point](./imgs/characteristic_point.png)

----

## 特徴

日本語・簡体字・繁体字の表示に対応したフォントです。
簡体字・繁体字には拼音（ピンイン）を自動で付与します。
多音字（同じ文字で複数の発音がある漢字）は、文脈に応じて自動的に読みを切り替えます。
中国語・日本語の学習者を主な対象としています。

- 16,029字の漢字に拼音を自動付与
- 多音字を文脈で自動切替
- IVS で手動切替も可能
- 簡体字・繁体字・日本語漢字・ひらがな・カタカナに対応
- 2スタイル（宋体・手書き）

----

## フォントの種類

| バリアント | スタイル | ベースフォント |
| :-: | :-: | :-: |
| Mengshen-HanSerif | 宋体 | Source Han Serif + M+ M Type-1 |
| Mengshen-Handwritten | 手書き | Xiaolai Mono SC + SetoFontSP |

----

## ダウンロード

**[Download/下载](https://github.com/MaruTama/Mengshen-pinyin-font/releases)**

リリースの Assets から `Mengshen-HanSerif.ttf`（宋体）か `Mengshen-Handwritten.ttf`（手書き）をダウンロードしてください。
フォントの中に表示されるバージョンはリリースと対応します。たとえば "Version 2.001" はリリース 2.0.1 です。

----

## インストール方法

- [macOS](https://support.apple.com/en-us/HT201749)
- [Windows](https://support.microsoft.com/en-us/help/314960/how-to-install-or-remove-a-font-in-windows)
- [Linux/Unix-based systems](https://github.com/adobe-fonts/source-code-pro/issues/17#issuecomment-8967116)
- [Android](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md)

----

## 使用例

微博、Netflix、歌詞、ニュース、MS Word などでご利用いただけます。

[Language Learning with Netflix](https://chrome.google.com/webstore/detail/language-learning-with-ne/hoombieeljmmljlkjmnheibnpciblicm?hl=en) と組み合わせることで、字幕に漢字と拼音を同時表示できます。

![An-example-of-how-to-use](./imgs/An-example-of-how-to-use.png)

- [Microsoft Word での設定](./docs/guide/MICROSOFT_WORD_SETUP.md)

----

## 多音字の仕組み

多音字をサポートするため、OpenType の文脈置換（GSUB テーブルの "rclt" 機能）を実装しています。
また、Unicode IVS（表意文字バリアントセレクター）で手動切替も可能です。
詳細は [IVS セットアップガイド](./docs/guide/IVS_SETUP_GUIDE.md) を参照してください。

![using_contextual_replacing](./imgs/using_contextual_replacing.gif)
![using_ideographic_variant_selector](./imgs/using_ideographic_variant_selector.gif)

----

## 各OSでの動作

|プラットフォーム|自動拼音切替（文脈置換）|手動拼音切替（IVS）|備考|
|:-:|:-:|:-:|:-:|
|Windows|<video src="https://github.com/user-attachments/assets/7478707f-091b-43e5-ab6f-117281ba67ee">お使いのブラウザは video タグに対応していません。</video>|<video src="https://github.com/user-attachments/assets/19b9a839-2504-4f44-96ea-ec28b3836865">お使いのブラウザは video タグに対応していません。</video>|[IME パッドで IVS 入力](./docs/guide/IVS_SETUP_GUIDE.md)|
|Mac|<video src="https://github.com/user-attachments/assets/9d791b54-76f4-43ba-bd1b-dd5db270bf5b">お使いのブラウザは video タグに対応していません。</video>|<video src="https://github.com/user-attachments/assets/62c5567e-5ba0-48b0-b196-fd3db5322dae">お使いのブラウザは video タグに対応していません。</video>|[文字ビューアで IVS 入力](./docs/guide/IVS_SETUP_GUIDE.md)|
|Android|![android-chrome-rclt](imgs/android-chrome-rclt.png)|Magisk モジュール + Chrome のみ|・[zFont 設定ガイド](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md) ・[Magisk モジュール](https://github.com/MaruTama/magisk-module-mengshen-font)（root 必要、IVS は Chrome のみ対応）|

----

## 制限

- 横書きのみに対応しています。
- OpenType の "rclt" 機能を適用しないアプリでは、多音字はいつも既定の読みで表示されます（Microsoft Word は設定が必要です。[Word での設定](./docs/guide/MICROSOFT_WORD_SETUP.md) を参照）。

----

## ガイド

| ドキュメント | 日本語 | English |
| :-: | :-: | :-: |
| フォントの生成方法 | - | [English](./docs/dev/BUILD.md) |
| IVS 手動切替ガイド | - | [English](./docs/guide/IVS_SETUP_GUIDE.md) |
| Word での設定 | - | [English](./docs/guide/MICROSOFT_WORD_SETUP.md) |
| Android へのインストール | - | [English](./docs/guide/HOW_TO_APPLY_FONT_ON_ANDROID.md) |
| ドキュメント一覧 | - | [English](./docs/README.md) |

----

## 対応多音字一覧

- [対応多音字一覧](./docs/DUOYINZI_DICTIONARY.md)

----

## 生成方法

```bash
# Dockerでの生成（推奨）
docker compose -f docker/docker-compose.yml up pipeline-all          # 2 書体とも
docker compose -f docker/docker-compose.yml up pipeline-han-serif    # 宋体のみ
docker compose -f docker/docker-compose.yml up pipeline-handwritten  # 手書きのみ
```

詳細は [フォント生成ガイド（英語）](./docs/dev/BUILD.md) を参照してください。

----

## Webアプリ

コマンドラインでのビルドに加えて、ローカルで動く Web アプリ **Mengshen Font Studio** も同梱しています。
ブラウザ上でフォントを選択し、ライセンスを確認し、拼音の位置をプレビューを見ながら調整し、
グリフを一覧・検索し、多音字と GSUB テーブルを確認・検証し、文字ごとの読みを編集して、
TTF を生成・ダウンロードするところまで、コマンドラインを使わずに行えます。

![webapp_font_studio_outline_detail](./imgs/webapp_font_studio_outline_detail.png)
![webapp_font_studio_duoyinzi](./imgs/webapp_font_studio_duoyinzi.png)

```bash
uv venv && uv pip install -e ".[webapp]"
./scripts/webapp.sh
```

ブラウザで <http://localhost:8000> を開いてください。詳細は [webapp/README.md](./webapp/README.md) を参照。

----

## 読みの誤りの報告

読みの誤りを見つけたら、[Issues](https://github.com/MaruTama/Mengshen-pinyin-font/issues) で報告してください（漢字、その字を含む語句、正しい読みを添えてください）。

----

## ライセンス

このプロジェクトは SIL Open Font License 1.1 で提供しています。全文は [LICENSE](./LICENSE) を参照してください。

----

## プロジェクトについて

私達は中国語の学習や普及を目的としているグループです。

- [萌神PROJECT](https://mengshen-project.com/)
- [「萌神フォント」誕生しました！](https://note.com/geekzhongwen/n/n7a6f26a885d1)
- [「萌神フォント」Ver.2ができました！](https://note.com/geekzhongwen/n/nf9552d4bdf66)
- [メイカーのための中国語入門 フォント指定だけで拼音がつく萌神フォント開発秘話編](https://booth.pm/ja/items/1888270)

----

## 謝辞

以下の方々・リポジトリに感謝します。

- [@NightFurySL2001](https://github.com/NightFurySL2001)-san
- [@lanyizi](https://github.com/lanyizi)-san
- [BPMF IVS](https://github.com/ButTaiwan/bpmfvs)
- [kose-font](https://github.com/lxgw/kose-font)
- [SetoFontSP](https://ja.osdn.net/projects/setofont/releases/p14368)
- [Source-Han-TrueType](https://github.com/Pal3love/Source-Han-TrueType)
- [M+ M Type-1](https://mplus-fonts.osdn.jp/about.html)

----

## カンパ

[カンパページはこちら](./docs/guide/DONATE.md)

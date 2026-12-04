# pinyin font 作り方

## 要件

- 簡体字と繁体字の漢字は拼音が付く
- 簡体字の対象範囲は [通用规范汉字表](https://blogs.adobe.com/CCJKType/2014/03/china-8105.html) に準拠する
- 繁体字の対象範囲は [Big5( 大五碼 )-2003](https://moztw.org/docs/big5/) に準拠する
- 日本の漢字は[常用漢字表（平成22年内閣告示第2号）](https://www.bunka.go.jp/kokugo_nihongo/sisaku/joho/joho/kijun/naikaku/kanji/)に準拠する
- 「ひらがな」「カタカナ」を表示できる

拼音を表示する対象は16026個ある。

### ベースにしたフォント

#### 宋体

[source-han-serif(思源宋体) otf](https://github.com/adobe-fonts/source-han-serif/tree/release/OTF) から、不要な文字を取り除いた [Source-Han-TrueType](https://github.com/Pal3love/Source-Han-TrueType) をベースにしている。
拼音部分には M+ M Type-1 の [mplus-1m-medium.ttf](https://mplus-fonts.osdn.jp/about.html) を利用している。

#### 手書き風

[シャオライ/Xiaolai Font](https://github.com/lxgw/kose-font) をベースにしている。これはグリフ数削減のためにハングル文字(a960 #ꥠ ~ d7fb #ퟻ) を除去して使っている。
拼音部分には [瀬戸フォント](https://ja.osdn.net/projects/setofont/releases/p14368) を利用している。

## 環境要件

### Python環境

Pythonのバージョンは [uv](https://docs.astral.sh/uv/) が `.python-version`（および `pyproject.toml` の `requires-python`）に従って管理する。

```bash
uv python install
uv venv
```

Node.js や Docker CLI など、Python 以外のツールバージョンは [mise](https://mise.jdx.dev/)（`.mise.toml`）で管理する。

```bash
mise install
```

### 外部ツールインストール

#### otfcc（otfcc-rs）

フォントの JSON 展開・ビルドには otfcc 互換 CLI の `otfccdump` / `otfccbuild` を使う。
[caryll/otfcc](https://github.com/caryll/otfcc) v0.10.4 は大きな GSUB alternate lookup（aalt）を書き出すとテーブルが壊れるため（[MaruTama/otfcc-rs#5](https://github.com/MaruTama/otfcc-rs/pull/5)）、修正済みの Rust 移植版 [otfcc-rs](https://github.com/MaruTama/otfcc-rs) を固定コミットでビルドして使う。CLI は caryll otfcc v0.10.4 と同じ（`--version` も `version 0.10.4` と表示される）。Docker イメージ（`docker/Dockerfile`）も同じコミットをビルドしている。

[rustup](https://rustup.rs/) で Rust を入れておく。ツールチェーン（1.97.1）は otfcc-rs の `rust-toolchain.toml` で固定されており、自動で選ばれる。Linux ではリンカとして `cc` が要る（debian/ubuntu なら `sudo apt-get install -y build-essential git`）。macOS / debian/ubuntu 共通：

```shell
git clone https://github.com/MaruTama/otfcc-rs.git ~/otfcc-rs
cd ~/otfcc-rs
git checkout 9f512d836d16d4c155ceb6faf2e20d624c7b204f
cargo build --release --locked

# target/release を PATH の先頭に置く（brew の otfcc-mac64 より優先させる）
export PATH="$HOME/otfcc-rs/target/release:$PATH"

# インストール確認（otfcc-rs のパスが表示されること）
which otfccdump otfccbuild
otfccdump --version
otfccbuild --version
```

`export PATH=...` はシェルの設定ファイル（`~/.zshrc` など）にも書いておく。brew で `otfcc-mac64` を入れている場合は `brew uninstall otfcc-mac64` してもよい。

#### jq

[jq](https://stedolan.github.io/jq/) は、json から少ない労力で値抽出・集計・整形して表示したりできるコマンドです。

##### macOSの場合

```shell
# Xcode をインストールしておく
$ mas install 497799835
# Xcode は最初は [Command line Tools:] リストボックスが空欄になっているため、error になってしまう。
# 以下の対処をすると直る。
# [エラー：xcode-select: error: tool 'xcodebuild' requires Xcode, but active developer directory '/Library/Developer/CommandLineTools' is a command line tools instance](https://qiita.com/eytyet/items/59c5bad1c167d5addc68)

$ brew install jq
```

##### debian/ubuntuの場合

```shell
sudo apt -y install jq
```

## セットアップ

### 1. Gitサブモジュールの初期化

このプロジェクトは拼音データとして外部のGitサブモジュールを使用しています。最初にサブモジュールを初期化する必要があります：

```bash
# プロジェクトのクローン後、サブモジュールを初期化
git submodule update --init --recursive
```

### 2. 依存関係のインストール

```bash
# Python依存関係をインストール
pip install -e .
```

### 3. 開発環境のセットアップ（任意）

#### 開発用依存関係のインストール

```bash
# 開発・テスト用のツールをインストール
pip install -e ".[dev]"
```

#### Git フック（Lefthook）

開発時の品質管理のため、Lefthookを使用してGitフックを設定できます：

```bash
# Lefthookのインストール（macOS）
brew install lefthook

# 追加ツールのインストール（markdownlint, cspellが必要）
npm install -g markdownlint-cli cspell

# Gitフックを有効化
lefthook install

# 設定確認
lefthook version
```

## 基本的なビルド手順

おすすめは Docker を使う方法です。

#### Docker版（完全パイプライン）

下記 1~5 の手順を Docker コンテナ内で実行します。

```bash
cd <PROJECT ROOT>
# han_serifフォントのみ生成
docker-compose -f docker/docker-compose.yml up pipeline-han-serif

# handwrittenフォントのみ生成
docker-compose -f docker/docker-compose.yml up pipeline-handwritten

# 両方のフォントを生成
docker-compose -f docker/docker-compose.yml up pipeline-all
```

### 1. 対象の漢字のunicodeテーブルを作る（省略可能）

[詳細へ](../res/phonics/unicode_mapping_table/README_JP.md)

```bash
cd res/phonics/unicode_mapping_table/
python make_unicode_pinyin_map_table.py
```

### 2. 多音字の辞書を作る（省略可能）

1 の `outputs/merged-mapping-table.txt` の既定の読みを使うので、1 の後に実行する。

[詳細へ](../res/phonics/duo_yin_zi/README_JP.md)

```bash
cd res/phonics/duo_yin_zi/scripts/
python make_pattern_table.py
```

### 3. ベースフォントをJSONにダンプ

glyf table はサイズが大きく閲覧のときに不便なので他のテーブルと分離する。

#### レガシー版

```bash
cd <PROJECT-ROOT>
python src/legacy/make_template_jsons.py <BASE-FONT-NAME>
# 例:
# python src/legacy/make_template_jsons.py ./res/fonts/han-serif/SourceHanSerifCN-Regular.ttf
```

#### リファクタ版

```bash
cd <PROJECT-ROOT>
# han-serif
PYTHONPATH=src python -m refactored.scripts.make_template_jsons --style han_serif
# handwritten
PYTHONPATH=src python -m refactored.scripts.make_template_jsons --style handwritten
```

### 4. 拼音表示用文字の抽出

固定幅の英字フォントのみ対応

#### レガシー版

```bash
cd <PROJECT-ROOT>
python src/legacy/retrieve_latin_alphabet.py <FONT-NAME-FOR-PINYIN>
# 例:
# python src/legacy/retrieve_latin_alphabet.py ./res/fonts/han-serif/mplus-1m-medium.ttf
```

#### リファクタ版

```bash
# han-serif
PYTHONPATH=src python -m refactored.scripts.retrieve_latin_alphabet --style han_serif
# handwritten
PYTHONPATH=src python -m refactored.scripts.retrieve_latin_alphabet --style handwritten
```

### 5. フォント生成

旧ビルダー（`src/legacy/main.py`）は今の出力表を読めない（`outputs/duoyinzi_single.txt` のような番号が飛ぶ表に未対応）ので、生成手順としては案内しない。

#### リファクタ版

```bash
time PYTHONPATH=src python -m refactored.cli.main -t han_serif
# または
time PYTHONPATH=src python -m refactored.cli.main -t handwritten
```

## 開発・テストコマンド

### テストコマンド

```bash
# すべてのテストを実行
python -m pytest tests/ -v

# カバレッジ付きでテストを実行
python -m pytest tests/ --cov=src --cov-report=html

# セキュリティテストを実行
python -m pytest tests/security/ -v

# 特定のテストカテゴリを実行
python -m pytest tests/unit/ -v
python -m pytest tests/integration/ -v
python -m pytest tests/performance/ --benchmark-only

# 開発中のテスト監視
pytest-watch --clear
```

### フォント開発のTDDワークフロー（完全パイプライン）

```bash
# 1. 🔴 Red: 既存機能の特性化テストを作成
python -m pytest tests/integration/test_complete_pipeline.py

# 2. 🔴 Red: 新機能/リファクタリング用テストを書く
python -m pytest tests/unit/test_new_feature.py  # 失敗するはず（Red）

# 3. 🟢 Green: テストを通すための最小限のコードを実装
# ソースファイルを編集...
python -m pytest tests/unit/test_new_feature.py  # 成功するはず（Green）

# 4. 🔵 Refactor: テストを通したままコードを改善
# ソースファイルをリファクタリング...
python -m pytest tests/unit/ tests/security/  # すべて成功するはず

# 5. 🧪 Pipeline: 完全なパイプライン検証
# 辞書生成
cd res/phonics/unicode_mapping_table/
python make_unicode_pinyin_map_table.py

cd res/phonics/duo_yin_zi/scripts/
python make_pattern_table.py

# ベースにするフォントを編集可能の状態（json）にダンプする
# glyf table はサイズが大きく閲覧のときに不便なので他のテーブルと分離する。
# han-serif
PYTHONPATH=src python -m refactored.scripts.make_template_jsons --style han_serif
# handwritten
PYTHONPATH=src python -m refactored.scripts.make_template_jsons --style handwritten

# 拼音表示のための文字を抽出する
# 固定幅の英字フォントのみ対応
# han-serif
PYTHONPATH=src python -m refactored.scripts.retrieve_latin_alphabet --style han_serif
# handwritten
PYTHONPATH=src python -m refactored.scripts.retrieve_latin_alphabet --style handwritten

# フォント生成
# han-serif
time PYTHONPATH=src python -m refactored.cli.main -t han_serif
# handwritten
time PYTHONPATH=src python -m refactored.cli.main -t handwritten

# 6. 🎯 Integration: 完全なテストスイートを実行
python -m pytest tests/ --cov=src

# 7. ✅ Validation: 回帰がないことを確認
python -m pytest tests/integration/test_complete_pipeline.py
```

### 使用している開発支援ツール

#### コード品質・フォーマット

- **black** (>=22.0.0) - コードフォーマッター
- **isort** (>=5.0.0) - インポート文整理
- **flake8** (>=5.0.0) - Pythonリンター
- **mypy** (>=1.0.0) - 型チェッカー

#### セキュリティ

- **bandit** (>=1.7.0) - セキュリティ脆弱性検出

#### ドキュメント・マークダウン

- **markdownlint-cli** - Markdownリンティング・自動修正
- **cspell** - スペルチェック

```bash
# インストール（npm）
npm install -g markdownlint-cli cspell

# または（yarn）
yarn global add markdownlint-cli cspell
```

#### テスト

- **pytest** (>=7.0.0) - テストフレームワーク
- **pytest-cov** (>=4.0.0) - カバレッジ測定
- **pytest-mock** (>=3.0.0) - モック機能
- **pytest-benchmark** (>=4.0.0) - パフォーマンステスト
- **pytest-watch** (>=4.2.0) - ファイル監視テスト実行
- **hypothesis** (>=6.0.0) - プロパティベーステスト

#### Git フック管理

- **lefthook** - Git フック管理（pre-commit/pre-pushで自動実行）

### VS Code設定

VS Codeを使用する場合、以下の拡張機能が推奨されます：

```bash
# 推奨拡張機能（.vscode/extensions.jsonに定義済み）
- ms-python.black-formatter  # Blackコードフォーマッター
- ms-python.isort           # import文整理
- ms-python.flake8          # リンター
- ms-python.mypy-type-checker # 型チェッカー
- streetsidesoftware.code-spell-checker # スペルチェッカー
```

プロジェクトには `.vscode/settings.json` が含まれており、以下が自動設定されます：

- 保存時の自動フォーマット（Black + isort）
- Python 3.11対応の型アノテーション設定
- フォーマッターが環境のツールを使用するよう設定済み

### コードフォーマット設定

- **Black**: コードフォーマッター（88文字幅、自動フォーマット）
- **isort**: インポート文整理（Blackと互換性のあるプロファイル）
- **flake8**: コードリンター（.flake8設定ファイル）
- **設定ファイル**: `pyproject.toml`, `.flake8`
- **VS Code統合**: 保存時自動フォーマット

### スペルチェック設定

- **VS Code統合**: リアルタイムスペルチェック（Code Spell Checker拡張機能）
- **設定ファイル**: `.vscode/settings.json`, `cspell.json`
- **スコープ**: `src/`, `tests/`, `*.md`ファイル

### VS Code 統合

**自動セットアップ**:

1. Code Spell Checker 拡張機能をインストール（推奨拡張機能に含まれています）
2. プロジェクト設定が自動適用されます

**VS Code設定ファイル**:

- `.vscode/settings.json` - ワークスペース設定とプロジェクト固有単語
- `cspell.json` - Code Spell Checker 詳細設定
- `.vscode/extensions.json` - 推奨拡張機能

### Git フック（Lefthook）

開発時の品質管理のため、Lefthookを使用してGitフックを設定できます：

```bash
# Lefthookのインストール（macOS）
$ brew install lefthook

# Gitフックを有効化
$ lefthook install

# 設定確認
$ lefthook version
```

設定されているフック：

- **pre-commit**: コードフォーマット（Black + isort）、リンティング（flake8）、セキュリティチェック、markdownlint（自動修正）、スペルチェック
- **pre-push**: コア機能テスト（unit + security）、基本品質チェック（black / isort / flake8）、セキュリティチェック（bandit）

### 開発時のワークフロー

```bash
# コミット前に自動実行される項目：
# - Pythonコードフォーマット（isort + black）
# - Python構文チェック
# - Pythonリンティング（flake8）
# - セキュリティチェック（shell=True検出など）
# - Markdownリンティング・自動修正（markdownlint）
# - スペルチェック（cspell）

# プッシュ前に自動実行される項目：
# - コア機能テスト（unit + security）

# スペルチェックはVS Codeで統合されているため、リアルタイムで確認可能

# 手動でフォーマット実行
python -m black src/ tests/
python -m isort src/ tests/
python -m flake8 src/ tests/

# 手動でフックをテスト
lefthook run pre-commit
lefthook run pre-push
```

## 技術的メモ

### pinyin表示部のサイズ設定方法

![Pinyin display area size configuration diagram](../imgs/outline.png)

```json
    # han_serif
    METADATA_FOR_PINYIN = {
        "pinyin_canvas":{
            "width"    : 850,   # 拼音表示部の幅
            "height"   : 283.3, # 拼音表示部の高さ
            "base_line": 935,   # ベースラインからの高さ
            "tracking" : 22.145 # 拼音の標準空白幅： Tracking is about uniform spacing across a text selection.
        },
        "expected_hanzi_canvas":{
            "width" : 1000, # 基準にする漢字の表示部の幅
            "height": 1000, # 基準にする漢字の表示部の高さ
        }
    }
```

```json
    # handwritten
    METADATA_FOR_PINYIN = {
        "pinyin_canvas":{
            "width"    : 800,   # 拼音表示部の幅
            "height"   : 300,   # 拼音表示部の高さ
            "base_line": 895,   # ベースラインからの高さ
            "tracking" : 5      # 拼音の標準空白幅： Tracking is about uniform spacing across a text selection.
        },
        "expected_hanzi_canvas":{
            "width" : 1000, # 基準にする漢字の表示部の幅
            "height": 1000, # 基準にする漢字の表示部の高さ
        }
    }
```

refer to [pinyin_glyph.py](https://github.com/MaruTama/Mengshen-pinyin-font/blob/e5d6e9e1770d849d6c17016683faf7c04d028473/src/pinyin_glyph.py#L10-L13), [config.py](https://github.com/MaruTama/Mengshen-pinyin-font/blob/e5d6e9e1770d849d6c17016683faf7c04d028473/src/config.py#L11-L41)

### グリフのコンポーネント化

グリフはコンポーネント化して参照することができる。
再利用によって容量を減らすことができ、アフィン変換で配置するのでサイズ・位置を簡単に設定できる。

参照の利用例：

```json
"cid48219": {
  "advanceWidth": 2048,
  "advanceHeight": 2628.2,
  "verticalOrigin": 1803,
  "references": [
    {
      "glyph": "arranged_ji1", "x": 0, "y": 0, "a": 1, "b": 0, "c": 0, "d": 1
    },
    {
      "glyph": "cid48219.ss00", "x": 0, "y": 0, "a": 1, "b": 0, "c": 0, "d": 1
    }
  ]
},
```

[Apple-The 'glyf' table](https://developer.apple.com/fonts/TrueType-Reference-Manual/RM06/Chap6glyf.html)
> The transformation entries determine the values of an affine transformation applied to the component prior to its being incorporated into the parent glyph. Given the component matrix [a b c d e f], the transformation applied to the component is:

参照時に指定している a-d は、アフィン変換の値である。
今回は、「拡大縮小」と「平行移動」を使うので、a,d (scale) と x,y (move) を指定して使っている。

```math
\begin{align*}
  \begin{pmatrix}
    x' \\
    y' \\
  \end{pmatrix}
    =
  \begin{pmatrix}
    a & c & e \\
    b & d & f \\
  \end{pmatrix}
  \begin{pmatrix}
    x \\
    y \\
    1 \\
  \end{pmatrix}
\end{align*}
 ```

<!-- Ref.[extract rotation, scale values from 2d transformation matrix](https://stackoverflow.com/questions/4361242/extract-rotation-scale-values-from-2d-transformation-matrix)
Matrix can calculate the scale, rotation, and shift at one time by raising the dimension.   -->

> [!NOTE]
> 以前は「otfccbuild の仕様か OpenType の仕様か不明だが、a と d が同じ値だとグリフが消失する」とされ、d にオフセット（`DELTA_4_REFLECTION = 0.001`）を加えていた。otfcc v0.9.6 / v0.10.4 では再現せず、`a == d` で `han_serif` を丸ごとビルドしても、グリフ数は同じで、空になるグリフはなく、FreeType での描画でも拼音はすべて表示された。そのためオフセットは削除し、拼音の文字は等倍率で拡縮している。CoreText / DirectWrite / Android では未確認なので、グリフが消える場合は issue で知らせてほしい。

### feature tag

`aalt` は代替文字の表示のために設定している。
  `aalt_0` は `gsub_single`. 拼音が一つのみの漢字 + 記号とか。置き換え対象が一つのみのとき
  `aalt_1` は `gsub_alternate`. 拼音が複数の漢字

`rclt` は多音字の置換に利用している。この feature は (文脈連鎖依存の置換、文脈依存の異体字) の表示のために利用できる。
  1 字置換は 熟語の中で 0~1 文字だけ拼音が変化する語句
  複数字置換は 熟語の中で 2 文字以上拼音が変化する語句
  重なり語句は 別の語句の一部になっていて読みが食い違う、または含む語句にだけ必要な置き換えがある語句
  [詳細へ](../res/phonics/duo_yin_zi/README_JP.md)

出力ファイルと GSUB の lookup 名は次のとおり。

| 呼び名 | 出力ファイル | rclt の lookup | 字ごとの lookup |
| --- | --- | --- | --- |
| 1 字置換 | `outputs/duoyinzi_single.txt` | `lookup_rclt_0` | `lookup_single_N` |
| 複数字置換 | `outputs/duoyinzi_multi.json` | `lookup_rclt_1` | `lookup_multi_N` |
| 重なり語句 | `outputs/duoyinzi_overlap.json` | `lookup_rclt_2` | `lookup_overlap_N` |

## 仕様（制約）

- このフォントは横書きのみ想定
- glyf table は 65536 までしか格納できない
- glyf table は大きいので別の json として保存している
- 重複して定義されている漢字（ ⺎:U+2E8E, 兀:U+5140, 兀:U+FA0C と 嗀:U+55C0, 嗀:U+FA0D ）は、元のフォントの cmap が同じグリフを指していれば同じ拼音付きグリフを共有する（han_serif）。元のフォントが別々のグリフを持つ場合（handwritten の U+FA0C・U+FA0D）は、それぞれに拼音を付ける
- 拼音のグリフとして使えるフォントは等幅英字のみ
- python の標準ライブラリの json は dict に変換すると肥大化して遅くなるので、 [orjson](https://github.com/ijl/orjson) を利用する
    refer to [Choosing a faster JSON library for Python](https://pythonspeed.com/articles/faster-json-library/),
    [PythonのJSONパーサのメモリ使用量と処理時間を比較してみる](https://postd.cc/memory-use-and-speed-of-json-parsers/)

- ss00 - 20 まで
    [Tag: 'ss01' - 'ss20'](https://docs.microsoft.com/en-us/typography/opentype/spec/features_pt#-tag-ss01---ss20)
- glyf table 内の 拼音 は簡易表記(yī -> yi1) にする

- 呣 m̀, 嘸 m̄, 欸 ê̄ のように合成済みコードポイントが無い拼音文字も読みに含める。拼音フォントに無い文字は [res/fonts/custom_pinyin_glyphs/](/res/fonts/custom_pinyin_glyphs) の合成グリフで補う（再生成: `python tools/make_bundled_pinyin_glyphs.py`）
- 拼音の a は中国の学校で教える一階建ての ɑ に統一する（a ā á ǎ à、両スタイル）。同じバンドルの `overrides` でフォント本来の二階建てグリフを置き換える: han_serif は mplus の ɑ + 声調記号、handwritten は Seto フォントの ǎ の本体 + 各声調記号
- [overwrite.txt](/res/phonics/unicode_mapping_table/overwrite.txt) は色々な目的のために追加している
    pypinyin で取得できない漢字
    発音の優先度の調整
    儿 の r の追加
    軽声の追加、重複する漢字は同じ発音にする

- IVS は

| code | Pinyin glyf |
| ---: | :--- |
| 0xE01E0 | 何もないグリフ |
| 0xE01E1 | 標準的な拼音 |
| 0xE01E2 | 以降、異読の拼音 |

- ssXX と拼音の対応は以下のようにする
    -> ssXX に標準的な拼音を入れないと cmap_uvs で標準の読みに戻す場合に、すぐにGSUBが効いて元に戻ってしまう。そのため、ss01 に標準的な拼音に戻す用のグリフを用意する.

| 命名規則 | グリフタイプ |
| :--- | :--- |
| hanzi_glyf | 標準の読みの拼音 |
| hanzi_glyf.ss00 | 拼音の無い漢字グリフ。設定を変更するだけで拼音を変更できる |
| hanzi_glyf.ss01 | （異読の拼音があるとき）標準の読みの拼音（hanzi_glyf と重複するが GSUB の置換（多音字のパターン）を無効にして強制的に置き換えるため） |
| hanzi_glyf.ss02 | （異読の拼音があるとき）以降、異読な拼音 |

- lookup table の名前は自由だけど、どこから参照しているか分かりやすくするために名前を以下のようにする

| lookup table name | reference source |
| ---: | :--- |
| lookup_single_N | 1 字置換（N は読みの番号。2 から） |
| lookup_multi_N | 複数字置換 |
| lookup_overlap_N | 重なり語句 |

- [duoyinzi_single.txt](../outputs/duoyinzi_single.txt) の 1~n の並びは、[merged-mapping-table.txt](../outputs/merged-mapping-table.txt) に従う。1 が標準的な読み. ss01 と合わせる

    ```csv
    U+5F3A: qiáng,qiǎng,jiàng  #强
    ```

    ```csv
    1, 强, qiáng, [~调|~暴|~度|~占|~攻|加~|~奸|~健|~项|~行|~硬|~壮|~盗|~权|~制|~盛|~烈|~化|~大|~劲]
    2, 强, qiǎng, [~求|~人|~迫|~辩|~词夺理|~颜欢笑]
    3, 强, jiàng, [~嘴|倔~]
    ```

- lookup rclt は、読みのパターンごとにまとめる。 `lookup_rclt_0` は 1 字置換。 `lookup_rclt_1` は 複数字置換。 `lookup_rclt_2` は 重なり語句。
- [duoyinzi_multi.json](../outputs/duoyinzi_multi.json) と [duoyinzi_overlap.json](../outputs/duoyinzi_overlap.json) は Glyphs like な記述
- [duoyinzi_overlap.json](../outputs/duoyinzi_overlap.json) の ignore tag では 影響する漢字に ' をつける

## 利用している用語

![Typography terminology diagram](../imgs/terminology.png)

## 参考資料

## 多音字

- [中国語の多音字辞典（Chinese Duoyinzi Dictionary）](https://dokochina.com/duoyinzi.htm)
- [ユーウェン中国語講座 - 多音字](https://yuwen.zaich.com/intermediate/duoyinzi)
- [常用多音字表](http://xh.5156edu.com/page/18317.html)
- [104个汉字多音字一句话总结](http://news.sina.com.cn/c/2017-03-19/doc-ifycnikk1155875.shtml)

## 辞書サイト

- [baidu汉语](https://hanyu.baidu.com/)
- [汉典](https://www.zdic.net/)

## 規格

- [OpenType™ Feature File Specification](http://adobe-type-tools.github.io/afdko/OpenTypeFeatureFileSpecification.html#5f-gsub-lookuptype-6-chaining-contextual-substitution)
- [西暦表記を元号による表記にするフォント](http://mottainaidtp.seesaa.net/article/425166883.html)
- [IVD/IVSとは](https://mojikiban.ipa.go.jp/1292.html)
- [OpenType フォント・フォーマット](https://aznote.jakou.com/prog/opentype/index.html)

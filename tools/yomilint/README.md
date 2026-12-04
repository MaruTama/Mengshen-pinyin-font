# yomilint

親字に読みの注釈を付けるフォント（拼音、注音、ふりがななど）を検証するツールです。
完成したフォントファイルと仕様ファイルだけを見て、「正しい読みが付くか」を確かめます。

設計は [docs/spec/ANNOTATION_FONT_LINT_DESIGN.md](../../docs/spec/ANNOTATION_FONT_LINT_DESIGN.md)
にあります。`yomilint` は仮の名前です。

## 使い方

`fonttools` と `uharfbuzz`（0.56.3 以上）が要ります（Python 3.11 以上）。HarfBuzz 12.3.0〜14.5.0
（uharfbuzz 0.53.2〜0.56.2）は、グリフが 32768 個を超えるフォントで結果が安定しないので、
そういうフォントを渡すとエラーで止まります。`opentype-sanitizer` を
入れると、`format/ots` の検査も走ります。

```bash
cd tools/yomilint
python -m yomilint check ../../outputs/Mengshen-HanSerif.ttf --spec mengshen.toml
python -m yomilint check FONT --spec SPEC --format json
python -m yomilint check FONT --spec SPEC --select context/
python -m yomilint check FONT --spec SPEC --fail-on warn
```

終了コードは、ERROR が 1 件でもあれば 1、仕様ファイルやデータが読めなければ 2 です。

### HTML の報告

```bash
python -m yomilint check FONT --spec SPEC --format html > report.html
python -m yomilint check FONT --spec SPEC --format html --baseline known.json --limit 200
```

1 つのファイルで完結する HTML を標準出力に出します（フォントは 1 つだけ。外部の資源を
読まず、ライトとダークの両方の配色に合わせ、スマートフォンの幅でも横にはみ出しません）。
上に要約（フォントのパス、検査ごとの件数、errors / warnings / known）、下に検査ごとの
指摘を並べます。`context/phrase` で落ちた語句には、**期待**と**実際**の描画を横に並べます。

- **実際**: 検査が語句をシェーピングして得たグリフ列。
- **期待**: 語句の各字について、期待の読みを示すグリフ。字の既定のグリフ、IVS が選ぶ
  グリフ、`aalt` が出すグリフのうち、resolver で読むと期待の読みになる最初のもの。そういう
  グリフがフォントにない字は、破線の枠と `no glyph for this reading` を出します。
- 期待と実際で読みが違う位置は、赤い枠、`differs` の文字、読みの太字で示します（色だけに
  頼りません）。各グリフの下に読みとグリフ名を添えます。
- グリフ数が語句の字数と違うときは、実際のグリフ列をそのまま描き、位置ごとの比較はしません。

描画は fontTools の `SVGPathPen` で作った輪郭の `<path>` です。同じグリフは 1 回だけ
`<defs>` に定義して `<use>` で使うので、62,000 グリフのフォントでもファイルは小さく
（HanSerif で 58 語句を描いて約 600 KB）、フォントは埋め込みません。輪郭が読めない
グリフは描画を省き、文字だけを出します。フォントや辞書の
文字列はすべて `html.escape` を通し、グリフ名は id に使いません（グリフ番号を使います）。

`--limit N` は検査ごとに出す指摘の件数です（既定: 端末 10、HTML 100。残りは件数だけ）。
`--format json` は切り詰めません。`diff` に HTML はありません。

### リリース間の差分

2 つのフォントを同じ仕様ファイルで読み、何が変わったかを報告します。検査ではなく
報告なので、差分があっても終了コードは 0 です。

```bash
python -m yomilint diff OLD.ttf NEW.ttf --spec mengshen.toml
python -m yomilint diff OLD.ttf NEW.ttf --spec mengshen.toml --format json
python -m yomilint diff OLD.ttf NEW.ttf --spec mengshen.toml --limit 50 --exit-code
```

- **既定の読み**: cmap の文字を 1 文字ずつシェーピングして出る読みが変わった文字。
  片方にしかない文字は、追加と削除に分けます。
- **語句**: 仕様の語句表の語句をシェーピングした読みが変わったもの。期待と合っているかで
  `pass->fail`、`fail->pass`、`fail->fail`（失敗のまま読みが変わった）に分けます。
- **グリフ**: グリフ数、増減した名前、GSUB の lookup 数。

`--limit N` は端末向けの各一覧に出す件数です（既定 20、残りは件数）。`--format json` は
切り詰めません。`--exit-code` を付けると、差分があれば終了コードが 1 になります。
フォントや仕様ファイルが読めなければ 2 です。語句の比べ方は `context/phrase` と同じで、
1 字が 1 グリフになることを前提にしています。2 つのフォントの一方にしかない字を含む語句は、その側の読みを
「なし」として失敗に数えます。

### 既知の問題を除く

古い問題が残っているフォントでも、新しく増えた問題だけを失敗にできます。

```bash
python -m yomilint baseline FONT --spec SPEC -o known.json
python -m yomilint check FONT --spec SPEC --baseline known.json
```

`known.json` に載っている指摘（検査 ID と対象の組）は数えません。載っているのに出なく
なった指摘は「known but no longer found」と表示するので、一覧から消してください。
仕様ファイルの `[ignore] path` に書いておくこともできます。

一覧にはフォントの名前が入らないので、フォントごとに別のファイルにしてください。
1 つの一覧で 2 つのフォントを検査すると、片方にしかない指摘が、もう片方で
「no longer found」と表示されます。

`--select` を付けると、その検査の指摘だけを一覧にします。複数回指定できます。

```bash
python -m yomilint baseline FONT --spec SPEC \
  --select geometry/centered --select geometry/line-gap \
  --select geometry/no-overlap -o known.json
```

Mengshen のリリース版は、`baselines/` に次の 3 種の指摘を登録してあります。`geometry/centered`
（許容の 0.01 em を超える字母の置き方）、`geometry/line-gap`（横書きの本文ではほぼ現れない字との
間隔。HanSerif は U+3031、Handwritten は U+0326）、`geometry/no-overlap`（Handwritten で拼音の
下端を囲む枠が背の高い字の枠に重なる 4 字（謗・谤・轰・𬒈）。線は触れていない）です。どれも読みが出ない欠陥ではないので、登録しておき、
読みの欠け（`coverage/`）、語句（`context/`）、GSUB が読めないこと（`format/`）、送り幅のずれ
（`geometry/advance-matches-base`）は残して失敗にします。
2 つの書体は同じ仕様ファイルを使うので、`[ignore] path` ではなく `--baseline` で渡します。

```bash
python -m yomilint check FONT --spec mengshen.toml --baseline baselines/Mengshen-HanSerif.json
python -m yomilint check FONT --spec mengshen.toml --baseline baselines/Mengshen-Handwritten.json
```

`--select` なしの `baseline` は本物の欠陥まで隠すので使いません。フォントを作り直して指摘が変わったら、
上の `--select` 付きの `baseline` で作り直してください。ビルド済みフォントの検査は
`scripts/check-built-fonts.sh` が、この 2 つの `check` と GSUB のテストをまとめて実行します
（`ci-pipeline.yml` と `release.yml` が呼びます）。

`line-gap` は `glyf` の bbox で測るので、CFF のフォント（`glyf` がない）では何も
報告しません。

## 今ある検査

| ID | 重大度 | 検査すること |
| --- | --- | --- |
| `coverage/charset-has-glyph` | ERROR | 辞書の文字がすべてフォントにある |
| `coverage/charset-has-reading` | ERROR | 既定のグリフに注釈がある |
| `coverage/default-reading` | ERROR | 既定の読みが辞書の先頭の読みと一致する |
| `coverage/all-readings-reachable` | ERROR | 辞書の読みすべてに、切り替えで届くグリフがある |
| `context/phrase` | ERROR | 語句をシェーピングした結果の読みが期待どおりである |
| `context/phrase-in-sentence` | ERROR | 語句の前後にほかの文字を置いても、読みが変わらない |
| `context/isolated-default` | ERROR | 多音字を単独で置くと既定の読みになる |
| `context/rule-conflict` | WARN | 同じ feature の別々の lookup が、完全に同じ文脈に違う置き換えをする規則を持っていない |
| `context/unreachable-rule` | WARN | 同じ lookup の前の規則が合うところすべてで合うため、決して働かない規則がない |
| `context/feature-always-on` | WARN | 文脈で読みを選ぶ lookup が、既定で有効な機能（`[context] default_features`）から届く |
| `select/ivs-order` | ERROR | 異体字セレクタの n 番目が、辞書の n 番目の読みを表示する |
| `select/ivs-none` | WARN | 注釈なしを選ぶセレクタがある |
| `select/aalt-covers-readings` | ERROR | `aalt` の候補が、注釈なしと全部の読みを辞書の順に並べている |
| `resolve/methods-agree` | WARN | 部品から求めた読みと、グリフ名から求めた読みが一致する |
| `geometry/no-clipping` | ERROR | 注釈が usWinAscent と usWinDescent の範囲に収まる |
| `geometry/no-overlap` | ERROR | 注釈が親字と重ならず、`[geometry] min_gap` 以上離れている |
| `geometry/advance-matches-base` | ERROR | 読みを切り替えても送り幅が変わらない |
| `geometry/annotation-within-advance` | WARN | 注釈が送り幅からはみ出さない |
| `geometry/centered` | WARN | 注釈の中央が送り幅の中央から `[geometry] center_tolerance`（em に対する比、既定 0.01）以内にある |
| `geometry/baseline-aligned` | WARN | 注釈のベースラインがグリフ間でそろっている（許容 `baseline_tolerance`、em に対する比、既定 0.001） |
| `geometry/min-scale` | WARN | 長い読みの縮小率が `[geometry] min_scale`（既定 0.6）以上である（基準は最も多い大きさ） |
| `geometry/line-gap` | WARN | hhea の行送りで、隣の行の注釈と、フォントのどのグリフ（英字の下に出る部分も）も `min_gap` 以上離れている |
| `format/glyph-count` | WARN | グリフ数に余裕がある |
| `format/tables-parse` | ERROR | fontTools が全テーブルを読める |
| `format/no-circular-reference` | ERROR | 複合グリフに循環参照がない |
| `format/ots` | ERROR | OpenType Sanitizer を通る（入っていなければ走らない） |

寸法の検査（`geometry/`）は、複合グリフの部品を親字と注釈に分けて測ります。
仕様ファイルに `[resolver.letters]` がなく、注釈の字母が cmap にもないフォントでは、
分けられないので何も報告しません。字母が本体と声調記号などの合成グリフでも、1 つの字母として
扱います。`centered`、`baseline-aligned`、`line-gap` は注釈が親字の上か下にあるとき
（`position` が `top` か `bottom`）だけ見ます。`center_tolerance` と
`baseline_tolerance` は em に対する比（0 以上 1 未満）で、範囲外の値は仕様ファイルの
エラーです。
各検査の定義は設計書の 5 章にあります。

規則の静的解析（`context/rule-conflict`、`unreachable-rule`、`feature-always-on`）は、
シェーピングせずに GSUB の文脈規則（lookup type 5 と 6）を読みます。定義と、検出しない
ものは設計書の 5 章にあります。`unreachable-rule` と `rule-conflict` の指摘は、規則の位置
でなく「機能: 規則の文脈」を対象にするので、baseline は規則がずれても変わりません（位置は
メッセージに ttx の番号で出ます）。`feature-always-on` が「既定で有効」とみなす機能は、
仕様ファイルの `[context] default_features = ["rclt", "calt"]` で変えられます（省略時は
ccmp locl rvrn rlig calt clig liga rclt vert vrt2 ltra ltrm rtla rtlm）。

検査が例外で止まったときは、その検査の指摘として「the check could not run」を出し、
ほかの検査は続けます。壊れたテーブルが 1 つあっても、残りの結果は得られます。

設計書の最小版の検査、寸法の検査（`geometry/`）、規則の静的解析（`context/` の 3 つ）は、
これで全部です。リリース間の差分は `diff` コマンド、HTML の報告は `--format html` です。
元のフォントとの差分（`source/`）など、まだないものは設計書の冒頭にまとめてあります。

## 開発

テストは、fontTools で作る小さな試験用フォント（`tests/fontmaker.py`）を使います。
検査ごとに、通るフォントと、その検査だけが落ちるように壊したフォントを用意します。

```bash
cd tools/yomilint
python -m pytest
```

リポジトリのルートの `pytest.ini` ではなく、`tools/yomilint/pytest.ini` の設定で動きます。`src/` とは互いに
import しません。

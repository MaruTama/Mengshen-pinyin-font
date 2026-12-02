# 多音字について

語句は 3 つに分ける。

- 1 字置換: 熟語の中で 0~1 文字だけ拼音が変化する語句
- 複数字置換: 熟語の中で 2 文字以上拼音が変化する語句
- 重なり語句: 別の語句の一部になっていて、読みが食い違う語句、または含む語句にだけ必要な置き換えがある語句（例: 着手 と 背着手、得起 と 禁得起）

出力ファイルと GSUB の lookup 名は次のとおり。

| 呼び名 | 出力ファイル | rclt の lookup | 字ごとの lookup |
| --- | --- | --- | --- |
| 1 字置換 | `outputs/duoyinzi_single.txt` | `lookup_rclt_0` | `lookup_single_N` |
| 複数字置換 | `outputs/duoyinzi_multi.json` | `lookup_rclt_1` | `lookup_multi_N` |
| 重なり語句 | `outputs/duoyinzi_overlap.json` | `lookup_rclt_2` | `lookup_overlap_N` |

# ファイル構成

```text
outputs
   ├── duoyinzi_single.txt          <- make_pattern_table.py によって生成される
   ├── duoyinzi_multi.json         <- make_pattern_table.py によって生成される
   └── duoyinzi_overlap.json <- 重なり語句のみで使う
```

3 つとも、手で書く 1 つの語句表 `phrases.txt` から `make_pattern_table.py` が作る。
語句をどの種類（1 字置換・複数字置換・重なり語句）に入れるか、`.ssNN` の番号、lookup の名前は、
`outputs/merged-mapping-table.txt` の読みの並び（先頭が既定の読み）から決まる。

語句をどの種類に置くか、足す・消す・既定の読みが変わったときの手順は、プロジェクトのスキル `.claude/skills/phrase-pattern/SKILL.md` にまとめてある。

## duoyinzi_single.txt の番号（order）について

各行は `order, 漢字, 拼音, [パターン...]` の形式で、先頭の `order` は
その拼音が `merged-mapping-table.txt`（＝その漢字が持つ読みのリスト、GSUB の
`ss` 番号に対応）の中で何番目に登録されているか（添字 + 1）を表す。
パターンを持つ読みだけを連番で振り直したものではない。

そのため、ある漢字の読みの中にパターンを持たない読み（用例が乏しい異読み等）
が挟まっていると、`order` の番号は欠番を含んだまま歯抜けになる。

例えば `豁`（U+8C41）は `merged-mapping-table.txt` 上で
`huò, huá, huō, hè` の順で4つの読みを持つが、`huá` は熟語辞書
（`phrases.txt`）に用例が無くパターンを作れないため、
`duoyinzi_single.txt` には行として出力されない。しかし `huō` は
読み順で3番目（`huò`=1, `huá`=2, `huō`=3）なので、`order` は
`2` ではなく `3` になる。

```text
1, 豁, huò, [~亮|~免|~然|~达]
3, 豁, huō, [~口|~出去]
```

もしパターン無しの読みに用例（実在の熟語・人名等）を追加できるなら
`phrases.txt` に1行追加して `make_pattern_table.py` を
再実行すれば、その番号の歯抜けは解消される。実際に `种`（U+79CD）は
かつて `chóng` 読み（北宋の武将の姓氏「种」）の用例が無く歯抜けだったが、
史実の人名 `种谔`（Chóng È）をパターンとして追加したことで
`1, 种, zhǒng` → `2, 种, chóng` → `3, 种, zhòng` と連続するようになった。

この `order` がフォント内の `ss` スロット番号と直接対応しているため、
`make_pattern_table.py` の `export_single_table()` を書き換える場合や
手動でこのファイルを編集する場合は、パターンの有無に関わらず
**読み順（merged-mapping-table.txt の並び）に揃えた番号を維持すること**。
連番に詰め直すと GSUB の `ss` 参照とズレて誤った拼音バリアントに
置換される（過去に実際発生した不具合。詳細はコミット
`fix: correct GSUB ss indices to match merged-mapping-table reading order` を参照）。

```text
.
├── phrases.txt                       <- 多音字の語句表（編集可能。手で書くのはこれだけ。字ごとに並ぶ）
└── scripts
    ├── format_phrases.py             <- phrases.txt を字ごとに並べ直す（見出しも作る。--check あり）
    ├── make_pattern_table.py         <- phrases.txt から outputs の 3 つの表を作る
    ├── phrase_source.py              <- 語句表の読み込み、検査、振り分け、重なり語句の規則（標準ライブラリのみ）
    ├── pinyin_getter.py
    └── validate_phrase.py            <- 検査と振り分けの表示だけ（outputs は書かない）
```

## phrases.txt の書式

- 1 行に 1 語句、`語句: 読み/読み/...`（字ごとに 1 音節。声調記号つき）
- 空行と `#` で始まる行（見出し・注釈）は読み飛ばす
- 語はどこに足してもよい。足したら `format_phrases.py` を実行する。ファイルは字ごと（節の字の既定の読みの拼音順、節の中は読みごと、その中は語が短い順）に並び、見出しはツールが作る。手で並べない（`--check` で整形済みか調べられる）
- 並びは生成物に影響しない（`make_pattern_table.py` が語の長さと文字コードで並べ直す）
- どの種類に入るかは書き手が選ばない。既定の読みが変わっても語句を動かす必要はない

# 生成手順

`merged-mapping-table.txt` の既定の読みを使うので、先に `res/phonics/unicode_mapping_table/make_unicode_pinyin_map_table.py` を実行する（読みを変えたときだけ）。

```sh
# phrases.txt を字ごとに並べ直す（語を足したら。--check は書かずに調べるだけ）
$ python format_phrases.py

# 検査と振り分けの表示だけ（省略可能）
$ python validate_phrase.py

# パターンテーブル生成（検査も行う）
$ python make_pattern_table.py
```

どちらもこのファイルからの相対パスで読み書きするので、どのディレクトリから実行してもよい（`--source`、`--mapping`、`--out-dir` で変えられる）。
検査で止まると `Error:` と理由を出し、終了コード 1 で終わる。そのとき outputs は 1 つも書き換えない。

語句表を変えたら、`make_pattern_table.py` を実行した後に（順番が大事）、リポジトリのルートで `python tools/make_duoyinzi_dictionary.py` を実行して `docs/DUOYINZI_DICTIONARY.md` を作り直す（`--check` で古さだけ調べられる）。

## 検査（止まる誤り）

- 書式（`:` が無い、音節の数が字数と違う）
- 同じ語句が 2 回以上ある
- `merged-mapping-table.txt` に無い字、その字の読みに無い読み
- 同じ読みで含み合い、含む語句が何も足さない（例: 1 字置換どうしの 阿谀 と 胶阿谀、複数字置換どうしの 着得 と 来着得。短い方だけ残す）

## 振り分け

「既定でない読みの字」は、字の位置ごとに語句の読みと既定の読みを比べて数える（同じ字が 2 回出れば 2 回数える。軽声も既定と違えば数える）。

1. 重なり語句: 語句 A が別の語句 B の一部で、次のどちらかのとき、A と B（と、含み合いでつながった語句）を 1 つの族にする。例: 着手（zhuó）と 背着手（zhe）、轴子 と 大轴子・压轴子、得起（de）と 禁得起（jīn/de）
   - B の中の A の位置の読みが A の読みと食い違う
   - 読みは同じで、A に既定でない読みの字があり、B には A の規則が置き換えない既定でない読みの字もある（A が複数回出るときは、その全部の位置で数える）。A の規則が先に働くと B の規則が一致しなくなるので、B を先に働かせる。A に既定でない読みの字が無いなら、A は何も置き換えないので族にしない。B が A に何も足さないなら書きすぎでエラー
2. 複数字置換: 残りのうち、既定でない読みの字が 2 個以上の語句（`make_multi_table()`）
3. 1 字置換: 残りのうち、0〜1 個の語句（`make_single_table()`）。0 個の語句は、最初の多音字の既定の読みのパターンになる。`compress_single_table()` は、字のパターンが既定の読み 1 つだけのとき（既定でない読みだけの字は残す）、その字を表から外して語句の別の字へ移す。移し先が無ければそのパターンは落ちる（MaruTama/Mengshen-pinyin-font#87）

## 重なり語句の規則（phrase_source.derive_overlap）

重なり語句は rclt feature の `lookup_rclt_2` に入る（1 字置換は `lookup_rclt_0`、複数字置換は `lookup_rclt_1`）。規則は書いた順に試され、ある位置で最初に一致した規則だけが働く。

- 族どうしは族の最長の語句の順（長い順、同じ長さは文字コード順）、族の中は長い語句が先（同じ長さは文字コード順）。語句表の行の順には依らない。背着手 が 着手 より先になる
- 既定でない読みの字がある語句: その字を置き換える規則。中に含む語句の置き換える位置が、この規則の置き換える範囲の外にあると止められないので、エラーにする
- 既定の読みだけの語句:
  - 中に規則を持つ語句があれば、その置き換えを止める何もしない規則（`ignore`、例: `背 着' 手`。`'` の字が対象。背着手 で使っている）
  - 無ければ規則を作らない（轴子）
- `lookup_overlap_K`: 字ごとに、規則で使う `.ssNN`（`merged-mapping-table.txt` の読みの添字 + 1）を小さい順に並べた K 番目。着 は zhuó（ss05）だけなので `lookup_overlap_0`（zhe は既定の読みで ss は使わない）

```text
着: [zhe, zháo, zhù, zhāo, zhuó, zhuo]
着手: zhuó/shǒu      -> 着 を 着.ss05（lookup_overlap_0）
背着手: bèi/zhe/shǒu -> 着 は既定の読み zhe なので何も替えない（ignore で 着手 の規則を止める）。着手 より先
轴子: zhóu/zǐ        -> 既定の読みだけで、中に規則を持つ語句も無いので規則なし
大轴子: dà/zhòu/zi   -> 轴 を 轴.ss02、子 を 子.ss02（lookup_overlap_0）
```

## 複数字置換の lookup

`lookup_multi_N` の N は読みの添字 - 1（ss 番号 - 2）。

```text
占卜: zhān/bǔ
'lookup_table': {
    'lookup_10': {'占': '占.ss02', '卜': '卜.ss02'}
}
```

## 補足

- 既定の読みが変わると、置き換わる字の数が変わり、語句の振り分けも変わる。語句表は書き換えなくてよい。
- 手順と判定の表は `.claude/skills/phrase-pattern/SKILL.md` を見る。

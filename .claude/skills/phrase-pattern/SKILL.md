---
name: phrase-pattern
description: Mengshen 拼音フォントの多音字の語句表（res/phonics/duo_yin_zi/phrases.txt）に語句を足す・消す・読みを直すための手順とチェックリストのスキル。語句が 1 字置換・複数字置換・重なり語句のどれになるか（生成スクリプトが既定の読みから決める）を確かめる。語句を足したい、語句がどのパターンに入るか知りたい、既定の読みを変えたら語句の振り分けがどう変わるか、validate_phrase.py や make_pattern_table.py が止まった（Error が出る）、重なり語句（含み合って読みが食い違う、または含む語句にだけ必要な置き換えがある語句）を足したい、と言われたら使う。$ARGUMENTS に語句（`語句` または `語句: 読み/読み`）を渡せる。
---

<!-- cspell:words rclt yomilint duoyinzi -->

# phrase-pattern

多音字の語句は 1 つの表 `res/phonics/duo_yin_zi/phrases.txt` に書く。1 字置換・複数字置換・重なり語句への振り分け、`.ssNN` の番号、lookup の名前は、`make_pattern_table.py` が `outputs/merged-mapping-table.txt` の読みの並びから決める。書き手が選ぶのは読みだけ。振り分けの規則の詳しい説明は `res/phonics/duo_yin_zi/README.md`（英語）にある。ここには判定の表と手順だけを書く。

`$ARGUMENTS` に語句があれば、最初に `where.py` を実行して、入る表と含み合う語句を見る。

```bash
python .claude/skills/phrase-pattern/scripts/where.py 占卜 阿谀          # 表にある語句
python .claude/skills/phrase-pattern/scripts/where.py "胶阿谀: jiāo/ē/yú"  # 表にない語句は 読み を付ける（単独で判定する）
python .claude/skills/phrase-pattern/scripts/where.py --verify            # 全語句と outputs の突き合わせ
```

## phrases.txt の書式

- 1 行に 1 語句、`語句: 読み/読み/...`（コロンの後に空白 1 つ、音節は `/` で区切る、字数と同じ数）
- 空行と `#` で始まる行（見出し・注釈）は読み飛ばす
- 語はどこに足してもよい。足したら `python res/phonics/duo_yin_zi/scripts/format_phrases.py` で字ごとに並べ直す（見出しはツールが作る。`--check` で整形済みか調べられる。テスト `tests/unit/data/test_format_phrases.py` も整形済みか調べる）
- 並びは字ごと: 節の字（語の中で既定でない読みの字のうち最も左。全部既定の読みの語は、読みを 2 つ以上持つ字のうち最も左。無ければ先頭の字）の既定の読みの拼音順 → 節の中は節の字の読みごと（既定が先） → 語が短い順（同じ長さは文字コード順）
- 並びは生成物に影響しない。`make_pattern_table.py` が single / multi を「語が長い順、同じ長さは文字コード順」に、重なり語句の族を「族の最長の語」の同じ順に並べ直す

## 3 つの種類と、フォントの中での姿

| | 1 字置換 | 複数字置換 | 重なり語句 |
| --- | --- | --- | --- |
| 条件 | 置き換わる字が 0〜1 個 | 置き換わる字が 2 個以上 | ほかの語句と含み合い、読みが食い違う、または含む語句にだけ必要な置き換えがある |
| 出力 | `outputs/duoyinzi_single.txt` | `outputs/duoyinzi_multi.json` | `outputs/duoyinzi_overlap.json` |
| GSUB の lookup | `lookup_rclt_0` | `lookup_rclt_1` | `lookup_rclt_2` |
| 異読にする lookup | `lookup_single_{order}`（`order` ごとに 1 つの `gsub_single`。字 → `字.ss{order}`） | `lookup_multi_{N}`（`N` = 読みの添字 − 1） | `lookup_overlap_{K}`（字ごとに使う ss 番号を小さい順に並べた K 番目） |

- 3 つの lookup は `rclt` feature に `lookup_rclt_0` → `lookup_rclt_1` → `lookup_rclt_2` の順で入る（`src/refactored/tables/gsub_table_generator.py` の `features` と `_make_lookup_order`）。前の lookup が書き換えた並びに、次の lookup がかかる。規則の入力は置き換える 1 字だけで、元の字のグリフにだけ一致する（IVS で選んだ読みは置き換えない）。文脈の字は、元のグリフと、その語句がその字に与える読みのグリフに一致する。だから前の規則が同じ読みに変えた字は文脈として数え、別の読みに変えた字には一致しない（`_phrase_rules`。実フォントでの確認は `.claude/skills/phrase-interference/SKILL.md`）。
- 1 字置換は 1 つのパターン（`~` が置き換える位置、ほかは文脈）が 1 つの規則になり、`lookup_rclt_0` に入る。`order` が 2 以上の行だけが規則になる（`_load_pattern_data` が `order == 1` を読み飛ばす）。`order` は読みの添字 + 1 で、`ss` の番号と同じ。`order` が 12 以上の行があると `ValueError`（`_make_rclt0_feature` の `max_num_patterns > 10`）。
- 複数字置換は、語句の置き換わる字ごとに 1 つの規則（その 1 字だけが入力、語句の残りが前後の文脈）。規則が 1 字しか飲み込まないので、重なる語句の規則が隠れない。規則の順は、語が長い順（同じ長さは文字コード順）で、語句表の行の順には依らない。
- 重なり語句は規則の順に試され、ある位置で最初に一致した規則だけが働く。順と `ignore` は生成スクリプトが決める（下の「重なり語句」）。

## 振り分けの規則（`phrase_source.py`）

1. 重なり語句: 語句 A が別の語句 B の一部で、B の中の A の位置の読みが A と食い違う組を探す（語句表の全語句の組。表の位置は関係ない）。読みが食い違わなくても、A に既定でない読みの字があり、B に A の規則が置き換えない既定でない読みの字もあれば（得起 と 禁得起 の 禁。A が B に複数回出るなら全部の位置で数える）、組にする。これは規則が文脈に元のグリフしか認めなかったころの名残り（A の規則が先に働くと B の規則が一致しなくなった）。いまは組にしなくても B は働くが、生成物を変えないために振り分けはそのまま。A に既定でない読みの字が無ければ組にしない。組でつながった語句を 1 つの族にして、重なり語句に入れる。今は 2 族（着手・背着手、轴子・大轴子・压轴子）
2. 複数字置換: 残りのうち、置き換わる字が 2 個以上
3. 1 字置換: 残りのうち、0〜1 個

### 止める検査（`phrase_source.check`）

| 見るもの | 対処 |
| --- | --- |
| 書式（`:` が無い、音節の数が字数と違う） | 行を直す |
| 同じ語句が 2 行以上（読みが違っても重複） | 重複を消す。読みが食い違うなら正しい方だけ残す |
| `merged-mapping-table.txt` に無い字、その字の読みに無い読み | 字・読みを直す（全角空白、ASCII、末尾の空白、打ち間違いもここで止まる） |
| 同じ読みで含み合い、含む語句が何も足さない（1 字置換どうしの 阿谀 と 胶阿谀、複数字置換どうしの 着得 と 来着得） | 短い方を残して長い方を消す |

含む語句にだけ必要な置き換えがある同じ読みの含み合いは誤りではなく、重なり語句になる（今の表には 0 組）。止まると `Error:` と理由を出して終了コード 1 で終わり、outputs は 1 つも書き換えない。

### 置き換わる字の数え方（`non_default_positions`）

- 語句の字ごとに、語句の読みの n 番目の音節を、その字の既定の読み（`outputs/merged-mapping-table.txt` の先頭の読み）と文字列で比べる。違えば 1 つ。
- 同じ字が 2 回出る語句は位置ごとに数える。颤颤巍巍 `chàn/chàn/wēi/wēi` は 巍 の 2 か所で 2、兴兴头头 `xīng/xìng/tou/tóu` は 兴 の 2 つ目と 头 の 1 つ目で 2、累累 `lěi/lèi` は 1（テスト `REPEATED_CHAR_EXPECTED_COUNT`）。
- 軽声は別の読みなので、既定でなければ置き換わる字になる（子 の既定は zǐ、zi は置き換わる。刨子 `bào/zǐ` の 子 は置き換わらない）。

### 1 字置換の中の入り先（`make_single_table`）

- 置き換わる字が 1 個: その字（`order` = その読みの添字 + 1）の表に、`~` を置き換える位置にしたパターンとして入る。
- 置き換わる字が 0 個: 語句の字を前から見て、読みを複数持つ字（軽声だけの字も含む。人 `rén,ren`、粮 `liáng,liang`）で最初に見つかった字の、既定の読み（`order` 1）に入る（先勝ち）。全部の字が読み 1 つだけの語句は表から外れる（今の語句表には 0 語）。
- 0 個の語句は `compress_single_table` で別の字へ移ることがある（次の節）。`order` 1 の行は GSUB の規則にならない。語句表の全語句は yomilint と `phrase_check.py` が読み、フォントがその読みで読むかを確かめる。

### `compress_single_table`

字の表（`patterns`）が、既定の読み 1 つだけのとき、その字を表から外し、各パターンを語句の別の字へ移す（MaruTama/Mengshen-pinyin-font#87）。

- 条件は「読みが 1 つだけ **かつ** その読みが既定」。既定でない読みだけの字（个 の gè など）は表に残る（規則が消えるのを防ぐ）。
- 移し先は、語句の中で、元の字以外の、表に既にあって、パターンの読みが 2 種類以上ある最初の字。その字の既定の読みの行に入る。見つからなければ、そのパターンは表から落ちる。
- 今の master で、置き換わる字 0 個の 1,027 語句のうち、outputs に出ているのは 1,010（うち 125 は別の字へ移った）、出ていないのは 17（`where.py --verify` の最後の行）。

### 重なり語句（`phrase_source.derive_overlap`）

- 族どうしは族の最長の語句の順（長い順、同じ長さは文字コード順）、族の中は長い語句が先（同じ長さは文字コード順）。語句表の行の順には依らない。背着手 が 着手 より先になる。
- 置き換わる字がある語句: その字を置き換える規則（大轴子 は 轴 と 子 の 2 か所）。中に含む語句の置き換える位置が、この規則の置き換える範囲（最初から最後の置き換える位置）の外にあると止められないので、エラーで止まる。
- 置き換わる字が無い語句: 中に規則を持つ語句があれば、その置き換えを止める何もしない規則（`ignore`、`"背 着' 手"` のように `'` の字が対象）。無ければ規則を作らない（轴子）。今の表では `ignore` は 背着手 だけ（着 の既定の読みが zhe なので替える lookup が無い）。
- `ss` の番号は `merged-mapping-table.txt` の読みの添字 + 1。手で書く番号は無い。

## 作業別の手順

どの作業でも、先に `where.py` で入る表と含み合いを見て、最後に「再生成と検証チェックリスト」を通す。`validate_phrase.py` と `make_pattern_table.py` はファイルからの相対パスを使うので、どこから実行してもよい（標準ライブラリだけで動く）。

### 語句を足す

1. 読みを決める。各音節は `merged-mapping-table.txt` にあるその字の読み（NFC）から選ぶ。
2. `where.py "語句: 読み/読み"` を実行する。「入るべき表」「含み合う語句」「注意」を読む。
3. `phrases.txt` の好きな場所（末尾でよい）に 1 行足し、`format_phrases.py` で並べ直す。
   - 含み合う語句があり読みが同じで、含む語句が何も足さないなら短い方だけ残す（検査が止める）。
   - 読みが食い違う、または含む語句にだけ必要な置き換えがあるなら、そのまま両方書く。重なり語句になる。
4. 規則の文脈の字が、別の規則で先に別の読みに書き換わらないか確かめる（「既知の落とし穴」）。
5. 再生成と検証へ。

### 語句を消す

1. 行を消す。1 字置換の字の表は、その字を置き換える最後のパターンが無くなると、その行ごと `outputs/duoyinzi_single.txt` から消える。
2. 重なり語句の族の語句を消すと、残りの語句は族でなくなり、1 字置換・複数字置換へ移ることがある（`ignore` や規則の順も変わる）。
3. 置き換わる字 0 個の語句を消すと、`compress_single_table` の結果が変わることがある（移し先に使っていた字の表が変わる）。再生成して `git diff` で差分が意図した行だけか見る。

### 語句の読みを直す

1. 該当行の読みを直す。`where.py "語句: 新しい読み"` で新しい読みの判定を見る。
2. 置き換わる字の数が変わると、振り分けが変わる。行を動かす必要はない。そのまま再生成する。

## 既定の読みを変えたとき

`overwrite.txt` などで字の読みの先頭が変わると、置き換わる字の数が変わり、振り分けも変わる。語句表は書き換えなくてよい。

1. mapping を先に再生成する（`make_unicode_pinyin_map_table.py`。pattern は `outputs/merged-mapping-table.txt` を読む）。
2. `make_pattern_table.py` を実行する。差分が意図した字だけか `git diff --stat` と `git diff outputs/` で見る。重なり語句の `ss` 番号も作り直される。
3. 新しい既定の読みで、同じ読みで含み合い含む語句が何も足さない組ができると、検査が止める。短い方を残す。

## 止まったとき

| 出力（`Error:` の下の行） | 原因 | 対処 |
| --- | --- | --- |
| `line N: expected '語句: 読み/読み'` | 書式 | 行を直す |
| `... has N characters but M syllables` | 音節の数が字数と違う | 読みを直す |
| `line N: duplicate phrase X (also line M)` | 同じ語句が 2 行以上 | 重複を消す |
| `X: C is not in merged-mapping-table.txt` | 表に無い字（全角空白、ASCII など） | 字を直す |
| `X: C 'r' is not one of the readings [...]` | その字の読みに無い読み（末尾の空白、打ち間違い） | 読みを直す |
| `line N: B contains A (line M) with the same readings` | 1 字置換の語句どうしの含み合い | 短い方を残す |
| `PhraseSourceError: X: its rule starts after ...` | 重なり語句で、長い語句の規則が短い語句の規則を止められない | 語句を見直す（README の「重なり語句の規則」） |

## 1 字置換の表の番号（order）

- 各行は `order, 字, 読み, [パターン|…]`。`order` は `merged-mapping-table.txt` のその字の読みの添字 + 1（`ss` の番号）。パターンのある読みだけに連番を振り直さない。詰め直すと GSUB の `ss` の参照がずれて別の読みに替わる（`README.md` の「About the `order` number in duoyinzi_single.txt」）。
- パターンの無い読みがあれば `order` は歯抜けになる。それは正しい。用例を足して埋めるのは任意。
- `tests/unit/data/test_pattern_table_consistency.py` が、`outputs/duoyinzi_single.txt` の全行の `order` が読みの添字 + 1 であることと、outputs の 3 ファイルが今の `phrases.txt` から作ったものと同じことを確かめる。

## 再生成と検証チェックリスト

```bash
python res/phonics/duo_yin_zi/scripts/format_phrases.py       # phrases.txt を字ごとに並べ直す（語を足したとき。--check は書かずに調べる）
python res/phonics/duo_yin_zi/scripts/validate_phrase.py      # 検査と振り分けの表示だけ（省略可能）
python res/phonics/duo_yin_zi/scripts/make_pattern_table.py   # 最後が「success!」と 3 つの「Output ...」。止まると終了コード 1
python tools/make_duoyinzi_dictionary.py
```

- [ ] 語を足した・直したら、先に `format_phrases.py` を実行する（`--check` が通ること）。`outputs/` と文書は並べ替えでは変わらない
- [ ] `make_pattern_table.py` の後（`outputs/duoyinzi_single.txt` を読むので順番が大事）に `python tools/make_duoyinzi_dictionary.py` で `docs/DUOYINZI_DICTIONARY.md` を作り直す（`--check` で古さだけ確かめられる。テスト `tests/unit/tools/test_make_duoyinzi_dictionary.py` も古い文書を落とす）
- [ ] `where.py --verify` が `OK`（`outputs/` を更新した後に実行する）
- [ ] `git status` と `git diff --stat` で、`outputs/duoyinzi_single.txt`、`duoyinzi_multi.json`、`duoyinzi_overlap.json` の差分が意図した字・語句だけ
- [ ] `python -m pytest tests/unit/data -q`（`test_phrase_source.py`、`test_validate_phrase.py`、`test_pattern_table_consistency.py` を含む）と `python -m pytest tests/unit -q`
- [ ] ビルドして `phrase_check.py`（base と head の比較、newly broken 0）と yomilint `check` / `diff`。手順と合格の基準は reading-triage の「phrase_check.py」「yomilint」「検証チェックリスト」を見る（ここには書かない）
- [ ] 重なり語句が変わったときは、その語句が yomilint `context/phrase` を通る
- [ ] 語句表を変えるコミットの件名は `data(phrases): ...` にする（次のリリースの変更履歴に載る）。PR 本文に検証結果を書く。リリースはリリース PR をマージしたときだけ出る

## 既知の落とし穴

- 規則の文脈の字が、先に働いた別の規則で語句と違う読みに書き換わると、その規則は一致しない。以前の作業で 高兴地 は 兴 が xìng に変わるため文脈に使えなかったと記録されている。これは 2 つの語句の読みが食い違うときだけ起きる。読みが一致する重なり（处分 + 分外 の 处分外）は両方の読みが出る。語句を足したら `.claude/skills/phrase-interference/SKILL.md` の検査を実行する。
- 含み合いは語句表の中の語句どうしだけを見る。表に無い語（フォントが実際に出会う文）との干渉は見ない。

## 参照

- 振り分けと `order` の説明: `res/phonics/duo_yin_zi/README.md`
- 振り分けの実装: `res/phonics/duo_yin_zi/scripts/phrase_source.py`（`where.py`、`tools/make_duoyinzi_dictionary.py`、webapp の gsub_checker も同じものを読み込む）
- フォントへの変換: `src/refactored/tables/gsub_table_generator.py`（`_make_rclt0_feature` / `_make_rclt1_feature` / `_make_rclt2_feature`）
- テスト: `tests/unit/data/test_phrase_source.py`、`tests/unit/data/test_validate_phrase.py`、`tests/unit/data/test_pattern_table_consistency.py`
- 読みの修正の行き先、ビルドと比較（`phrase_check.py`）、yomilint: `.claude/skills/reading-triage/SKILL.md`
- yomilint の詳細: `tools/yomilint/README.md`

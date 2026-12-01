---
name: phrase-pattern
description: Mengshen 拼音フォントの多音字の語句（phrase_of_pattern_one.txt / phrase_of_pattern_two.txt / phrase_of_exceptional_pattern.txt）を、パターン 1・パターン 2・例外パターンのどれに置くか決めて、足す・消す・読みを直す・表の間で移すための手順とチェックリストのスキル。語句を足したい、語句がどのパターンに入るか知りたい、既定の読みを変えたら語句がどう移るか、validate_phrase.py や make_pattern_table.py が止まった（Error が出る、KeyError・IndexError・ValueError が出る）、例外パターンを足したい、と言われたら使う。$ARGUMENTS に語句（`語句` または `語句: 読み/読み`）を渡せる。
---

<!-- cspell:words rclt yomilint duoyinzi -->

# phrase-pattern

多音字の語句は 3 つの表のどれかに書く。表を間違えると `validate_phrase.py` が止まるか、フォントの規則が意図と違うものになる。このスキルは「どの表に置くか」の判定と、足す・消す・直すときの手順をまとめる。流れ図は `res/phonics/duo_yin_zi/README_JP.md`（EN も同じ）にある。ここには判定の表と手順だけを書く。

`$ARGUMENTS` に語句があれば、最初に `where.py` を実行して、入るべき表・今ある表・含み合う語句を見る。

```bash
python .claude/skills/phrase-pattern/scripts/where.py 占卜 阿谀          # 今の表にある語句
python .claude/skills/phrase-pattern/scripts/where.py "胶阿谀: jiāo/ē/yú"  # 表にない語句は 読み を付ける
python .claude/skills/phrase-pattern/scripts/where.py --verify            # 全語句の検査
```

## 3 つのパターンと、フォントの中での姿

| | パターン 1 | パターン 2 | 例外パターン |
| --- | --- | --- | --- |
| 語句表 | `phrase_of_pattern_one.txt`（1 行 1 語句、`語句: 読み/読み`） | `phrase_of_pattern_two.txt`（同じ書式） | `phrase_of_exceptional_pattern.txt`（1 行にカンマと空白で複数。期待値だけ） |
| 出力 | `outputs/duoyinzi_pattern_one.txt` | `outputs/duoyinzi_pattern_two.json` | `outputs/duoyinzi_exceptional_pattern.json` |
| 出力の作り方 | 語句表から機械的に | 語句表から機械的に | `make_exceptional_pattern()` の辞書を手で書く |
| 条件 | 置き換わる字が 0〜1 個 | 置き換わる字が 2 個以上 | 他の語句と含み合い、両方の読みが要る |
| GSUB の lookup | `lookup_rclt_0` | `lookup_rclt_1` | `lookup_rclt_2` |
| 異読にする lookup | `lookup_11_{order}`（`order` ごとに 1 つの `gsub_single`。字 → `字.ss{order}`） | `lookup_pattern_1{N}`（`N` = 読みの添字 − 1） | `lookup_pattern_2N`（手書き） |

- 3 つの lookup は `rclt` feature に `lookup_rclt_0` → `lookup_rclt_1` → `lookup_rclt_2` の順で入る（`src/refactored/tables/gsub_table_generator.py` の `features` と `_make_lookup_order`）。前の lookup が書き換えた並びに、次の lookup がかかる。規則の `match` は元の字のグリフで書かれるので、前の lookup で異読のグリフに変わった字は、後の lookup の規則に一致しない（この連鎖の影響はコードから読んだもの。実フォントでの確認は下の「既知の落とし穴」）。
- パターン 1 は 1 つのパターン（`~` が置き換える位置、ほかは文脈）が 1 つの規則になり、`lookup_rclt_0` に入る。`order` が 2 以上の行だけが規則になる（`_load_pattern_data` が `order == 1` を読み飛ばす）。`order` は読みの添字 + 1 で、`ss` の番号と同じ。`order` が 12 以上の行があると `ValueError`（`_make_rclt0_feature` の `max_num_patterns > 10`）。
- パターン 2 は語句 1 つが 1 つの規則（語句全体を文脈にして、置き換わる位置それぞれに lookup をかける）。規則の順は語句表の行の順。
- 例外パターンは `patterns` に書いた順に試され、最初に一致した規則だけが働く。長い語句を先に書く。`ignore`（`"背 着' 手"` のように `'` を付けた字が対象）を書くと、何もしない規則を先に置ける。背着手 だけが `ignore` を使う（着 が既定の zhe なので替える lookup が無い）。

## 振り分けの規則

`validate_phrase.py` のパターン 1 の検査は次の順に行い、最初に見つかった段で止まる。

| 段 | 関数 | 見るもの | 対処 |
| --- | --- | --- | --- |
| 1 | `get_duplicate_phrase` | 同じ語句が 2 行以上（読みが違っても重複） | 重複を消す。読みが食い違うなら正しい方だけ残す |
| 2 | `get_duplicate_pattern_of_phrase` | 語句が、同じ表の別の語句の一部になっている（戻り値は含まれる側＝短い方） | 基本は短い語句を残して長い方を消す（阿谀 と 胶阿谀 なら 阿谀）。両方の読みが要るものだけ例外パターン（着手 と 背着手、轴子 と 大轴子・压轴子） |
| 3 | `get_multiple_replacement_by_duoyinzi` | 置き換わる字が 2 個以上の語句 | `phrase_of_pattern_two.txt` へ移す |
| 4 | （通過） | 置き換わる字が 0〜1 個 | パターン 1 に書く |

パターン 2 の検査（`pattern_two`）は、重複と「全語句が置き換わる字 2 個以上」だけを見る。含み合いは見ない。パターン 1 とパターン 2 をまたぐ重複・含み合いも見ない（今の表には 0 組。`where.py` は 3 つの表をまたいで含み合いを報告する）。例外パターンの語句表は `validate_phrase.py` が読まない。

### 置き換わる字の数え方（`count_variational_pinyin`）

- 語句の字ごとに、語句の読みの n 番目の音節を、その字の既定の読み（`outputs/merged-mapping-table.txt` の先頭の読み）と文字列で比べる。違えば 1 つ。
- 同じ字が 2 回出る語句は位置ごとに数える。颤颤巍巍 `chàn/chàn/wēi/wēi` は 巍 の 2 か所で 2、兴兴头头 `xīng/xìng/tou/tóu` は 兴 の 2 つ目と 头 の 1 つ目で 2、累累 `lěi/lèi` は 1（#94 のテスト `REPEATED_CHAR_EXPECTED_COUNT`）。
- 軽声は別の読みなので、既定でなければ置き換わる字になる（子 の既定は zǐ、zi は置き換わる。刨子 `bào/zǐ` の 子 は置き換わらない）。
- 読みの文字列は加工しない。末尾の空白、`xxx` のような表にない読みも「既定と違う」と数える。読みが字数より少ないと `IndexError`、字が `merged-mapping-table.txt` に無いと `KeyError`、多いと余りは無視される。
- 占卜 `zhān/bǔ` は今 1（占 だけ。卜 の既定は bǔ）、颤颤巍巍 は 2。

### パターン 1 の中の入り先（`make_pattern_one`）

- 置き換わる字が 1 個: その字（`order` = その読みの添字 + 1）の表に、`~` を置き換える位置にしたパターンとして入る。
- 置き換わる字が 0 個: 語句の字を前から見て、読みを複数持つ字（軽声だけの字も含む。人 `rén,ren`、粮 `liáng,liang`）で最初に見つかった字の、既定の読み（`order` 1）に入る（先勝ち）。全部の字が読み 1 つだけの語句は表から外れる（今の語句表には 0 語）。
- 0 個の語句は `compress_pattern_one_table` で別の字へ移ることがある（次の節）。`order` 1 の行は GSUB の規則にならない。語句表に置いた語句は yomilint と `phrase_check.py` が読み（3 つの語句表を読む）、フォントがその読みで読むかを確かめる。

### `compress_pattern_one_table`

字の表（`patterns`）が、既定の読み 1 つだけのとき、その字を表から外し、各パターンを語句の別の字へ移す（MaruTama/Mengshen-pinyin-font#87）。

- 条件は「読みが 1 つだけ **かつ** その読みが既定」。既定でない読みだけの字（个 の gè など）は表に残る（規則が消えるのを防ぐ）。
- 移し先は、語句の中で、元の字以外の、表に既にあって、パターンの読みが 2 種類以上ある最初の字。その字の既定の読みの行に入る。見つからなければ、そのパターンは表から落ちる。
- 今の master で、置き換わる字 0 個の 1,027 語句のうち、outputs に出ているのは 1,010（うち 125 は別の字へ移った）、出ていないのは 17（`where.py --verify` の最後の行）。

## 作業別の手順

どの作業でも、先に `where.py` で入るべき表と含み合いを見て、最後に「再生成と検証チェックリスト」を通す。`validate_phrase.py` と `make_pattern_table.py` は `res/phonics/duo_yin_zi/scripts` で実行する（相対パス `../`・`../../../../outputs` を使う。別の場所で実行すると `FileNotFoundError`）。依存（requests・bs4・pypinyin）が入った venv の python で実行する。

### 語句を足す

1. 読みを決める。各音節は `merged-mapping-table.txt` にあるその字の読み（NFC）から選ぶ。書式は `語句: 読み/読み`（コロンの後に空白 1 つ、音節は `/` で区切る、末尾に空白を付けない）。
2. `where.py "語句: 読み/読み"` を実行する。「入るべき表」「含み合う語句」「注意」を読む。
3. 入るべき表のファイルの末尾に 1 行足す（表は並べ替えていない）。
   - `pattern_one` → `phrase_of_pattern_one.txt`、`pattern_two` → `phrase_of_pattern_two.txt`。
   - 含み合う語句があり、両方の読みが要る → 例外パターン（下）。読みが同じなら短い方だけ残す。
4. 規則の文脈（語句の中の、置き換えない字）が、別のパターン 1 の規則で先に書き換わらないか確かめる（「既知の落とし穴」）。
5. 再生成と検証へ。

### 語句を消す

1. 行を消す。パターン 1 の字の表は、その字を置き換える最後のパターンが無くなると、その行ごと `outputs/duoyinzi_pattern_one.txt` から消える。
2. 再生成して `git diff` で消えたのが意図した行だけか見る。例外パターンの語句は、辞書と語句表の両方を消す。
3. 置き換わる字 0 個の語句を消すと、`compress_pattern_one_table` の結果が変わることがある（移し先に使っていた字の表が変わる）。差分に出た字を確かめる。

### 語句の読みを直す

1. 該当行の読みを直す。`where.py "語句"`（今の読みで判定）ではなく、`where.py "語句: 新しい読み"` で新しい読みの判定を見る。
2. 置き換わる字の数が 1 → 2 や 2 → 1 に変わると、入るべき表が変わる。次の手順へ。変わらなければそのまま再生成。

### パターン 1 と 2 の間で移す

- パターン 1 → 2: 語句の行をそのまま `phrase_of_pattern_two.txt` の末尾へ移す（`validate_phrase.py` が「`phrase_of_pattern_two.txt` に移動させてください」と語句を並べて止まったとき）。
- パターン 2 → 1: `phrase_of_pattern_one.txt` の末尾へ移す（`pattern_two` が `X <- move it.` と出したとき）。`X <- delete it.` は置き換わる字が 0 個で、パターン 2 には置けないという意味。パターン 1 に移せば既定の読みの期待値になる。不要なら消す。
- 検査は段ごとに止まるので、移しては `validate_phrase.py` を繰り返す。`where.py --verify` は全部の食い違いを一度に出す（既定の読みが変わった後はこちらが早い）。

### 例外パターンを足す・変える

触るのは 2 か所。

| 場所 | 役割 |
| --- | --- |
| `make_exceptional_pattern()` の辞書（`res/phonics/duo_yin_zi/scripts/make_pattern_table.py`） | フォントに入る規則。`lookup_table` は字 → 異読のグリフ（`着.ss05` など。`ss` の番号は `merged-mapping-table.txt` の読みの添字 + 1）、`patterns` は語句ごとの文脈と、どの位置にどの lookup をかけるか |
| `phrase_of_exceptional_pattern.txt` | 期待値（今は 着手、背着手、轴子、大轴子、压轴子）。yomilint（`mengshen.toml`）、webapp の gsub_checker、`phrase_check.py` が読む |

- 含み合う語句は、長い方を `patterns` の先に書く（背着手 を 着手 より前）。短い方は `ignore` なしで足りる。
- 異読にしたい字が既定の読みのとき（背着手 の 着 は既定の zhe）は、グリフを替えず、`ignore`（`"背 着' 手"`）と全位置 `None` の `pattern` で何もしない規則を置いて、短い方の規則を止める。
- `{"字": None}` の位置は文脈として使うだけで替えない。1 つの語句で複数の位置を替えられる（大轴子 は 轴 と 子）。
- 異読の `ss` の番号は手書きなので、字の読みの並びが変わったら確かめる（`tests/unit/data/test_pattern_table_consistency.py::TestExceptionalPattern` が 着・轴・子 の番号を見る）。
- 変えたら `phrase_of_exceptional_pattern.txt` も合わせ、再生成して `duoyinzi_exceptional_pattern.json` の差分を確かめる。ビルドして `phrase_check.py` と yomilint `context/phrase` で期待どおり読まれるかを見る（手順は reading-triage）。

## 既定の読みを変えたとき

`overwrite.txt` などで字の読みの先頭が変わると、置き換わる字の数が変わる。

1. mapping を先に再生成する（reading-triage の「再生成」。pattern は `outputs/merged-mapping-table.txt` を読む）。
2. `where.py --verify` で、今の表と入るべき表が食い違う語句を一度に出す。例: 卜 の既定を bo にすると `占卜: pattern_one にあるが、置き換わる字は 2 個（入るべき表は pattern_two）` と出る（スクラッチの複製で確認した）。`validate_phrase.py` は 1 段ずつ止まるので、同じ語句が複数段にまたがるときは繰り返す。
3. 食い違った語句を、上の「パターン 1 と 2 の間で移す」で移す。
4. `phrase_testcase.txt` の注釈（`字: 前 -> 後`）の「前」は今の既定の読みに合わせる。`python -m pytest tests/unit/data/test_validate_phrase.py -q` が、どの字の注釈をどの値に直すかを出して落ちる。注釈のない節（颤颤巍巍 など）の期待値は、テストの中の表（`REPEATED_CHAR_EXPECTED_COUNT`）にある。
5. `make_pattern_table.py` を実行する。既定の読みだけを持つ字の表は `compress_pattern_one_table` で外れるか、新しく残る。差分が意図した字だけか `git diff --stat` と `git diff outputs/` で見る。
6. 着・轴・子 の読みの並びが変わったときは、例外パターンの `ss` の番号を直す。

## 止まったとき

| 出力 | 原因 | 対処 |
| --- | --- | --- |
| `Duplicate phrase :` と語句 | 同じ語句が 2 行以上 | 重複を消す |
| `There are duplicates that affect other phrases :` と語句 | その語句が別の語句の一部（同じ表の中） | 短い方を残す。両方の読みが要るなら例外パターン |
| `下記の単語を phrase_of_pattern_two.txt に移動させてください` | パターン 1 の表に、置き換わる字が 2 個以上の語句 | パターン 2 へ移す。読みの打ち間違いでも出る（下の落とし穴） |
| `単語を phrase_of_pattern_one.txt に移動、もしくは削除してください。` と `X <- move it.` / `X <- delete it.` | パターン 2 の表に、置き換わる字が 1 個（move）か 0 個（delete）の語句 | パターン 1 へ移す、または消す |
| `Exception: 囤 => tun は 正しいピンインではありません` | パターン 1 の語句の読みが、その字の読みの表に無い | 読みを直す（`where.py` の「注意」が先に出す） |
| `ValueError: 'xxx' is not in list` | パターン 2 の語句の読みが、その字の読みの表に無い | 読みを直す |
| `KeyError: 'A'` | 語句に、`merged-mapping-table.txt` にない字が混ざっている（全角空白、ASCII など） | 字を直す |
| `IndexError: list index out of range` | 読みの音節が字数より少ない | 読みを直す |
| `re.error` | 語句に正規表現の特殊文字（`(` など）がある | 語句を直す（`get_duplicate_pattern_of_phrase` が語句をエスケープしない） |
| `FileNotFoundError: ../../../../outputs/merged-mapping-table.txt` | `scripts` 以外で実行した | `cd res/phonics/duo_yin_zi/scripts` |

`Error:` を出して止まる検査（上の最初の 4 行）は `exit()` で終わるので、**終了コードは 0**。`make_pattern_table.py` も検査で止まると、`success!` の最後の行が出ないまま終了コード 0 で終わり、outputs は更新されない（スクラッチの複製で確認した）。スクリプトの終了コードではなく、出力の `Error:` と、最後の `success!` / `Output duoyinzi_exceptional_pattern.json.` を見る。

## パターン 1 の表の番号（order）

- 各行は `order, 字, 読み, [パターン|…]`。`order` は `merged-mapping-table.txt` のその字の読みの添字 + 1（`ss` の番号）。パターンのある読みだけに連番を振り直さない。詰め直すと GSUB の `ss` の参照がずれて別の読みに替わる（`README_JP.md` の「番号（order）について」）。
- パターンの無い読みがあれば `order` は歯抜けになる。それは正しい。用例を足して埋めるのは任意。
- `tests/unit/data/test_pattern_table_consistency.py` が、`outputs/duoyinzi_pattern_one.txt` の全行の `order` が読みの添字 + 1 であることを確かめる。

## 再生成と検証チェックリスト

```bash
cd res/phonics/duo_yin_zi/scripts
python validate_phrase.py        # Error: が無く、パターン 1 は 3 回、パターン 2 は 2 回 success!
python make_pattern_table.py     # 最後が「success!」と「Output duoyinzi_exceptional_pattern.json.」
cd -
```

- [ ] 語句表を変えたら、`make_pattern_table.py` の後（`outputs/duoyinzi_pattern_one.txt` を読むので順番が大事）に、ルートで `python tools/make_duoyinzi_dictionary.py` を実行して `docs/DUOYINZI_DICTIONARY.md` を作り直す（`--check` で古さだけ確かめられる。テスト `tests/unit/tools/test_make_duoyinzi_dictionary.py` も古い文書を落とす）
- [ ] `where.py --verify` が `OK: 今ある表 == 入るべき表`（`outputs/` を更新した後に実行する）
- [ ] `git status` と `git diff --stat` で、`outputs/duoyinzi_pattern_one.txt`、`duoyinzi_pattern_two.json`、`duoyinzi_exceptional_pattern.json` の差分が意図した字・語句だけ
- [ ] `python -m pytest tests/unit/data -q`（#94 の `test_validate_phrase.py` と `test_pattern_table_consistency.py` を含む）と `python -m pytest tests/unit -q`
- [ ] ビルドして `phrase_check.py`（base と head の比較、newly broken 0）と yomilint `check` / `diff`。手順と合格の基準は reading-triage の「phrase_check.py」「yomilint」「検証チェックリスト」を見る（ここには書かない）
- [ ] 例外パターンを変えたときは `phrase_of_exceptional_pattern.txt` と `make_exceptional_pattern()` が揃い、5 語句（着手 背着手 轴子 大轴子 压轴子）が yomilint `context/phrase` を通る
- [ ] `res/phonics/` の `*.md` 以外を変える PR は、master へのマージでフォントのリリースが走る。PR 本文に検証結果を書く。`.claude/` と `*.md` だけの変更は走らない

## 既知の落とし穴

- `validate_phrase.py` の検査は読みの文字列をそのまま使う。読みの末尾の空白（`ē/yú` の後ろに空白を 1 つ付けたもの）は別の読みとして数えられ、置き換わる字が 1 つ増えて、パターン 2 への移動を促される。打ち間違いの読み（`xxx`）も置き換わる字として数えられ、同じ移動の指示が出る。読みが表にあるかは `make_pattern_table.py` の段（`Exception` / `ValueError`）まで分からない。`where.py` は「注意」に出す。
- 語句は正規表現のままエスケープされずに `re.findall` へ渡る。`.` は任意の 1 字に、`(` は `re.error` になる。
- 含み合う語句の検査は、パターン 1 の表の中だけ。パターン 2 の表の中、表をまたぐもの、例外パターンは見ない。後から足した語句が既存の語句を含む（含まれる）ときは、ビルドして読まれ方を確かめる。
- 例外パターンの `phrase_of_exceptional_pattern.txt` と辞書は、どちらも手で書く。片方だけ直すと、検査（yomilint・`phrase_check.py`）の期待と実際の規則がずれる。
- パターン 2 の `lookup_pattern_1{N}` は、`ss` の番号を `ss0{2+N}` の形で作る。読みが 10 個ある字（誒）の 10 番目の読みを使うと `誒.ss010` になる（コードから。今の表には無い）。
- `make_pattern_table.py` はパターン 2 の検査が止めても、その前にパターン 1 の出力を書き終えている。止まったときは `git status` で outputs が一部だけ更新されていないか見る。
- パターン 1 の文脈の字（`~` 以外）が、`lookup_rclt_0` の別の規則で先に別のグリフに書き換わると、その規則は一致しない。以前の作業で 高兴地 は 兴 が xìng に変わるため文脈に使えなかったと記録されている（今回は再現していない）。文脈の字がほかの規則でも置き換わる語句を足すときは、ビルドして読まれ方を確かめる。
- `where.py` は `validate_phrase.py` と同じ数え方を小さく持つ複製で、import しない。3,773 行（本体の語句表 + `phrase_testcase.txt` の読みつきの行）で `count_variational_pinyin` と数が一致することを確かめてある。本体の判定を変えたら、`where.py --verify` と本体の結果を突き合わせる。

## 参照

- 流れ図と `order` の説明: `res/phonics/duo_yin_zi/README_JP.md`（`README_EN.md`）
- フォントへの変換: `src/refactored/tables/gsub_table_generator.py`（`_make_rclt0_feature` / `_make_rclt1_feature` / `_make_rclt2_feature`）
- テスト: `tests/unit/data/test_validate_phrase.py`（`validate_phrase.py` の特性化）、`tests/unit/data/test_pattern_table_consistency.py`
- 読みの修正の行き先、ビルドと比較（`phrase_check.py`）、yomilint: `.claude/skills/reading-triage/SKILL.md`
- yomilint の詳細: `tools/yomilint/README.md`

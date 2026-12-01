# Task: 多音字の語句表を 1 つにする（single phrase source）

## 状態

🔄 実装中（ブランチ `refactor/single-phrase-source`。実装とテストは完了、レビューとマージ待ち）

## 目的

手書きの語句データ（`phrase_of_pattern_one.txt`、`phrase_of_pattern_two.txt`、
`phrase_of_exceptional_pattern.txt`、`make_pattern_table.py` の
`make_exceptional_pattern()` の辞書）を 1 つの `res/phonics/duo_yin_zi/phrases.txt`
にまとめ、パターン 1・2・例外パターンの振り分け、`.ssNN` の番号、lookup の名前を
生成スクリプトで決める。出力 3 ファイルの書式と中身は変えない。

## サブタスク

- [x] 含み合い（A が B の一部）の全組の洗い出し: 1,906 語句で一致 0 組、食い違い 3 組
      （着手 ⊂ 背着手、轴子 ⊂ 大轴子、轴子 ⊂ 压轴子）。例外パターンの 5 語句と同じ
- [x] 🔴 `tests/unit/data/test_phrase_source.py`（読み込み、検査、含み合い、振り分け、
      例外パターンの導出、実データの特性化）
- [x] 🔴 `test_pattern_table_consistency.py::TestGenerateFromSource`（コミット済みの
      outputs == 新しい生成、検査で止まると終了コード 1 で outputs を書かない）
- [x] 🔴 `test_validate_phrase.py` を新しい検査に合わせて書き直し、
      dictionary・gsub_checker・yomilint のテストを `phrases.txt` へ
- [x] 🟢 `phrase_source.py`（標準ライブラリのみ）、`make_pattern_table.py`、
      `validate_phrase.py`、`phrases.txt`
- [x] 🟢 読む側: `tools/make_duoyinzi_dictionary.py`、`tools/yomilint/mengshen.toml`、
      `webapp/backend/services/gsub_checker.py`、`where.py`、`phrase_check.py`、`sim_regress.py`
- [x] 🔵 旧表 3 つ、`phrase.py`、`phrase_holder.py`、手書きの辞書を削除。
      `derive_exceptional` を小さな関数に分けた（flake8 C901）
- [x] 🧪 再生成: `outputs/` の 3 ファイルと `merged-mapping-table.txt` は master とバイト単位で同じ。
      `docs/DUOYINZI_DICTIONARY.md` は生成元の名前の 1 行だけ違う
- [x] CI・docker・CLAUDE.md・HOW_TO_MAKE の生成順（mapping table が先）
- [x] 文書: README_JP/EN、phrase-pattern / reading-triage の SKILL.md、font-dev / font-debug

## 発見事項

- 例外パターンの規則は「食い違う含み合いでつながった語句 = 族、族の中は長い語句が先、
  lookup_pattern_2K = 字ごとの ss 番号の小さい順の K 番目」で、手書きの辞書とバイト単位で
  同じ JSON になる
- `ignore` 規則（既定の読みだけの長い語句が短い語句の規則を止める）は今のデータでは 0 個。
  導出とテストはあるが、実フォントでの確認はしていない
- パターン 2 の ss 番号は `ss0{n}` から `ss{n:02d}` へ（10 以上で正しい名前になる。今の出力は同じ）

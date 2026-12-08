# フォントの事実メモ（エージェント向け）

旧 `.claude/commands/` にあり、ほかの文書に書かれていない事実だけを残す。各項目の根拠は今のコードの場所。
グリフ名・IVS・lookup 名・feature の選定・重複コードポイント・グリフ上限は
`docs/spec/FONT_SPEC.md` の「Specifications (Constraints)」と「Design decisions」にある。

## ビルドが通っても GSUB が正しいとは限らない

- otfccbuild は壊れた GSUB でもエラーなく TTF を書く。caryll otfcc 0.10.4 では
  `lookup_aalt_1` が壊れて GSUB 全体が無効になった。
  根拠: `tests/integration/test_built_font_gsub.py:1-11`、`src/mengshen/tables/gsub_table_generator.py:99`
- 直ったと言うには 2 つを確かめる。fontTools が GSUB を読めること
  （`PYTHONPATH=src python -m pytest tests/integration/test_built_font_gsub.py`、
  フォントが `outputs/` 以外なら `MENGSHEN_FONT_DIR=<dir>`）と、HarfBuzz で語句が期待どおり読まれること
  （`.claude/skills/reading-triage/scripts/phrase_check.py`、`tools/yomilint`）。
  根拠: `tests/integration/test_built_font_gsub.py:21`

## 新しい clone や worktree ではそのままビルドできない

- ベースフォントのダンプ `tmp/json/template_<style>/` は git 管理外なので、
  `mengshen.cli.main` は `Missing required files: ...` で止まる。
  根拠: `.gitignore`、`src/mengshen/cli/main.py` の `generate_font`
- `PYTHONPATH=src python -m mengshen.scripts.make_template_jsons --style <style>` で作る
  （`otfccdump --format v2`。グリフごとに 1 ファイル）。同じフォントと同じ otfccdump のダンプが残っていれば何もしない。
  ビルドはこのディレクトリにグリフを書き、次のビルドは変わったグリフだけを書く。
  根拠: `src/mengshen/generation/template_dir.py`、`src/mengshen/scripts/make_template_jsons.py`
- 追跡中の `tmp/json/template_main_<style>.json` はビルドでは使わない。テストが cmap を読む。
  根拠: `tests/unit/generation/test_compat_ideograph_glyphs.py`、`tests/unit/generation/test_no_pinyin_glyph_advance.py`
- otfccdump の JSON は厳密な UTF-8 でないことがあるので、読み込みは latin-1 に落とす。
  根拠: `src/mengshen/scripts/make_template_jsons.py:21`

## cmap_uvs のキー

- otfcc JSON の `cmap_uvs` のキーは「10 進のコードポイント 空白 10 進のセレクタ」（例 `19981 917984`）。
  根拠: `src/mengshen/generation/font_builder.py:280`、`src/mengshen/generation/font_builder.py:299`

## webapp の「誤置換」の直し方

- 「誤置換」は規則が発火して期待と違う読みになったもの。根拠: `webapp/backend/services/gsub_checker.py:265-273`
- `validate_phrase.py` は語句表の整合（書式・重複・表に無い字や読み・含み合い）しか見ず、生成した GSUB の読みは見ない。
  原因はたいてい `outputs/` のパターン表が今の `outputs/merged-mapping-table.txt` の読み順とずれていること。
  mapping → pattern の順に再生成する。
  根拠: `tests/unit/data/test_pattern_table_consistency.py:185`、`tests/unit/data/test_pattern_table_consistency.py:239`

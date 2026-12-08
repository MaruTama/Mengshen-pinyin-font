# CLAUDE.md

萌神（Mengshen）拼音フォントは、中国語の漢字の上に拼音を表示するフォントを作るプロジェクト。
読みのデータ（`res/phonics/unicode_mapping_table/overwrite.txt` と submodule `res/pinyin-data`）と
多音字の語句表（`res/phonics/duo_yin_zi/phrases.txt`）から、GSUB の `rclt` で文脈に応じて読みを替え、
IVS で読みを選べる TTF を 2 書体（`han_serif`、`handwritten`）作る。ビルドの本体は `src/mengshen/`。

## 作業の進め方

pstack の poteto-mode で進める。ここに書くのは、このリポジトリでの上書きと約束だけ。

- 読みやデータの方針の分かれ目（どれを既定の読みにするか、読みを消すか、語句を足すか）は、
  `AskUserQuestion` で ユーザー に聞く。元に戻せる実装上の選択は聞かずに決め、報告する。
- `overwrite.txt`・`phrases.txt` と `src/` のコードは、変更の前に失敗するテストを書く。
  文書、skill、CI の設定、試作は対象外。
- ユーザー への返答、PR 本文、issue のコメントは日本語。コミットの件名は英語の `type(scope): subject`。
- マージは ユーザー の指示があったときだけ。リリース PR（release-please が作る `chore(master): release X.Y.Z`）も同じ。
  リリースは、リリース PR をマージしたときだけ出る。ふつうの PR はマージしてもリリースされない。
- PR は `gh pr merge <番号> --squash` でスカッシュマージする。master に載るコミットは PR の題名 1 行になり、それが
  変更履歴の 1 行になる。PR の題名は `type(scope): subject` で、変更の中身に合う種類にする（テストと修正の PR は `fix`）。
- コミットの種類が変更履歴と版番号を決める。`feat`（マイナーを上げる）、`data`・`fix`（パッチを上げる）が
  `CHANGELOG.md` に載る。利用者に関係のない変更は `chore`・`ci`・`docs`・`refactor`・`test` にする。
- データと `src/` の変更では、pstack の feature・bug-fix・refactoring に
  `.agents/playbooks/mengshen-data-and-code.md` の変更を重ねる。読みの判定は `.claude/skills/reading-triage/SKILL.md`、語句表は `.claude/skills/phrase-pattern/SKILL.md`。
- 語句の規則どうしが文の中で邪魔し合わないかは `.claude/skills/phrase-interference/SKILL.md` で調べる（2 つの語句が重なる文をすべて整形する）。
- 変更をビルドしたフォントで確かめる（両書体を作り、HarfBuzz で読みを見る）ときは `.claude/skills/verify/SKILL.md` に従う。
- フォント形式の制約は `docs/spec/FONT_SPEC.md` の「Specifications (Constraints)」と `docs/agent-notes/font-facts.md`。

## ルール → 強制する仕組み

| ルール | 強制する仕組み |
| --- | --- |
| `overwrite.txt`・`phrases.txt`・`src/` は失敗するテストを先に書く | なし（文章のみ） |
| 生成物（`outputs/*`、`docs/DUOYINZI_DICTIONARY.md`）は手で直さず、mapping → pattern → dictionary の順に再生成する | `tests/unit/data/test_pattern_table_consistency.py`、`tests/unit/data/test_output_order.py`（`outputs/duoyinzi_*`）、`tests/unit/tools/test_make_duoyinzi_dictionary.py`（文書）、`tests/unit/data/test_merged_mapping_table_fresh.py`（`outputs/merged-mapping-table.txt`）。`.github/workflows/ci-pipeline.yml` は `outputs/**`、`docs/DUOYINZI_DICTIONARY.md`、生成スクリプト、`res/pinyin-data` の変更でも動く |
| `phrases.txt` は `語句: 読み/読み` の書式で、`format_phrases.py` で整形済み | `tests/unit/data/test_format_phrases.py`、`tests/unit/data/test_phrase_source.py`、`make_pattern_table.py` の検査（誤りで終了コード 1） |
| 読みの方針（既定の読み・残す読み・消した読み） | `tests/unit/data/test_*.py` とフィクスチャ `tests/unit/data/aligned_defaults.tsv`、`kept_added_defaults.tsv`、`unattested_kept_readings.tsv`。hk pre-push の `core-tests` と `.github/workflows/ci-pipeline.yml` が実行する |
| Python は Ruff の lint と整形に従う（`pyproject.toml` の `[tool.ruff]`） | `scripts/check-lint.sh`。hk pre-commit の `lint-python`（ステージ済みのファイルを直して検査）と pre-push の `lint`、`.github/workflows/code-quality.yml`、`.github/workflows/yomilint.yml` が呼ぶ |
| Python は型の誤りが無い（`src/mengshen/`、`tests/`、`tools/`、`scripts/`、`webapp/backend/`、`res/phonics/`） | `scripts/check-types.sh`（ty。版は `pyproject.toml` の dev 依存で固定。範囲と規則は `pyproject.toml` の `[tool.ty]`、yomilint は `tools/yomilint/ty.toml` で `--project tools/yomilint` を付けて呼ぶ。`Any` を狭い型として返すのを禁じる規則 `unsound-return` も有効）。hk pre-commit の `type-check`・`type-check-yomilint` と、`.github/workflows/code-quality.yml`・`yomilint.yml` の「Type checking with ty」が呼ぶ。誤りがあれば失敗する。submodule は対象外 |
| `src/mengshen/` に bandit の指摘が無く、入れた依存に既知の脆弱性が無い | `scripts/check-security.sh`（bandit と pip-audit）。`.github/workflows/code-quality.yml` の「Security checks」が呼び、指摘があれば失敗する。hk pre-push の `security` は `--no-audit` で bandit だけを実行する |
| シェルスクリプト（`*.sh`）とワークフローの `run:` は shellcheck を通る | `scripts/check-shell.sh`（hk pre-commit の `shell-lint` と `code-quality.yml` の `workflow-lint` ジョブ）。`run:` は `scripts/check-workflows.sh` の actionlint が shellcheck を呼ぶ。例外は該当行の上に `# shellcheck disable=SC2086` のように番号と理由を書く |
| ワークフローと `.github/dependabot.yml` は actionlint と zizmor を通る（アクションはコミット SHA で固定、checkout は認証情報を残さない、権限は必要な分だけ） | `scripts/check-workflows.sh`。hk pre-commit の `workflow-lint` と、`.github/workflows/code-quality.yml` の `workflow-lint` ジョブが呼ぶ。例外は該当行に `# zizmor: ignore[規則]` と理由を書く |
| スペルと Markdown | hk pre-commit（`spell-check`、`markdown-lint`）、`.github/workflows/code-quality.yml`（`.claude/` と `.agents/` の Markdown も対象）。語は `cspell.json` に足す |
| Font Studio のバックエンドは `tests/webapp_api` が通る | `.github/workflows/ci-pipeline.yml` の test ジョブ（必須チェック「Run Tests」）が `tests/webapp_api/` を実行する |
| 固定した依存（`uv.lock`、アクションの SHA）は Dependabot の PR で更新する | `.github/dependabot.yml`（`uv` と `github-actions`、週 1 回、公開から 7 日たった版だけ）。PR は他と同じ必須チェックを通る |
| 依存を変えたら `uv lock` を実行し、`uv.lock` をコミットする | 各ワークフローの `uv sync --locked`（`pyproject.toml` と `uv.lock` が食い違うと失敗する）。プロジェクト自身の版は release-please が `release-please-config.json` の `extra-files` で `uv.lock` にも書く |
| 統合テスト（`tests/integration/test_complete_pipeline.py`。実物の otfccdump を使う）が通る | `.github/workflows/ci-pipeline.yml` の Build Font ジョブが、ビルドと検査のあとに実行する。hk の pre-push には入っていない |
| カバレッジ | `.github/workflows/ci-pipeline.yml` の test ジョブが `--cov=src/mengshen --cov-fail-under=62` で実行する（ローカルの `pytest.ini` には入れない） |
| リリースはリリース PR をマージしたときだけ出る | `.github/workflows/release.yml`（release-please が `release-please-config.json` と `.release-please-manifest.json` を読み、リリース PR を更新する。マージされると `vX.Y.Z` のタグと下書きのリリースを作り、フォントをビルドして検査に通ったら公開する）。検査で止まった下書きは、同じワークフローを手動でタグを指定して実行し直す |
| ビルド済みフォントは、すべての読みが表示され、GSUB が読めること | `scripts/check-built-fonts.sh`（GSUB のテスト `tests/integration/test_built_font_gsub.py` と、ベースライン付きの `yomilint check`）。`.github/workflows/ci-pipeline.yml`（PR で書体ごとにビルドして実行）と `.github/workflows/release.yml`（公開の前に実行し、失敗すればタグもリリースも作らない）が呼ぶ |
| マージは ユーザー の指示があったときだけ | なし（文章のみ） |
| PR の題名は `type(scope): subject` で、型は `release-please-config.json` にあるもの（題名が master のコミットになる。知らない型は変更履歴から黙って落ちる） | `scripts/check_pr_title.py`（型を `release-please-config.json` から読む）。`.github/workflows/pr-title.yml` がすべての PR で実行する。`tests/unit/scripts/test_check_pr_title.py` |
| リリースする版でユニットテストが通ること（リリース PR には CI が走らない） | `.github/workflows/release.yml` の公開ジョブが、ビルドの前に `tests/unit` を実行する。失敗すればリリースは下書きのまま |
| `hk.pkl` は hk が読める設定であること（知らないキーは誤りになる） | `.github/workflows/code-quality.yml` の `hk-config` ジョブ（固定した版の hk で `hk validate`） |
| master に入る PR は、テストと両書体のビルドに通っていること（リリース PR も同じ） | master のブランチ保護の必須チェック（`Run Tests`、`Build Font (han_serif)`、`Build Font (handwritten)`）。`.github/workflows/ci-pipeline.yml` はすべての PR で動く。リリース PR にも動くよう、release-please は環境 `CI` のシークレット `RELEASE_PLEASE_TOKEN`（個人のトークン。期限あり）で動き、切れていれば `release.yml` がその名前を挙げて失敗する |
| PR はスカッシュマージする（マージコミットだと、release-please が同じ変更を 2 回数える） | リポジトリの設定で、マージコミットは選べない。スカッシュのコミットは「PR の題名、本文なし」になる。リベースでのマージは選べる |
| master は PR を通して変える（直接の push、強制 push、削除はしない） | master のブランチ保護（PR が必須、承認は 0 件、管理者にも適用）。必須のステータスチェックは設定していない |

## コマンド

リポジトリのルートで実行する。

```bash
# 準備（新しい clone。道具は .mise.toml、Python のパッケージは uv.lock）
mise install && mise run setup

# 再生成（この順。pattern は outputs/merged-mapping-table.txt を、dictionary は outputs/duoyinzi_* を読む）
(cd res/phonics/unicode_mapping_table && python make_unicode_pinyin_map_table.py)
python res/phonics/duo_yin_zi/scripts/make_pattern_table.py
python tools/make_duoyinzi_dictionary.py            # --check で古さだけ調べる
python res/phonics/duo_yin_zi/scripts/format_phrases.py   # phrases.txt を整形（--check）

# フォントのビルド。CI とリリースはこのスクリプトで作る（表の再生成、template、両書体）
scripts/build-fonts.sh                 # 1 書体なら han_serif か handwritten を付ける

# 手で 1 段ずつ（make_template_jsons は、同じ元フォントと otfcc-rs のダンプが残っていれば何もしない）
export PATH="$(scripts/otfcc-rs.sh):$PATH"
PYTHONPATH=src python -m mengshen.scripts.make_template_jsons --style han_serif
PYTHONPATH=src python -m mengshen.scripts.retrieve_latin_alphabet --style han_serif
PYTHONPATH=src python -m mengshen.cli.main -t han_serif    # handwritten も同様

# テスト
python -m pytest tests/unit -q
```

`scripts/build-fonts.sh` と `tests/integration` は追跡中の `tmp/json/alphabet_for_pinyin_<style>.json` を書き直す（otfcc-rs が同じなら中身は変わらない）。実行後に `git status` を見て、変わっていたら `git checkout -- tmp/json` で戻す。ベースフォントのダンプ `tmp/json/template_<style>/` は git 管理外で、次のビルドが使い回す。

## 外部依存

- mise 2026.12.4 以上。`mise install` が `.mise.toml` の道具（Python、uv、hk、Node.js、cspell、markdownlint-cli）を CI と同じ版で入れ、`mise run setup` が `uv sync --all-extras` と `hk install` を実行する
- Python のパッケージは `uv.lock` が版を決める（`.venv`。CI と同じ版）
- otfcc-rs（`scripts/otfcc-rs.sh` が固定したリリースを取得し、SHA-256 を照合する。Linux x64 と macOS arm64。caryll otfcc 0.10.4 は GSUB を壊す。詳細は `docs/dev/BUILD.md` の「otfcc (otfcc-rs)」）
- フックの設定は `hk.pkl`

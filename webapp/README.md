# Mengshen Font Studio (webapp)

拼音フォント生成パイプラインをブラウザから操作するローカル Web アプリ。

## 構成

- `backend/` — FastAPI。既存の `src/refactored` パイプラインを再利用
- `frontend/` — Vite + React 19 + TypeScript + Tailwind CSS（ダークテーマ）

## 必要環境

- Python 3.11+（[uv](https://docs.astral.sh/uv/) 推奨: `uv venv && uv pip install -e ".[webapp]"`）
- Node.js 24+（[mise](https://mise.jdx.dev/) で管理。frontendの `vite ^8.3.5` が `node ^20.19.0 || >=22.12.0` を要求するため、Node 18 ではビルドできない）
- `otfccdump` / `otfccbuild`（フォント変換。[otfcc-rs](https://github.com/MaruTama/otfcc-rs) を固定コミットでビルドして `target/release` を PATH の先頭に置く。手順は [docs/dev/BUILD.md](../docs/dev/BUILD.md) の「otfcc (otfcc-rs)」）
- `jq`（`brew install jq`）

## 起動

```bash
# 初回のみ: フロントエンドをビルド
cd webapp/frontend && npm install && npm run build && cd ../..

# サーバー起動（リポジトリルートから）
./scripts/webapp.sh
# または
python -m uvicorn webapp.backend.main:app --port 8000
```

<http://localhost:8000> を開く。`./scripts/webapp.sh` のポートは環境変数 `PORT` で変えられる（例: `PORT=8080 ./scripts/webapp.sh`）。

開発時はフロントエンドを Vite で動かす（`/api` は :8000 にプロキシ）:

```bash
python -m uvicorn webapp.backend.main:app --port 8000 --reload &
cd webapp/frontend && npm run dev   # http://localhost:5173
```

## ワークフロー

1. **フォント選択** — 同梱プリセット（Source Han Serif / Xiaolai）または任意の TTF/OTF をアップロード
2. **ライセンス確認** — name テーブル（nameID 0/1/4/5/7/8/13/14）を表示し、承認を記録
3. **位置調整** — PinyinCanvas（width/height/base_line/tracking）と重なり回避をスライダーで調整。
   本番の配置計算（`PinyinGlyphGenerator`）をそのまま使った SVG プレビューが即時反映
4. **グリフ一覧** — 全グリフを検索・カテゴリフィルタ付きで閲覧、詳細から読み編集へ
5. **多音字 / GSUB** — 対応多音字の読み組み合わせと rclt (GSUB) テーブルのルールを表示。
   GSUB タブは「ルール一覧」と「グラフ」（文字ごとにコンテキスト→lookup→読みを可視化）を切替可能。
   「検証」タブでは res/phonics/duo_yin_zi のフレーズ表を全件シミュレートし、
   生成された GSUB が期待どおりの読みを表示するか確認できる（詳細は下記）
6. **読みの編集** — 文字ごとの拼音を置換/追加（ビルド時に反映）
7. **ビルド** — テンプレート準備（otfccdump）→ フルビルド（otfccbuild）→ TTF ダウンロード

## プロジェクトごとの保存データ

各プロジェクトは `tmp/projects/<id>/` に自己完結して保存されます（gitignore 済み）:

| パス | 内容 |
| --- | --- |
| `tmp/projects/<id>/project.json` | プロジェクト状態（フォント選択・ライセンス合意・canvas・読みの変更・タスク） |
| `tmp/projects/<id>/fonts/` | アップロード / 正規化されたフォント |
| `tmp/projects/<id>/json/` | 中間ファイル（テンプレート JSON・ビルド中間の template_output.json） |
| `tmp/projects/<id>/glyph_index.json` | グリフ一覧のインデックスキャッシュ |
| `outputs/webapp/<id>/<family>.ttf` | ビルド成果物 |

ビルド画面の「プロジェクトの保存データ」カードでファイル一覧とサイズを確認できます。
プロジェクト削除でこれらすべて（成果物含む）が削除されます。
プロジェクト配下にテンプレートがないときは、共有の `tmp/json/` にある書体ごとのファイル
（`template_main_<style>.json`、`template_glyf_<style>.json`、`alphabet_for_pinyin_<style>.json`）を読みます。
prepare は生成スクリプトが `tmp/json/` に書いたこれらのファイルを、プロジェクト配下へ移します。

## GSUB 検証タブのステータス区分

多音字 / GSUB → 検証 タブは、`res/phonics/duo_yin_zi/` のフレーズ表（期待読み）を
実際に生成された GSUB（rclt）テーブルに OpenType シェーパーと同じ手順で適用し、
文字ごとに次の3状態へ分類する（`webapp/backend/services/gsub_checker.py`）:

| ステータス | 意味 | 対応要否 |
| --- | --- | --- |
| **一致** | 表示される読みが期待どおり | 対応不要 |
| **GSUB未設定** | この熟語・文字にはまだ GSUB に置換ルールが無い（ごく一部は「置換しない」例外ルールによる意図的な抑止。例: 背着手 の 着）。標準の読み（readings[0]）のまま表示される。バグではなく未対応（カバレッジ不足） | 任意（パターン表への追加でカバレッジ拡張可） |
| **誤置換** | ルールは発火したが、期待と異なる読みに置換された | **要修正**。パターン表（`outputs/duoyinzi_single.txt` 等）の ss 番号が現在の `outputs/merged-mapping-table.txt` の読み順とずれている可能性が高い |

「誤置換」の直し方は `docs/agent-notes/font-facts.md` の「webapp の「誤置換」の直し方」を参照。

## テスト

テストには `.[dev]` の extra（pytest など）も要る: `uv pip install -e ".[dev,webapp]"`。

```bash
python -m pytest tests/webapp_api
cd webapp/frontend && npx tsc --noEmit && npm run build
```

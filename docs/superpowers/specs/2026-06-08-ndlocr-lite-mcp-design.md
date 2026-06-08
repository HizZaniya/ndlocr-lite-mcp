# NDLOCR-lite MCP サーバ 設計書

**日付:** 2026-06-08
**ステータス:** 承認済み

---

## 概要

[NDLOCR-lite](https://github.com/ndl-lab/ndlocr-lite) のCLIをラップし、OCR機能をMCPツールとして提供するサーバ。初回起動時にNDLOCR-lite本体を自動インストールするため、ユーザはMCPクライアントの設定を書くだけで利用できる。

---

## アーキテクチャ

### モジュール構成

```
src/ndlocr_lite_mcp/
├── server.py          # MCP層：FastMCPによるツール定義とサーバ起動
├── ndlocr_lite.py     # CLI呼び出し層：ndlocr-liteのサブプロセス実行とXML→JSON変換
├── image_converter.py # 画像変換層：非対応フォーマット→PNG変換
└── setup.py           # 初回セットアップ：uv tool installでndlocr-liteをインストール
```

**責務の分離（SOLID-S）:**
- `server.py` はMCPプロトコルのみ知っており、CLIや変換の詳細を知らない
- `ndlocr_lite.py` はNDLOCR-liteのCLIと出力XML形式のみ担当する
- `image_converter.py` は画像フォーマット変換のみ担当する

### 初回セットアップ

サーバ起動時に `setup.py` が `ndlocr-lite` コマンドの存在を確認し、なければ以下を実行する：

```bash
uv tool install git+https://github.com/ndl-lab/ndlocr-lite
```

これによりサーバは完全に自己完結する。ユーザはMCPクライアントの設定を書くだけでNDLOCR-liteが自動インストールされる。

### MCPクライアント設定例（Claude Desktop）

```json
{
  "mcpServers": {
    "ndlocr-lite": {
      "command": "uvx",
      "args": ["ndlocr-lite-mcp"]
    }
  }
}
```

---

## MCPツール定義

### `ocr_file`

単一の画像ファイルまたはPDFファイルに対してOCRを実行する。

**入力パラメータ:**

| パラメータ | 型 | デフォルト | 説明 |
|---|---|---|---|
| `source` | string | 必須 | ファイルの絶対パスまたは相対パス |
| `viz` | boolean | false | 認識領域を青枠で表示した可視化画像を生成するか |
| `enable_tcy` | boolean | false | 縦中横の読み取り改善を有効にするか |
| `output_dir` | string | null | 出力ファイルの保存先ディレクトリ（省略時はtempdir） |

**出力（JSON）:**

```json
{
  "source": "/path/to/original.webp",
  "pages": [
    {
      "page": 1,
      "text": "ページ全体の抽出テキスト",
      "regions": [
        {
          "id": 1,
          "text": "領域テキスト",
          "bbox": [x, y, width, height],
          "reading_order": 1
        }
      ],
      "viz_path": "/tmp/.../viz_filename.jpg"
    }
  ]
}
```

`viz_path` は `viz=true` かつ `output_dir` を指定した場合のみ含まれる。`output_dir` を省略した場合、vizファイルは保持されない。

### `ocr_directory`

ディレクトリ内の対応フォーマットの画像ファイルを一括OCRする。

**入力パラメータ:** `source` がディレクトリパスになる点以外は `ocr_file` と同じ。

**出力（JSON）:**

```json
{
  "source": "/path/to/dir",
  "files": [
    {
      "file": "image01.jpg",
      "pages": [ /* ocr_file の pages と同じ構造 */ ]
    }
  ]
}
```

---

## 対応画像フォーマット

### NDLOCR-liteネイティブ対応（変換不要）

`jpg` / `jpeg`、`png`、`tiff` / `tif`、`jp2`、`bmp`

### 自動変換で対応（`image_converter.py` が処理）

| フォーマット | 変換ライブラリ | 備考 |
|---|---|---|
| `webp` | Pillow | |
| `gif` | Pillow | 最初のフレームのみ |
| `avif` | Pillow + pillow-avif-plugin | |
| `heic` / `heif` | pillow-heif | Apple端末の写真 |
| `svg` | cairosvg | システムライブラリlibcairo2が必要 |
| `pdf` | pymupdf | 全ページをPNG化。1ページ = `pages` の1エントリ |

**変換インタフェース:**

```python
def convert_to_supported(path: Path) -> list[Path]:
    # ネイティブ対応形式の場合: [path] をそのまま返す
    # 非対応形式の場合: tempfileにPNG変換したPathのリストを返す
    # PDFの場合: 1ページにつき1つのPathを返す
```

### cairosvgの注意点

`cairosvg` はシステムライブラリ `libcairo2` が必要。SVGはOCR用途では稀なため、変換失敗時はそのファイルのみエラーとして扱い、ディレクトリ一括処理では他のファイルの処理を継続する。devcontainerのDockerfileに `libcairo2-dev` の追加が必要。

---

## データフロー

### `ocr_file`（単一ファイル）

```
source
  → image_converter.convert_to_supported(source)
      → [converted_path, ...]   （画像は1件、PDFはNページ分）
  → converted_pathごとに:
      ndlocr_lite.run(converted_path, output_dir)
        → サブプロセス: ndlocr-lite --sourceimg <path> --output <dir> [--viz] [--enable-tcy]
      parse_xml_to_json(output_dir / "<stem>.xml")
        → page dict
  → pagesリストに集約 → JSON返却
```

### `ocr_directory`（ディレクトリ）

```
sourceディレクトリ
  → 対応拡張子のファイルを列挙
  → 各ファイルに対してocr_fileと同じフロー
  → filesリストに集約 → JSON返却
```

---

## エラーハンドリング

| 状況 | 挙動 |
|---|---|
| `ndlocr-lite` 未インストール | 初回起動時に自動インストール。インストール失敗時は `RuntimeError` |
| 非対応フォーマット（例: `.xyz`） | MCPエラーレスポンスを返す |
| ndlocr-liteが非0終了 | stderrをメッセージに含めてMCPエラーレスポンスを返す |
| SVG変換失敗 | そのファイルのみスキップし、ディレクトリ処理は継続。結果の該当ファイルに `"error"` キーを含める |
| `output_dir` 省略時 | `tempfile.TemporaryDirectory` を使用。レスポンス組み立て後に自動削除 |

---

## 依存ライブラリ

```toml
[project]
dependencies = [
    "fastmcp>=3.3.1",
    "pymupdf>=1.25",       # PDF → PNG変換
    "pillow>=11.0",        # webp / gif / avif変換
    "pillow-heif>=0.21",   # heic / heif変換
    "cairosvg>=2.7",       # SVG変換（libcairo2が必要）
]
```

---

## READMEの記載要件

`README.md` には以下を記載する:

1. **MCPクライアント別の設定マニュアル** — Claude Desktop、Cursor 等のクライアントごとのステップバイステップ設定手順
2. **ツールリファレンス** — `ocr_file` と `ocr_directory` のパラメータ表とレスポンスのスキーマ
3. **対応フォーマット一覧** — ネイティブ対応と自動変換対応のフォーマット表
4. **NDLOCR-liteの帰属表示** — 「NDLOCR-liteは国立国会図書館がCC BY 4.0ライセンスで公開するものです」と明記

---

## ライセンス

このMCPサーバは **MITライセンス** で公開する。

NDLOCR-lite（CC BY 4.0）はCLIプロセスとして外部呼び出しするのみで、ソースコードの同梱・改変は行わない。CC BY 4.0の感染は発生しない。CC BY 4.0が要求する帰属表示（Attribution）は `README.md` に記載することで満たす。

---

## テスト方針（TDD）

| モジュール | テストアプローチ |
|---|---|
| `image_converter.py` | 各フォーマットの変換を実際の小さなテスト画像でユニットテスト |
| `ndlocr_lite.py` | `pytest-mock` でサブプロセスをモック。XMLパースはfixtureのXMLファイルでユニットテスト |
| `server.py` | FastMCPのテストクライアントで統合テスト。ndlocr_lite関数はモック |

テスト中にNDLOCR-liteの実際のモデル実行は行わない。サブプロセス呼び出しはすべてモックする。

# Changelog

## v0.2.0 (2026-06-10)

### Feat

- commitizen 設定を追加し dev 依存に追加
- pyproject.tomlにPyPI公開用メタデータを追加

### Refactor

- テストのpyproject読み込みをconftest.pyフィクスチャに集約

## v0.1.0 (2026-06-08)

### Feat

- server — ocr_directoryツールを実装
- server — ocr_fileツールを実装
- ndlocr_lite — CLIサブプロセス実行を実装
- ndlocr_lite — XML→JSONパースを実装
- image_converter — SVG変換を実装
- image_converter — PDFのpymupdf変換を実装
- image_converter — heic/heifのpillow-heif変換を実装
- image_converter — webp/gif/avifのPillow変換を実装
- image_converter — ネイティブフォーマットのパススルーを実装
- ndlocr-lite初回自動インストール機能を追加

### Fix

- PRテンプレートフックのtool_response文字列パースを修正

### Refactor

- cairosvg可用性チェックを__import__に変更
- 未使用の_ALL_SUFFIXESを削除

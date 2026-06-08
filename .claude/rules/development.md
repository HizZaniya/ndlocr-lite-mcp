# 開発原則

このプロジェクトではt-wada式TDD・YAGNI・SOLID・DRYの原則を厳密に守ります。

## TDD（t-wada 式）

- **Red → Green → Refactor** の順を必ず守る
- コードより先にテストを書く
- テストが通る最小限の実装のみ書く（Greenフェーズ）
- リファクタは全テストがGreenの状態でのみ行う
- テストなしでコード変更を行わない

## YAGNI（You Aren't Gonna Need It）

- 現在の要件に明示されていない機能は実装しない
- 将来の拡張を見越した抽象化・インタフェース追加は行わない
- 不要なオプション引数・設定値・フラグは作らない
- 「あると便利かもしれない」という理由だけでコードを書かない

## SOLID

- **S (Single Responsibility)**: 各モジュールは1つの責務のみ持つ
  - `server.py` = MCP プロトコル層のみ
  - `ndlocr_lite.py` = NDLOCR-lite CLI 呼び出し層のみ
- **O (Open/Closed)**: 変更にはテストを書いてから着手する
- **I (Interface Segregation)**: インタフェースはクライアントが必要とするメソッドのみ定義する
- **D (Dependency Inversion)**: 上位レイヤーは下位レイヤーの具体型に依存しない

## DRY（Don't Repeat Yourself）

- 重複するロジックは共通ヘルパーに集約する
- テストの共通セットアップは conftest.py フィクスチャに集約する
- エラー変換パターンは1か所に集める
- コピペコードを避ける

## コメント

- デフォルトはコメント不要
- WHYが非自明な場合のみコメントを書く
- 「何をしているか」は良い命名で表現する

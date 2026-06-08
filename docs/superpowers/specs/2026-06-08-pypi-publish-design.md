# PyPI 公開設計

## 概要

`ndlocr-lite-mcp` パッケージを PyPI に公開する。
GitHub Release 作成をトリガーに、TestPyPI → PyPI の順で自動公開する。認証は Trusted Publishing (OIDC) を使用する。

---

## アーキテクチャ

```
GitHub Release (published)
  └─► build ジョブ (uv build → dist/ アーティファクト)
        └─► publish-testpypi ジョブ (TestPyPI へ OIDC 公開)
              └─► publish-pypi ジョブ (PyPI へ OIDC 公開)
```

各ジョブは `needs:` で順次実行。前段ジョブが失敗すれば後続は実行されない。

---

## 変更対象ファイル

### 1. `pyproject.toml`

以下フィールドを `[project]` セクションに追加：

- `authors`: `[{ name = "HizZaniya" }]` (email 非公開のため省略)
- `keywords`: `["mcp", "ocr", "ndlocr", "japanese", "document"]`
- `classifiers`: 開発ステータス・ライセンス・Python バージョン・トピック
- `[project.urls]`: Homepage, Repository, Bug Tracker

### 2. `.github/workflows/publish.yml` (新規)

| ジョブ | 環境名 | 権限 |
|---|---|---|
| `build` | なし | `contents: read` |
| `publish-testpypi` | `testpypi` | `id-token: write` |
| `publish-pypi` | `pypi` | `id-token: write` |

- ビルドには `uv build` を使用
- 公開には `pypa/gh-action-pypi-publish@release/v1` を使用
- TestPyPI: `repository-url: https://test.pypi.org/legacy/`

---

## PyPI 側の手動セットアップ（ユーザー作業）

ワークフロー追加後、以下を一度だけ行う：

1. [PyPI](https://pypi.org/account/register/) と [TestPyPI](https://test.pypi.org/account/register/) にアカウント登録（未登録の場合）
2. **TestPyPI** → Account Settings → Publishing → Add a new publisher:
   - Owner: `HizZaniya`
   - Repository: `ndlocr-lite-mcp`
   - Workflow: `publish.yml`
   - Environment: `testpypi`
3. **PyPI** → 同様に:
   - Environment: `pypi`
4. **GitHub** → リポジトリ Settings → Environments → `testpypi` と `pypi` を新規作成

---

## エラーハンドリング

- TestPyPI 失敗 → PyPI ジョブは実行されない（`needs:` による制御）
- ビルド失敗 → 両公開ジョブとも実行されない
- バージョン重複 → PyPI がエラーを返す（`pyproject.toml` のバージョンを上げてから再リリース）

---

## テスト戦略

既存の `tests/` に変更なし。
ビルド生成物の正確性は `uv build` の出力と PyPI の wheel 検証に委ねる。
TestPyPI への公開成功がエンドツーエンドの検証となる。

---

## スコープ外

- バージョン自動バンプ（commitizen, bump-my-version 等）
- CHANGELOG 自動生成
- PyPI に公開済みパッケージのインストールテスト自動化

---
title: Release Automation Design
date: 2026-06-09
status: approved
---

# Release Automation Design

## 目的

PR マージ後の「バージョンバンプ → CHANGELOG 生成 → GitHub Release 作成 → PyPI 公開 → インストールテスト」を可能な限り自動化する。

## スコープ

- バージョン自動バンプ（commitizen）
- CHANGELOG 自動生成（commitizen）
- GitHub Release 自動作成（`gh release create`）
- PyPI 公開後のインストールテスト自動化

スコープ外：

- PR 作成・マージの自動化
- Dependabot・依存関係更新の自動化

---

## 全体パイプライン

```
開発者が GitHub UI で
「Actions → Release → Run workflow」を押す
         │
         ▼
  [release.yml] ─ ubuntu-latest
    ① cz bump
       - git log 解析 → patch/minor/major 自動判定
       - pyproject.toml の version 書き換え
       - CHANGELOG.md 更新
       - git commit + git tag 作成
    ② git push (commit + tag を main へ)
    ③ gh release create "v{VERSION}"
         │
         ▼（GitHub Release published がトリガー）
  [publish.yml] ─ 既存ジョブ + 新規ジョブ
    build          → dist/ を artifact としてアップロード
         │
    publish-testpypi  → TestPyPI へ OIDC 公開
         │
    publish-pypi      → PyPI へ OIDC 公開
         │
    install-test (新規)
       - pip install ndlocr-lite-mcp=={VERSION}
       - python -c "import ndlocr_lite_mcp"
       - ndlocr-lite-mcp --help
```

---

## 変更ファイル一覧

| ファイル | 変更種別 |
|----------|---------|
| `pyproject.toml` | commitizen 設定追加、dev 依存追加 |
| `.github/workflows/release.yml` | 新規作成 |
| `.github/workflows/publish.yml` | `install-test` ジョブ追加、`version` output 追加 |
| `CHANGELOG.md` | 新規作成（初回 `cz bump` で自動生成） |

---

## commitizen 設定（`pyproject.toml`）

### `[tool.commitizen]` セクション

```toml
[tool.commitizen]
name = "cz_conventional_commits"
tag_format = "v$version"
version_scheme = "pep440"
version_provider = "pep621"
update_changelog_on_bump = true
```

| キー | 値 | 意味 |
|------|----|------|
| `name` | `cz_conventional_commits` | conventional commits 規約を使用 |
| `tag_format` | `v$version` | タグを `v0.2.0` 形式に統一 |
| `version_scheme` | `pep440` | Python 標準の `0.1.0` 形式 |
| `version_provider` | `pep621` | `[project].version` を正本とする |
| `update_changelog_on_bump` | `true` | `cz bump` 時に CHANGELOG.md を自動更新 |

### dev 依存への追加

```toml
[dependency-groups]
dev = [
    "commitizen>=4.0",
    "pytest>=8.0",
    "pytest-asyncio>=0.24.0",
    "pytest-mock>=3.14",
    "pre-commit>=4.0",
    "ty>=0.0.38",
    "ruff>=0.15.14",
]
```

### バージョンバンプ自動判定ルール

| コミットプレフィックス | バンプ種別 | 例 |
|----------------------|----------|----|
| `fix:` のみ | patch | 0.1.0 → 0.1.1 |
| `feat:` を含む | minor | 0.1.0 → 0.2.0 |
| `BREAKING CHANGE:` フッター | major | 0.1.0 → 1.0.0 |

既存コミット（`feat:`, `fix:`, `ci:`, `docs:`）はそのまま機能する。

---

## `release.yml`（新規）

```yaml
name: Release

on:
  workflow_dispatch:

permissions:
  contents: write

jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - uses: astral-sh/setup-uv@v6
        with:
          python-version: "3.13"
          enable-cache: true

      - name: Install commitizen
        run: uv tool install commitizen

      - name: Configure git
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "github-actions[bot]@users.noreply.github.com"

      - name: Bump version and generate CHANGELOG
        run: cz bump --yes

      - name: Push commit and tag
        run: git push origin main --follow-tags

      - name: Create GitHub Release
        run: |
          VERSION=$(grep '^version' pyproject.toml | head -1 | sed 's/.*"\(.*\)"/\1/')
          gh release create "v${VERSION}" --title "v${VERSION}" --generate-notes
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

**設計上の判断：**

- `fetch-depth: 0`：`cz bump` が直前タグからの全コミットを解析するために必要
- `git push --follow-tags`：バンプコミットとタグを一回の push で送る
- `--generate-notes`：GitHub が PR タイトル・コミットからリリースノートを自動生成。CHANGELOG.md はリポジトリの永続記録として別途機能する
- `contents: write` 権限：main への直接 push に必要

---

## `publish.yml` の変更点

### ① `build` ジョブに `version` output を追加

```yaml
jobs:
  build:
    outputs:
      version: ${{ steps.get_version.outputs.version }}
    steps:
      # 既存ステップ（checkout, setup-uv, uv build, upload-artifact）
      - name: Get version
        id: get_version
        run: |
          VERSION=$(grep '^version' pyproject.toml | head -1 | sed 's/.*"\(.*\)"/\1/')
          echo "version=${VERSION}" >> $GITHUB_OUTPUT
```

### ② `install-test` ジョブを末尾に追加

```yaml
  install-test:
    needs: publish-pypi
    runs-on: ubuntu-latest
    steps:
      - name: Wait for PyPI propagation
        run: sleep 60

      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"

      - name: Install from PyPI
        run: pip install "ndlocr-lite-mcp==${{ needs.build.outputs.version }}"

      - name: Test import
        run: python -c "import ndlocr_lite_mcp; print('Import OK')"

      - name: Test CLI entry point
        run: ndlocr-lite-mcp --help
```

**設計上の判断：**

| 項目 | 理由 |
|------|------|
| `sleep 60` | PyPI のインデックス更新に最大数十秒かかるため |
| バージョン固定 `==X.Y.Z` | 旧バージョンをインストールして誤って成功するのを防ぐ |
| `needs: publish-pypi` のみ | `publish-pypi` → `publish-testpypi` → `build` の依存が推移的に解決される |

---

## テスト戦略

### commitizen 設定のテスト

- `cz check --commit-msg-file` で既存コミットメッセージが conventional commits に準拠しているか確認（CI に組み込まない、ローカル検証用）
- `pyproject.toml` の `[tool.commitizen]` 設定は `test_package.py` の既存テストで間接的に検証される

### install-test の成功基準

| ステップ | 成功条件 |
|----------|---------|
| `pip install` | exit code 0 |
| `import ndlocr_lite_mcp` | exit code 0（ImportError なし） |
| `ndlocr-lite-mcp --help` | exit code 0（エントリポイントが機能する） |

---

## 制約・前提条件

### PyPI / TestPyPI Trusted Publishers の登録（未実施）

`publish.yml` を動かすには、PyPI と TestPyPI それぞれで Trusted Publisher を登録する必要がある。

**TestPyPI（test.pypi.org）:**

1. https://test.pypi.org/manage/account/publishing/ を開く
2. "Add a new pending publisher" に以下を入力：
   - PyPI Project Name: `ndlocr-lite-mcp`
   - Owner: `HizZaniya`
   - Repository name: `ndlocr-lite-mcp`
   - Workflow filename: `publish.yml`
   - Environment name:（空欄）

**PyPI（pypi.org）:**

1. https://pypi.org/manage/account/publishing/ を開く
2. 同じ値で登録（Workflow filename: `publish.yml`）

登録後、初回リリース時に PyPI プロジェクトが自動作成される。

### その他の前提条件

- main ブランチへの直接 push を許可する（`github-actions[bot]` からの push を branch protection でブロックしていないこと）
- `GITHUB_TOKEN` の `contents: write` 権限はリポジトリのデフォルト設定で有効

# Release Automation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** PR マージ後のリリースパイプライン（バージョンバンプ・CHANGELOG 生成・GitHub Release 作成・PyPI 公開・インストールテスト）を自動化する。

**Architecture:** `release.yml`（workflow_dispatch）が commitizen で version bump と CHANGELOG 更新を行い GitHub Release を作成。Release published イベントが既存 `publish.yml` を起動し、TestPyPI → PyPI へ公開後に install-test ジョブが PyPI から実インストールして動作確認する。

**Tech Stack:** commitizen>=4.0, GitHub Actions (workflow_dispatch, OIDC Trusted Publishing), uv, pypa/gh-action-pypi-publish

---

## ブランチ

すべての作業は `feat/release-automation` ブランチで行う。

```bash
git checkout -b feat/release-automation
```

---

## 変更ファイル一覧

| ファイル | 種別 | 内容 |
|---------|------|------|
| `pyproject.toml` | 変更 | `[tool.commitizen]` セクション追加、`commitizen>=4.0` を dev 依存に追加 |
| `tests/test_package.py` | 変更 | commitizen 設定の検証テスト追加 |
| `CHANGELOG.md` | 新規 | 空ファイル（初回 `cz bump` で自動更新される） |
| `.github/workflows/release.yml` | 新規 | workflow_dispatch → cz bump → gh release create |
| `.github/workflows/publish.yml` | 変更 | `build` に `version` output 追加、`install-test` ジョブ追加 |

---

### Task 1: commitizen 設定を pyproject.toml に追加する

**Files:**
- Modify: `tests/test_package.py`
- Modify: `pyproject.toml`

- [ ] **Step 1: ブランチを作成する**

```bash
git checkout -b feat/release-automation
```

- [ ] **Step 2: 失敗するテストを書く**

`tests/test_package.py` の末尾に以下を追加する：

```python
def test_pyproject_has_commitizen_config(pyproject):
    cz = pyproject["tool"]["commitizen"]
    assert cz["name"] == "cz_conventional_commits"
    assert cz["tag_format"] == "v$version"
    assert cz["version_provider"] == "pep621"
    assert cz["update_changelog_on_bump"] is True
```

- [ ] **Step 3: テストが失敗することを確認する**

```bash
uv run pytest tests/test_package.py::test_pyproject_has_commitizen_config -v
```

期待結果: `FAILED` （`KeyError: 'commitizen'`）

- [ ] **Step 4: pyproject.toml に commitizen セクションを追加する**

`pyproject.toml` の `[tool.pytest.ini_options]` セクションの直前に以下を追加する：

```toml
[tool.commitizen]
name = "cz_conventional_commits"
tag_format = "v$version"
version_scheme = "pep440"
version_provider = "pep621"
update_changelog_on_bump = true

```

- [ ] **Step 5: commitizen を dev 依存に追加する**

`pyproject.toml` の `[dependency-groups]` を以下に更新する：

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

- [ ] **Step 6: uv sync で依存を更新する**

```bash
uv sync
```

期待結果: commitizen がインストールされる（出力に `commitizen` が含まれる）

- [ ] **Step 7: テストが通ることを確認する**

```bash
uv run pytest tests/test_package.py::test_pyproject_has_commitizen_config -v
```

期待結果: `PASSED`

- [ ] **Step 8: テストスイート全体が通ることを確認する**

```bash
uv run pytest tests/ -v
```

期待結果: 全テスト `PASSED`

- [ ] **Step 9: コミットする**

```bash
git add pyproject.toml tests/test_package.py uv.lock
git commit -m "feat: commitizen 設定を追加し dev 依存に追加"
```

---

### Task 2: CHANGELOG.md を初期化する

**Files:**
- Create: `CHANGELOG.md`

- [ ] **Step 1: 空の CHANGELOG.md を作成する**

`CHANGELOG.md` を以下の内容で作成する：

```markdown
# Changelog
```

- [ ] **Step 2: commitizen が認識できることを確認する**

```bash
uv run cz version --project
```

期待結果: `0.1.0`（pyproject.toml の version と一致）

- [ ] **Step 3: コミットする**

```bash
git add CHANGELOG.md
git commit -m "docs: CHANGELOG.md を初期化"
```

---

### Task 3: release.yml を新規作成する

**Files:**
- Create: `.github/workflows/release.yml`

- [ ] **Step 1: release.yml を作成する**

`.github/workflows/release.yml` を以下の内容で作成する：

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

- [ ] **Step 2: YAML 構文を確認する**

```bash
uv run pre-commit run check-yaml --files .github/workflows/release.yml
```

期待結果: `Passed`

- [ ] **Step 3: コミットする**

```bash
git add .github/workflows/release.yml
git commit -m "ci: release.yml を追加（workflow_dispatch による自動リリース）"
```

---

### Task 4: publish.yml に version output と install-test を追加する

**Files:**
- Modify: `.github/workflows/publish.yml`

- [ ] **Step 1: 現在の publish.yml の内容を確認する**

```bash
cat .github/workflows/publish.yml
```

期待結果: `build`, `publish-testpypi`, `publish-pypi` の 3 ジョブが存在する

- [ ] **Step 2: publish.yml を以下の内容に置き換える**

`.github/workflows/publish.yml` を以下の内容に更新する：

```yaml
name: Publish to PyPI

on:
  release:
    types: [published]

permissions:
  contents: read

jobs:
  build:
    name: Build distribution
    runs-on: ubuntu-latest
    outputs:
      version: ${{ steps.get_version.outputs.version }}
    steps:
      - uses: actions/checkout@v4

      - uses: astral-sh/setup-uv@v6
        with:
          python-version: "3.13"

      - run: uv build

      - name: Get version
        id: get_version
        run: |
          VERSION=$(grep '^version' pyproject.toml | head -1 | sed 's/.*"\(.*\)"/\1/')
          echo "version=${VERSION}" >> $GITHUB_OUTPUT

      - uses: actions/upload-artifact@v4
        with:
          name: dist
          path: dist/

  publish-testpypi:
    name: Publish to TestPyPI
    needs: build
    runs-on: ubuntu-latest
    environment: testpypi
    permissions:
      id-token: write
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: dist
          path: dist/

      - uses: pypa/gh-action-pypi-publish@release/v1
        with:
          repository-url: https://test.pypi.org/legacy/

  publish-pypi:
    name: Publish to PyPI
    needs: publish-testpypi
    runs-on: ubuntu-latest
    environment: pypi
    permissions:
      id-token: write
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: dist
          path: dist/

      - uses: pypa/gh-action-pypi-publish@release/v1

  install-test:
    name: Install test from PyPI
    needs: [build, publish-pypi]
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

- [ ] **Step 3: YAML 構文を確認する**

```bash
uv run pre-commit run check-yaml --files .github/workflows/publish.yml
```

期待結果: `Passed`

- [ ] **Step 4: テストスイート全体が引き続き通ることを確認する**

```bash
uv run pytest tests/ -v
```

期待結果: 全テスト `PASSED`

- [ ] **Step 5: コミットする**

```bash
git add .github/workflows/publish.yml
git commit -m "ci: publish.yml に version output と install-test ジョブを追加"
```

---

## 完了確認

全タスク完了後、以下を確認する：

- [ ] `uv run pytest tests/ -v` が全件 PASSED
- [ ] `git log --oneline feat/release-automation ^main` で 4 コミットが確認できる
- [ ] `.github/workflows/release.yml` が存在する
- [ ] `CHANGELOG.md` が存在する
- [ ] `pyproject.toml` に `[tool.commitizen]` セクションがある
- [ ] `publish.yml` に `install-test` ジョブがある

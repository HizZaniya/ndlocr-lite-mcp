# PyPI 公開 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `pyproject.toml` にPyPI公開に必要なメタデータを追加し、GitHub Actions による TestPyPI → PyPI 自動公開ワークフローを作成する。

**Architecture:** Release 作成をトリガーに `build → publish-testpypi → publish-pypi` を順次実行する単一ワークフロー。認証は Trusted Publishing (OIDC) を使用し、シークレット不要。

**Tech Stack:** hatchling (ビルド), `pypa/gh-action-pypi-publish@release/v1`, `astral-sh/setup-uv@v6`

---

## ファイルマップ

| ファイル | 操作 | 内容 |
|---|---|---|
| `pyproject.toml` | 修正 | `authors`, `keywords`, `classifiers`, `[project.urls]` を追加 |
| `tests/test_package.py` | 修正 | pyproject.toml のメタデータ検証テストを追加 |
| `.github/workflows/publish.yml` | 新規作成 | 公開ワークフロー |

---

## Task 1: pyproject.toml メタデータのテストを書く

**Files:**
- Modify: `tests/test_package.py`

- [ ] **Step 1: 失敗するテストを書く**

`tests/test_package.py` を以下の内容に置き換える：

```python
import tomllib
from pathlib import Path

import ndlocr_lite_mcp

_ROOT = Path(__file__).parent.parent


def test_import():
    assert ndlocr_lite_mcp is not None


def test_pyproject_has_authors():
    data = tomllib.loads((_ROOT / "pyproject.toml").read_text())
    authors = data["project"]["authors"]
    assert any(a.get("name") == "HizZaniya" for a in authors)


def test_pyproject_has_keywords():
    data = tomllib.loads((_ROOT / "pyproject.toml").read_text())
    keywords = data["project"]["keywords"]
    for kw in ["mcp", "ocr", "ndlocr", "japanese", "document"]:
        assert kw in keywords


def test_pyproject_has_classifiers():
    data = tomllib.loads((_ROOT / "pyproject.toml").read_text())
    classifiers = data["project"]["classifiers"]
    assert any("MIT" in c for c in classifiers)
    assert any("Python :: 3.13" in c for c in classifiers)


def test_pyproject_has_project_urls():
    data = tomllib.loads((_ROOT / "pyproject.toml").read_text())
    urls = data["project"]["urls"]
    assert "Repository" in urls
    assert "HizZaniya/ndlocr-lite-mcp" in urls["Repository"]
```

- [ ] **Step 2: テストが失敗することを確認する**

```bash
uv run pytest tests/test_package.py -v
```

期待: `test_pyproject_has_authors`, `test_pyproject_has_keywords`, `test_pyproject_has_classifiers`, `test_pyproject_has_project_urls` が `KeyError` で FAIL。`test_import` は PASS。

---

## Task 2: pyproject.toml にメタデータを追加する

**Files:**
- Modify: `pyproject.toml`

- [ ] **Step 3: pyproject.toml の `[project]` セクションを修正する**

`pyproject.toml` の `[project]` セクションを以下に置き換える（既存フィールドはすべて保持）：

```toml
[project]
name = "ndlocr-lite-mcp"
version = "0.1.0"
description = "MCP server wrapping the NDLOCR-lite CLI"
readme = "README.md"
requires-python = ">=3.13"
license = { file = "LICENSE" }
authors = [
    { name = "HizZaniya" },
]
keywords = ["mcp", "ocr", "ndlocr", "japanese", "document"]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.13",
    "Topic :: Scientific/Engineering :: Image Recognition",
    "Topic :: Text Processing",
]
dependencies = [
    "fastmcp>=3.3.1",
    "pymupdf>=1.25",
    "pillow>=11.0",
    "pillow-heif>=0.21",
    "cairosvg>=2.7",
]

[project.urls]
Homepage = "https://github.com/HizZaniya/ndlocr-lite-mcp"
Repository = "https://github.com/HizZaniya/ndlocr-lite-mcp"
"Bug Tracker" = "https://github.com/HizZaniya/ndlocr-lite-mcp/issues"
```

- [ ] **Step 4: テストが通ることを確認する**

```bash
uv run pytest tests/test_package.py -v
```

期待: 全 5 テストが PASS。

- [ ] **Step 5: 全テストが通ることを確認する**

```bash
uv run pytest tests/ -v
```

期待: 全テスト PASS。

- [ ] **Step 6: コミットする**

```bash
git add pyproject.toml tests/test_package.py
git commit -m "feat: pyproject.tomlにPyPI公開用メタデータを追加"
```

---

## Task 3: publish.yml ワークフローを作成する

**Files:**
- Create: `.github/workflows/publish.yml`

このファイルに Python ロジックはなくテスト不要。YAML 構文は pre-commit の `check-yaml` フックがコミット時に自動検証する。

- [ ] **Step 7: `.github/workflows/publish.yml` を作成する**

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
    steps:
      - uses: actions/checkout@v4

      - uses: astral-sh/setup-uv@v6
        with:
          python-version: "3.13"

      - run: uv build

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
```

- [ ] **Step 8: YAML 構文を手動検証する**

```bash
python -c "import yaml; yaml.safe_load(open('.github/workflows/publish.yml')); print('OK')"
```

期待: `OK` と表示される。

- [ ] **Step 9: コミットする（pre-commit が YAML を自動検証する）**

```bash
git add .github/workflows/publish.yml
git commit -m "ci: TestPyPI→PyPI自動公開ワークフローを追加"
```

---

## 実施後の手動セットアップ（ユーザー作業）

実装完了後、以下を一度だけ手動で行う：

1. **TestPyPI** (https://test.pypi.org) → Your account → Publishing → Add a new publisher
   - PyPI project name: `ndlocr-lite-mcp`
   - Owner: `HizZaniya`
   - Repository name: `ndlocr-lite-mcp`
   - Workflow name: `publish.yml`
   - Environment name: `testpypi`

2. **PyPI** (https://pypi.org) → 同様に
   - Environment name: `pypi`

3. **GitHub** → リポジトリ Settings → Environments
   - `testpypi` を新規作成
   - `pypi` を新規作成

4. GitHub Release を作成して動作確認する

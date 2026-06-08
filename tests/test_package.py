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

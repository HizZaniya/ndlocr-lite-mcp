import ndlocr_lite_mcp


def test_import():
    assert ndlocr_lite_mcp is not None


def test_pyproject_has_authors(pyproject):
    authors = pyproject["project"]["authors"]
    assert any(a.get("name") == "HizZaniya" for a in authors)


def test_pyproject_has_keywords(pyproject):
    keywords = pyproject["project"]["keywords"]
    for kw in ["mcp", "ocr", "ndlocr", "japanese", "document"]:
        assert kw in keywords


def test_pyproject_has_classifiers(pyproject):
    classifiers = pyproject["project"]["classifiers"]
    assert any("MIT" in c for c in classifiers)
    assert any("Python :: 3.13" in c for c in classifiers)


def test_pyproject_has_project_urls(pyproject):
    urls = pyproject["project"]["urls"]
    assert "Repository" in urls
    assert "HizZaniya/ndlocr-lite-mcp" in urls["Repository"]

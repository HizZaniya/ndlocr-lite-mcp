# NDLOCR-lite MCP サーバ 実装計画

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** NDLOCR-liteをCLIラッパーとして呼び出し、OCR結果を構造化JSONで返すMCPサーバを実装する。

**Architecture:** `server.py`（MCP層）→ `ndlocr_lite.py`（CLI呼び出し・XMLパース層）＋ `image_converter.py`（画像変換層）の3層構造。`setup.py`がサーバ初回起動時にNDLOCR-lite本体を自動インストールする。MCPツールは`ocr_file`・`ocr_directory`の2本。

**Tech Stack:** Python 3.13, FastMCP 3.4.x, Pillow 11.x, pymupdf 1.25, pillow-heif, cairosvg, pytest, pytest-mock, pytest-asyncio

---

## ファイル構成

**新規作成:**
- `src/ndlocr_lite_mcp/setup.py` — `ensure_installed()`: `ndlocr-lite`コマンドの存在確認と自動インストール
- `src/ndlocr_lite_mcp/image_converter.py` — `convert_to_supported(path) -> list[Path]`: 非対応フォーマットをPNGに変換
- `tests/test_setup.py` — setup.pyのユニットテスト
- `tests/test_image_converter.py` — 各フォーマット変換のユニットテスト
- `tests/test_ndlocr_lite.py` — CLIサブプロセス実行・XMLパースのユニットテスト
- `tests/test_server.py` — MCPツールの統合テスト
- `tests/fixtures/sample.xml` — XMLパーステスト用フィクスチャ

**変更:**
- `src/ndlocr_lite_mcp/ndlocr_lite.py` — 新規作成（`run()` + `parse_xml_to_json()`）
- `src/ndlocr_lite_mcp/server.py` — 全面置き換え（`ocr_file`・`ocr_directory`ツール定義）
- `pyproject.toml` — 依存ライブラリ追加
- `.devcontainer/Dockerfile` — libcairo2-dev追加
- `README.md` — MCPクライアント設定マニュアル・ツールリファレンス全面記述

---

## Task 1: 依存ライブラリの追加とDockerfileの更新

**Files:**
- Modify: `pyproject.toml`
- Modify: `.devcontainer/Dockerfile`

- [ ] **Step 1: pyproject.tomlの依存ライブラリを追加する**

`pyproject.toml` の `[project]` セクションを以下に変更する:

```toml
[project]
name = "ndlocr-lite-mcp"
version = "0.1.0"
description = "MCP server wrapping the NDLOCR-lite CLI"
readme = "README.md"
requires-python = ">=3.13"
license = { file = "LICENSE" }
dependencies = [
    "fastmcp>=3.3.1",
    "pymupdf>=1.25",
    "pillow>=11.0",
    "pillow-heif>=0.21",
    "cairosvg>=2.7",
]
```

- [ ] **Step 2: Dockerfileにlibcairo2-devを追加する**

`.devcontainer/Dockerfile` の最初の `apt-get install` コマンドを以下に変更する:

```dockerfile
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl git ca-certificates gnupg jq shellcheck libcairo2-dev \
    && rm -rf /var/lib/apt/lists/*
```

- [ ] **Step 3: 依存ライブラリをインストールする**

```bash
uv sync --dev
```

Expected: `pymupdf`, `pillow`, `pillow-heif`, `cairosvg` が `.venv` にインストールされる（エラーなし）

- [ ] **Step 4: コミット**

```bash
git add pyproject.toml uv.lock .devcontainer/Dockerfile
git commit -m "chore: 依存ライブラリを追加（pymupdf/pillow/pillow-heif/cairosvg）"
```

---

## Task 2: setup.py — ndlocr-liteの初回自動インストール

**Files:**
- Create: `src/ndlocr_lite_mcp/setup.py`
- Create: `tests/test_setup.py`

- [ ] **Step 1: テストを書く（失敗することを確認）**

`tests/test_setup.py` を作成する:

```python
import subprocess
import pytest
from ndlocr_lite_mcp.setup import ensure_installed


def test_does_nothing_when_already_installed(mocker):
    mocker.patch("shutil.which", return_value="/usr/bin/ndlocr-lite")
    mock_run = mocker.patch("subprocess.run")

    ensure_installed()

    mock_run.assert_not_called()


def test_installs_via_uv_when_missing(mocker):
    mocker.patch("shutil.which", return_value=None)
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = subprocess.CompletedProcess(
        args=[], returncode=0, stdout="", stderr=""
    )

    ensure_installed()

    mock_run.assert_called_once_with(
        ["uv", "tool", "install", "git+https://github.com/ndl-lab/ndlocr-lite"],
        capture_output=True,
        text=True,
    )


def test_raises_on_install_failure(mocker):
    mocker.patch("shutil.which", return_value=None)
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = subprocess.CompletedProcess(
        args=[], returncode=1, stdout="", stderr="error details"
    )

    with pytest.raises(RuntimeError, match="Failed to install ndlocr-lite"):
        ensure_installed()
```

- [ ] **Step 2: テストが失敗することを確認する**

```bash
uv run pytest tests/test_setup.py -v
```

Expected: `ImportError: cannot import name 'ensure_installed'` またはモジュール未存在エラー

- [ ] **Step 3: 最小実装を書く**

`src/ndlocr_lite_mcp/setup.py` を作成する:

```python
import shutil
import subprocess


def ensure_installed() -> None:
    if shutil.which("ndlocr-lite") is not None:
        return
    result = subprocess.run(
        ["uv", "tool", "install", "git+https://github.com/ndl-lab/ndlocr-lite"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Failed to install ndlocr-lite:\n{result.stderr}")
```

- [ ] **Step 4: テストがパスすることを確認する**

```bash
uv run pytest tests/test_setup.py -v
```

Expected: 3 passed

- [ ] **Step 5: コミット**

```bash
git add src/ndlocr_lite_mcp/setup.py tests/test_setup.py
git commit -m "feat: ndlocr-lite初回自動インストール機能を追加"
```

---

## Task 3: image_converter.py — ネイティブフォーマットのパススルーと未対応形式のエラー

**Files:**
- Create: `src/ndlocr_lite_mcp/image_converter.py`
- Create: `tests/test_image_converter.py`

- [ ] **Step 1: テストを書く（失敗することを確認）**

`tests/test_image_converter.py` を作成する:

```python
from pathlib import Path
import pytest
from ndlocr_lite_mcp.image_converter import convert_to_supported


@pytest.mark.parametrize("ext", [".jpg", ".jpeg", ".png", ".tiff", ".tif", ".jp2", ".bmp"])
def test_native_formats_returned_as_is(tmp_path, ext):
    img = tmp_path / f"image{ext}"
    img.touch()

    result = convert_to_supported(img)

    assert result == [img]


def test_unsupported_extension_raises_value_error(tmp_path):
    img = tmp_path / "image.xyz"
    img.touch()

    with pytest.raises(ValueError, match="Unsupported image format"):
        convert_to_supported(img)
```

- [ ] **Step 2: テストが失敗することを確認する**

```bash
uv run pytest tests/test_image_converter.py -v
```

Expected: ImportError

- [ ] **Step 3: 最小実装を書く**

`src/ndlocr_lite_mcp/image_converter.py` を作成する:

```python
from pathlib import Path

_NATIVE_SUFFIXES = frozenset({".jpg", ".jpeg", ".png", ".tiff", ".tif", ".jp2", ".bmp"})
_ALL_SUFFIXES = _NATIVE_SUFFIXES | frozenset({".webp", ".gif", ".avif", ".heic", ".heif", ".svg", ".pdf"})


def convert_to_supported(path: Path) -> list[Path]:
    suffix = path.suffix.lower()
    if suffix in _NATIVE_SUFFIXES:
        return [path]
    if suffix == ".pdf":
        return _convert_pdf(path)
    if suffix in {".webp", ".gif", ".avif"}:
        return [_convert_pillow(path)]
    if suffix in {".heic", ".heif"}:
        return [_convert_heif(path)]
    if suffix == ".svg":
        return [_convert_svg(path)]
    raise ValueError(f"Unsupported image format: {suffix!r}")


def _convert_pillow(path: Path) -> Path:
    raise NotImplementedError


def _convert_heif(path: Path) -> Path:
    raise NotImplementedError


def _convert_svg(path: Path) -> Path:
    raise NotImplementedError


def _convert_pdf(path: Path) -> list[Path]:
    raise NotImplementedError
```

- [ ] **Step 4: テストがパスすることを確認する**

```bash
uv run pytest tests/test_image_converter.py -v
```

Expected: 9 passed

- [ ] **Step 5: コミット**

```bash
git add src/ndlocr_lite_mcp/image_converter.py tests/test_image_converter.py
git commit -m "feat: image_converter — ネイティブフォーマットのパススルーを実装"
```

---

## Task 4: image_converter.py — Pillow変換 (webp/gif/avif)

**Files:**
- Modify: `src/ndlocr_lite_mcp/image_converter.py`
- Modify: `tests/test_image_converter.py`

- [ ] **Step 1: テストを追加する（失敗することを確認）**

`tests/test_image_converter.py` の末尾に追加する:

```python
from PIL import Image


def _make_png(tmp_path: Path, name: str) -> Path:
    p = tmp_path / name
    Image.new("RGB", (4, 4), color=(255, 255, 255)).save(str(p))
    return p


def test_webp_converted_to_png(tmp_path):
    src = tmp_path / "image.webp"
    Image.new("RGB", (4, 4), color=(255, 255, 255)).save(str(src), "WEBP")

    results = convert_to_supported(src)

    assert len(results) == 1
    assert results[0].suffix == ".png"
    assert results[0].exists()


def test_gif_converted_to_png(tmp_path):
    src = tmp_path / "image.gif"
    Image.new("RGB", (4, 4), color=(255, 255, 255)).save(str(src), "GIF")

    results = convert_to_supported(src)

    assert len(results) == 1
    assert results[0].suffix == ".png"
    assert results[0].exists()


def test_pillow_conversion_result_is_valid_png(tmp_path):
    src = tmp_path / "image.webp"
    Image.new("RGB", (4, 4), color=(128, 0, 0)).save(str(src), "WEBP")

    results = convert_to_supported(src)
    img = Image.open(results[0])

    assert img.format == "PNG"
    assert img.mode == "RGB"
```

- [ ] **Step 2: テストが失敗することを確認する**

```bash
uv run pytest tests/test_image_converter.py::test_webp_converted_to_png -v
```

Expected: `NotImplementedError`

- [ ] **Step 3: `_convert_pillow` を実装する**

`image_converter.py` の `_convert_pillow` 関数を置き換える:

```python
def _convert_pillow(path: Path) -> Path:
    import tempfile
    from PIL import Image

    img = Image.open(path)
    if img.mode not in {"RGB", "L"}:
        img = img.convert("RGB")
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.save(tmp.name, "PNG")
    return Path(tmp.name)
```

- [ ] **Step 4: テストがパスすることを確認する**

```bash
uv run pytest tests/test_image_converter.py -v
```

Expected: 全テストがパス（12 passed 前後）

- [ ] **Step 5: コミット**

```bash
git add src/ndlocr_lite_mcp/image_converter.py tests/test_image_converter.py
git commit -m "feat: image_converter — webp/gif/avifのPillow変換を実装"
```

---

## Task 5: image_converter.py — HEIC/HEIF変換

**Files:**
- Modify: `src/ndlocr_lite_mcp/image_converter.py`
- Modify: `tests/test_image_converter.py`

- [ ] **Step 1: テストを追加する（失敗することを確認）**

`tests/test_image_converter.py` の末尾に追加する:

```python
def test_heic_converted_to_png(tmp_path):
    import pillow_heif
    from PIL import Image as PILImage

    pillow_heif.register_heif_opener()
    src = tmp_path / "image.heic"
    # pillow_heifを使ってHEIC形式で保存
    img = PILImage.new("RGB", (4, 4), color=(0, 128, 255))
    heif_file = pillow_heif.from_pillow(img)
    heif_file.save(str(src))

    results = convert_to_supported(src)

    assert len(results) == 1
    assert results[0].suffix == ".png"
    assert results[0].exists()
```

- [ ] **Step 2: テストが失敗することを確認する**

```bash
uv run pytest tests/test_image_converter.py::test_heic_converted_to_png -v
```

Expected: `NotImplementedError`

- [ ] **Step 3: `_convert_heif` を実装する**

`image_converter.py` の `_convert_heif` 関数を置き換える:

```python
def _convert_heif(path: Path) -> Path:
    import tempfile
    import pillow_heif
    from PIL import Image

    pillow_heif.register_heif_opener()
    img = Image.open(path)
    if img.mode not in {"RGB", "L"}:
        img = img.convert("RGB")
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.save(tmp.name, "PNG")
    return Path(tmp.name)
```

- [ ] **Step 4: テストがパスすることを確認する**

```bash
uv run pytest tests/test_image_converter.py -v
```

Expected: 全テストがパス

- [ ] **Step 5: コミット**

```bash
git add src/ndlocr_lite_mcp/image_converter.py tests/test_image_converter.py
git commit -m "feat: image_converter — heic/heifのpillow-heif変換を実装"
```

---

## Task 6: image_converter.py — PDF変換 (pymupdf)

**Files:**
- Modify: `src/ndlocr_lite_mcp/image_converter.py`
- Modify: `tests/test_image_converter.py`

- [ ] **Step 1: テストを追加する（失敗することを確認）**

`tests/test_image_converter.py` の末尾に追加する:

```python
def test_pdf_converted_to_one_png_per_page(tmp_path):
    import fitz

    src = tmp_path / "doc.pdf"
    doc = fitz.open()
    doc.new_page(width=100, height=100)
    doc.new_page(width=100, height=100)
    doc.save(str(src))
    doc.close()

    results = convert_to_supported(src)

    assert len(results) == 2
    for p in results:
        assert p.suffix == ".png"
        assert p.exists()


def test_single_page_pdf_returns_one_path(tmp_path):
    import fitz

    src = tmp_path / "single.pdf"
    doc = fitz.open()
    doc.new_page(width=100, height=100)
    doc.save(str(src))
    doc.close()

    results = convert_to_supported(src)

    assert len(results) == 1
```

- [ ] **Step 2: テストが失敗することを確認する**

```bash
uv run pytest tests/test_image_converter.py::test_pdf_converted_to_one_png_per_page -v
```

Expected: `NotImplementedError`

- [ ] **Step 3: `_convert_pdf` を実装する**

`image_converter.py` の `_convert_pdf` 関数を置き換える:

```python
def _convert_pdf(path: Path) -> list[Path]:
    import tempfile
    import fitz

    doc = fitz.open(str(path))
    paths = []
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        pix = page.get_pixmap()
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        pix.save(tmp.name)
        paths.append(Path(tmp.name))
    doc.close()
    return paths
```

- [ ] **Step 4: テストがパスすることを確認する**

```bash
uv run pytest tests/test_image_converter.py -v
```

Expected: 全テストがパス

- [ ] **Step 5: コミット**

```bash
git add src/ndlocr_lite_mcp/image_converter.py tests/test_image_converter.py
git commit -m "feat: image_converter — PDFのpymupdf変換を実装"
```

---

## Task 7: image_converter.py — SVG変換とエラーハンドリング

**Files:**
- Modify: `src/ndlocr_lite_mcp/image_converter.py`
- Modify: `tests/test_image_converter.py`

- [ ] **Step 1: テストを追加する（失敗することを確認）**

`tests/test_image_converter.py` の末尾に追加する:

```python
_MINIMAL_SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">'
    b'<rect width="10" height="10" fill="white"/>'
    b"</svg>"
)


def test_svg_converted_to_png(tmp_path):
    src = tmp_path / "image.svg"
    src.write_bytes(_MINIMAL_SVG)

    results = convert_to_supported(src)

    assert len(results) == 1
    assert results[0].suffix == ".png"
    assert results[0].exists()


def test_svg_raises_value_error_when_cairosvg_unavailable(tmp_path, mocker):
    src = tmp_path / "image.svg"
    src.write_bytes(_MINIMAL_SVG)
    mocker.patch.dict("sys.modules", {"cairosvg": None})

    with pytest.raises(ValueError, match="SVG conversion requires cairosvg"):
        convert_to_supported(src)
```

- [ ] **Step 2: テストが失敗することを確認する**

```bash
uv run pytest tests/test_image_converter.py::test_svg_converted_to_png -v
```

Expected: `NotImplementedError`

- [ ] **Step 3: `_convert_svg` を実装する**

`image_converter.py` の `_convert_svg` 関数を置き換える:

```python
def _convert_svg(path: Path) -> Path:
    import tempfile

    try:
        import cairosvg
    except ImportError:
        raise ValueError("SVG conversion requires cairosvg: pip install cairosvg")

    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    cairosvg.svg2png(url=str(path), write_to=tmp.name)
    return Path(tmp.name)
```

- [ ] **Step 4: テストがパスすることを確認する**

```bash
uv run pytest tests/test_image_converter.py -v
```

Expected: 全テストがパス

- [ ] **Step 5: コミット**

```bash
git add src/ndlocr_lite_mcp/image_converter.py tests/test_image_converter.py
git commit -m "feat: image_converter — SVG変換を実装"
```

---

## Task 8: ndlocr_lite.py — XML→JSONパース

**Files:**
- Create: `src/ndlocr_lite_mcp/ndlocr_lite.py`
- Create: `tests/test_ndlocr_lite.py`
- Create: `tests/fixtures/sample.xml`

- [ ] **Step 1: フィクスチャXMLを作成する**

`tests/fixtures/` ディレクトリを作成し、`tests/fixtures/sample.xml` を作成する:

```xml
<?xml version="1.0" encoding="utf-8"?>
<OCRDATASET>
<PAGE IMAGENAME="test_image.jpg" WIDTH="1000" HEIGHT="800">
  <TEXTBLOCK CONF="0.950">
    <LINE TYPE="本文" X="100" Y="100" WIDTH="400" HEIGHT="30" CONF="0.920" PRED_CHAR_CNT="2.000" ORDER="0" STRING="テスト行その一" />
    <LINE TYPE="本文" X="100" Y="140" WIDTH="400" HEIGHT="30" CONF="0.930" PRED_CHAR_CNT="2.000" ORDER="2" STRING="テスト行その三" />
    <SHAPE><POLYGON POINTS="100,100,100,170,500,170,500,100" /></SHAPE>
  </TEXTBLOCK>
  <TEXTBLOCK CONF="0.980">
    <LINE TYPE="タイトル本文" X="100" Y="200" WIDTH="200" HEIGHT="25" CONF="0.960" PRED_CHAR_CNT="3.000" ORDER="1" STRING="テスト行その二" />
    <SHAPE><POLYGON POINTS="100,200,100,225,300,225,300,200" /></SHAPE>
  </TEXTBLOCK>
  <BLOCK TYPE="図版" X="600" Y="100" WIDTH="300" HEIGHT="200" CONF="0.900" />
</PAGE>
</OCRDATASET>
```

- [ ] **Step 2: テストを書く（失敗することを確認）**

`tests/test_ndlocr_lite.py` を作成する:

```python
from pathlib import Path
import pytest
from ndlocr_lite_mcp.ndlocr_lite import parse_xml_to_json

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_parse_xml_returns_correct_structure():
    result = parse_xml_to_json(FIXTURES_DIR / "sample.xml", page_num=1)

    assert result["page"] == 1
    assert isinstance(result["text"], str)
    assert isinstance(result["regions"], list)


def test_parse_xml_regions_sorted_by_order():
    result = parse_xml_to_json(FIXTURES_DIR / "sample.xml", page_num=1)

    orders = [r["order"] for r in result["regions"]]
    assert orders == sorted(orders)


def test_parse_xml_text_is_lines_joined():
    result = parse_xml_to_json(FIXTURES_DIR / "sample.xml", page_num=1)

    # ORDER 0, 1, 2 の順
    assert result["text"] == "テスト行その一\nテスト行その二\nテスト行その三"


def test_parse_xml_region_fields():
    result = parse_xml_to_json(FIXTURES_DIR / "sample.xml", page_num=1)
    region = result["regions"][0]  # ORDER=0

    assert region["order"] == 0
    assert region["type"] == "本文"
    assert region["text"] == "テスト行その一"
    assert region["bbox"] == [100, 100, 400, 30]
    assert abs(region["conf"] - 0.920) < 1e-9


def test_parse_xml_page_num_is_passed_through():
    result = parse_xml_to_json(FIXTURES_DIR / "sample.xml", page_num=3)

    assert result["page"] == 3


def test_parse_xml_ignores_non_text_blocks():
    result = parse_xml_to_json(FIXTURES_DIR / "sample.xml", page_num=1)

    # BLOCK TYPE="図版" は regions に含まれない
    assert all(r.get("text") is not None for r in result["regions"])
    assert len(result["regions"]) == 3  # LINEは3つ
```

- [ ] **Step 3: テストが失敗することを確認する**

```bash
uv run pytest tests/test_ndlocr_lite.py -v
```

Expected: ImportError

- [ ] **Step 4: `parse_xml_to_json` を実装する**

`src/ndlocr_lite_mcp/ndlocr_lite.py` を作成する:

```python
import xml.etree.ElementTree as ET
from pathlib import Path


def parse_xml_to_json(xml_path: Path, page_num: int = 1) -> dict:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    page_el = root.find("PAGE")

    lines: list[dict] = []
    for textblock in page_el.findall("TEXTBLOCK"):
        for line in textblock.findall("LINE"):
            conf_str = line.get("CONF")
            lines.append(
                {
                    "order": int(line.get("ORDER", 0)),
                    "type": line.get("TYPE", ""),
                    "text": line.get("STRING", ""),
                    "bbox": [
                        int(line.get("X", 0)),
                        int(line.get("Y", 0)),
                        int(line.get("WIDTH", 0)),
                        int(line.get("HEIGHT", 0)),
                    ],
                    "conf": float(conf_str) if conf_str else None,
                }
            )

    lines.sort(key=lambda x: x["order"])
    text = "\n".join(line["text"] for line in lines)
    return {"page": page_num, "text": text, "regions": lines}
```

- [ ] **Step 5: テストがパスすることを確認する**

```bash
uv run pytest tests/test_ndlocr_lite.py -v
```

Expected: 6 passed

- [ ] **Step 6: コミット**

```bash
git add src/ndlocr_lite_mcp/ndlocr_lite.py tests/test_ndlocr_lite.py tests/fixtures/sample.xml
git commit -m "feat: ndlocr_lite — XML→JSONパースを実装"
```

---

## Task 9: ndlocr_lite.py — CLIサブプロセス実行

**Files:**
- Modify: `src/ndlocr_lite_mcp/ndlocr_lite.py`
- Modify: `tests/test_ndlocr_lite.py`

- [ ] **Step 1: テストを追加する（失敗することを確認）**

`tests/test_ndlocr_lite.py` の末尾に追加する:

```python
import subprocess
from ndlocr_lite_mcp.ndlocr_lite import run


def test_run_calls_correct_command(mocker, tmp_path):
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = subprocess.CompletedProcess(
        args=[], returncode=0, stdout="", stderr=""
    )
    source = tmp_path / "image.png"
    output_dir = tmp_path / "out"

    run(source, output_dir)

    mock_run.assert_called_once_with(
        ["ndlocr-lite", "--sourceimg", str(source), "--output", str(output_dir)],
        capture_output=True,
        text=True,
    )


def test_run_adds_viz_flag_when_requested(mocker, tmp_path):
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = subprocess.CompletedProcess(
        args=[], returncode=0, stdout="", stderr=""
    )

    run(tmp_path / "image.png", tmp_path / "out", viz=True)

    call_args = mock_run.call_args[0][0]
    assert "--viz" in call_args
    assert "True" in call_args


def test_run_adds_enable_tcy_flag_when_requested(mocker, tmp_path):
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = subprocess.CompletedProcess(
        args=[], returncode=0, stdout="", stderr=""
    )

    run(tmp_path / "image.png", tmp_path / "out", enable_tcy=True)

    call_args = mock_run.call_args[0][0]
    assert "--enable-tcy" in call_args


def test_run_raises_on_nonzero_exit(mocker, tmp_path):
    mock_run = mocker.patch("subprocess.run")
    mock_run.return_value = subprocess.CompletedProcess(
        args=[], returncode=1, stdout="", stderr="model error"
    )

    with pytest.raises(RuntimeError, match="ndlocr-lite failed"):
        run(tmp_path / "image.png", tmp_path / "out")
```

- [ ] **Step 2: テストが失敗することを確認する**

```bash
uv run pytest tests/test_ndlocr_lite.py::test_run_calls_correct_command -v
```

Expected: ImportError または AttributeError

- [ ] **Step 3: `run()` を実装する**

`src/ndlocr_lite_mcp/ndlocr_lite.py` の `parse_xml_to_json` の上に追加する:

```python
import subprocess


def run(
    source_path: Path,
    output_dir: Path,
    *,
    viz: bool = False,
    enable_tcy: bool = False,
) -> None:
    cmd = ["ndlocr-lite", "--sourceimg", str(source_path), "--output", str(output_dir)]
    if viz:
        cmd += ["--viz", "True"]
    if enable_tcy:
        cmd += ["--enable-tcy"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ndlocr-lite failed:\n{result.stderr}")
```

- [ ] **Step 4: テストがパスすることを確認する**

```bash
uv run pytest tests/test_ndlocr_lite.py -v
```

Expected: 10 passed

- [ ] **Step 5: コミット**

```bash
git add src/ndlocr_lite_mcp/ndlocr_lite.py tests/test_ndlocr_lite.py
git commit -m "feat: ndlocr_lite — CLIサブプロセス実行を実装"
```

---

## Task 10: server.py — `ocr_file` ツール

**Files:**
- Modify: `src/ndlocr_lite_mcp/server.py`
- Create: `tests/test_server.py`

- [ ] **Step 1: テストを書く（失敗することを確認）**

`tests/test_server.py` を作成する:

```python
import pytest
from fastmcp.client import Client
from ndlocr_lite_mcp.server import mcp

_MOCK_PAGE = {"page": 1, "text": "テスト", "regions": []}


@pytest.mark.asyncio
async def test_ocr_file_returns_structured_json(tmp_path, mocker):
    mocker.patch("ndlocr_lite_mcp.server.ensure_installed")
    mocker.patch(
        "ndlocr_lite_mcp.server.convert_to_supported",
        return_value=[tmp_path / "converted.png"],
    )
    mocker.patch("ndlocr_lite_mcp.server.run")
    mocker.patch("ndlocr_lite_mcp.server.parse_xml_to_json", return_value=_MOCK_PAGE)

    async with Client(mcp) as client:
        result = await client.call_tool("ocr_file", {"source": str(tmp_path / "test.jpg")})

    assert not result.is_error
    assert result.data["pages"] == [_MOCK_PAGE]
    assert "source" in result.data


@pytest.mark.asyncio
async def test_ocr_file_calls_ensure_installed(tmp_path, mocker):
    mock_ensure = mocker.patch("ndlocr_lite_mcp.server.ensure_installed")
    mocker.patch(
        "ndlocr_lite_mcp.server.convert_to_supported",
        return_value=[tmp_path / "converted.png"],
    )
    mocker.patch("ndlocr_lite_mcp.server.run")
    mocker.patch("ndlocr_lite_mcp.server.parse_xml_to_json", return_value=_MOCK_PAGE)

    async with Client(mcp) as client:
        await client.call_tool("ocr_file", {"source": str(tmp_path / "test.jpg")})

    mock_ensure.assert_called_once()


@pytest.mark.asyncio
async def test_ocr_file_viz_path_included_when_output_dir_specified(tmp_path, mocker):
    viz_path = tmp_path / "out" / "viz_converted.png"
    viz_path.parent.mkdir(parents=True)
    viz_path.touch()

    mocker.patch("ndlocr_lite_mcp.server.ensure_installed")
    mocker.patch(
        "ndlocr_lite_mcp.server.convert_to_supported",
        return_value=[tmp_path / "converted.png"],
    )
    mocker.patch("ndlocr_lite_mcp.server.run")
    mocker.patch("ndlocr_lite_mcp.server.parse_xml_to_json", return_value=dict(_MOCK_PAGE))

    async with Client(mcp) as client:
        result = await client.call_tool(
            "ocr_file",
            {"source": str(tmp_path / "test.jpg"), "viz": True, "output_dir": str(tmp_path / "out")},
        )

    assert not result.is_error
    assert result.data["pages"][0].get("viz_path") is not None


@pytest.mark.asyncio
async def test_ocr_file_pdf_returns_multiple_pages(tmp_path, mocker):
    pages = [
        {"page": 1, "text": "ページ1", "regions": []},
        {"page": 2, "text": "ページ2", "regions": []},
    ]
    mocker.patch("ndlocr_lite_mcp.server.ensure_installed")
    mocker.patch(
        "ndlocr_lite_mcp.server.convert_to_supported",
        return_value=[tmp_path / "p1.png", tmp_path / "p2.png"],
    )
    mocker.patch("ndlocr_lite_mcp.server.run")
    mocker.patch("ndlocr_lite_mcp.server.parse_xml_to_json", side_effect=pages)

    async with Client(mcp) as client:
        result = await client.call_tool("ocr_file", {"source": str(tmp_path / "doc.pdf")})

    assert not result.is_error
    assert len(result.data["pages"]) == 2
    assert result.data["pages"][0]["page"] == 1
    assert result.data["pages"][1]["page"] == 2
```

- [ ] **Step 2: テストが失敗することを確認する**

```bash
uv run pytest tests/test_server.py -v
```

Expected: AttributeError（`ocr_file` ツールが未定義）

- [ ] **Step 3: `server.py` を実装する**

`src/ndlocr_lite_mcp/server.py` を以下に全面置き換えする:

```python
import tempfile
from pathlib import Path

from fastmcp import FastMCP

from ndlocr_lite_mcp.image_converter import convert_to_supported
from ndlocr_lite_mcp.ndlocr_lite import parse_xml_to_json, run
from ndlocr_lite_mcp.setup import ensure_installed

mcp = FastMCP(
    "ndlocr-lite-mcp",
    instructions=(
        "OCR server for Japanese documents powered by NDLOCR-lite. "
        "Supports image files (jpg, png, tiff, webp, heic, pdf, svg, etc.) "
        "and returns structured JSON with recognized text and region details."
    ),
)

_SUPPORTED_EXTENSIONS = frozenset(
    {".jpg", ".jpeg", ".png", ".tiff", ".tif", ".jp2", ".bmp",
     ".webp", ".gif", ".avif", ".heic", ".heif", ".svg", ".pdf"}
)


def _process_file(
    source_path: Path,
    out_path: Path,
    *,
    viz: bool,
    enable_tcy: bool,
    persist_viz: bool,
) -> dict:
    converted_paths = convert_to_supported(source_path)
    pages = []
    for i, converted in enumerate(converted_paths, start=1):
        run(converted, out_path, viz=viz, enable_tcy=enable_tcy)
        xml_path = out_path / (converted.stem + ".xml")
        page = parse_xml_to_json(xml_path, page_num=i)
        if viz and persist_viz:
            viz_candidate = out_path / ("viz_" + converted.name)
            if viz_candidate.exists():
                page["viz_path"] = str(viz_candidate)
        pages.append(page)
    return {"source": str(source_path), "pages": pages}


@mcp.tool()
def ocr_file(
    source: str,
    viz: bool = False,
    enable_tcy: bool = False,
    output_dir: str | None = None,
) -> dict:
    """
    Run OCR on a single image or PDF file using NDLOCR-lite.

    Supported formats (native): jpg, jpeg, png, tiff, tif, jp2, bmp.
    Supported formats (auto-converted): webp, gif, avif, heic, heif, svg, pdf.
    PDF files are processed page by page; each page becomes one entry in 'pages'.

    When viz=True and output_dir is specified, a visualization image path is
    included per page under 'viz_path'.

    Returns:
        {
            "source": str,
            "pages": [{"page": int, "text": str, "regions": [...], "viz_path": str?}]
        }
    """
    ensure_installed()
    source_path = Path(source)
    persist_viz = output_dir is not None

    if output_dir is not None:
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        return _process_file(source_path, out_path, viz=viz, enable_tcy=enable_tcy, persist_viz=True)

    with tempfile.TemporaryDirectory() as tmp:
        return _process_file(
            source_path, Path(tmp), viz=viz, enable_tcy=enable_tcy, persist_viz=False
        )


def main() -> None:
    mcp.run()
```

- [ ] **Step 4: テストがパスすることを確認する**

```bash
uv run pytest tests/test_server.py -v
```

Expected: 4 passed

- [ ] **Step 5: 全テストを実行して既存テストが壊れていないことを確認する**

```bash
uv run pytest -v
```

Expected: 全テストがパス

- [ ] **Step 6: コミット**

```bash
git add src/ndlocr_lite_mcp/server.py tests/test_server.py
git commit -m "feat: server — ocr_fileツールを実装"
```

---

## Task 11: server.py — `ocr_directory` ツール

**Files:**
- Modify: `src/ndlocr_lite_mcp/server.py`
- Modify: `tests/test_server.py`

- [ ] **Step 1: テストを追加する（失敗することを確認）**

`tests/test_server.py` の末尾に追加する:

```python
@pytest.mark.asyncio
async def test_ocr_directory_returns_files_list(tmp_path, mocker):
    (tmp_path / "a.jpg").touch()
    (tmp_path / "b.png").touch()
    (tmp_path / "skip.txt").touch()

    mocker.patch("ndlocr_lite_mcp.server.ensure_installed")
    mocker.patch(
        "ndlocr_lite_mcp.server.convert_to_supported",
        side_effect=lambda p: [p],
    )
    mocker.patch("ndlocr_lite_mcp.server.run")
    mocker.patch(
        "ndlocr_lite_mcp.server.parse_xml_to_json",
        return_value={"page": 1, "text": "", "regions": []},
    )

    async with Client(mcp) as client:
        result = await client.call_tool("ocr_directory", {"source": str(tmp_path)})

    assert not result.is_error
    assert result.data["source"] == str(tmp_path)
    filenames = [f["file"] for f in result.data["files"]]
    assert "a.jpg" in filenames
    assert "b.png" in filenames
    assert "skip.txt" not in filenames


@pytest.mark.asyncio
async def test_ocr_directory_includes_error_for_failed_file(tmp_path, mocker):
    (tmp_path / "ok.jpg").touch()
    (tmp_path / "bad.jpg").touch()

    mocker.patch("ndlocr_lite_mcp.server.ensure_installed")

    def side_effect(p):
        if p.name == "bad.jpg":
            raise RuntimeError("OCR failed")
        return [p]

    mocker.patch("ndlocr_lite_mcp.server.convert_to_supported", side_effect=side_effect)
    mocker.patch("ndlocr_lite_mcp.server.run")
    mocker.patch(
        "ndlocr_lite_mcp.server.parse_xml_to_json",
        return_value={"page": 1, "text": "", "regions": []},
    )

    async with Client(mcp) as client:
        result = await client.call_tool("ocr_directory", {"source": str(tmp_path)})

    assert not result.is_error
    bad_entry = next(f for f in result.data["files"] if f["file"] == "bad.jpg")
    assert "error" in bad_entry
```

- [ ] **Step 2: テストが失敗することを確認する**

```bash
uv run pytest tests/test_server.py::test_ocr_directory_returns_files_list -v
```

Expected: AttributeError（`ocr_directory` ツールが未定義）

- [ ] **Step 3: `ocr_directory` ツールを `server.py` に追加する**

`server.py` の `main()` 関数の直前に追加する:

```python
def _process_file_entry(
    file_path: Path,
    out_path: Path,
    *,
    viz: bool,
    enable_tcy: bool,
    persist_viz: bool,
) -> dict:
    try:
        result = _process_file(
            file_path, out_path, viz=viz, enable_tcy=enable_tcy, persist_viz=persist_viz
        )
        return {"file": file_path.name, "pages": result["pages"]}
    except Exception as e:
        return {"file": file_path.name, "error": str(e)}


@mcp.tool()
def ocr_directory(
    source: str,
    viz: bool = False,
    enable_tcy: bool = False,
    output_dir: str | None = None,
) -> dict:
    """
    Run OCR on all supported image files in a directory using NDLOCR-lite.

    Processes files with extensions: jpg, jpeg, png, tiff, tif, jp2, bmp,
    webp, gif, avif, heic, heif, svg, pdf. Other file types are skipped.

    If a file fails (unsupported format, OCR error, etc.), it is included
    in the response with an 'error' key instead of 'pages'.

    Returns:
        {
            "source": str,
            "files": [{"file": str, "pages": [...]} | {"file": str, "error": str}]
        }
    """
    ensure_installed()
    source_path = Path(source)
    files = sorted(
        f
        for f in source_path.iterdir()
        if f.is_file() and f.suffix.lower() in _SUPPORTED_EXTENSIONS
    )

    if output_dir is not None:
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        file_results = [
            _process_file_entry(f, out_path, viz=viz, enable_tcy=enable_tcy, persist_viz=True)
            for f in files
        ]
    else:
        with tempfile.TemporaryDirectory() as tmp:
            file_results = [
                _process_file_entry(
                    f, Path(tmp), viz=viz, enable_tcy=enable_tcy, persist_viz=False
                )
                for f in files
            ]

    return {"source": str(source_path), "files": file_results}
```

- [ ] **Step 4: テストがパスすることを確認する**

```bash
uv run pytest tests/test_server.py -v
```

Expected: 6 passed

- [ ] **Step 5: 全テストを実行する**

```bash
uv run pytest -v
```

Expected: 全テストがパス

- [ ] **Step 6: コミット**

```bash
git add src/ndlocr_lite_mcp/server.py tests/test_server.py
git commit -m "feat: server — ocr_directoryツールを実装"
```

---

## Task 12: README更新

**Files:**
- Modify: `README.md`

- [ ] **Step 1: README.md を以下の内容で全面書き換えする**

```markdown
# NDLOCR-lite MCP

> [NDLOCR-lite](https://github.com/ndl-lab/ndlocr-lite) の薄いCLIラッパーとして機能するMCPサーバ

[![Ko-fi](https://img.shields.io/badge/Ko--fi-hizzaniya-ff5e5b?logo=ko-fi)](https://ko-fi.com/hizzaniya)

NDLOCR-lite MCP は、日本語文書のOCRをAIアシスタントから直接実行できるMCPサーバです。
MCPクライアントの設定を書くだけで、NDLOCR-lite本体の自動インストールも含めてすぐに使えます。

## 必要なもの

- [uv](https://github.com/astral-sh/uv) がインストールされていること

## MCPクライアントの設定

### Claude Desktop

`~/Library/Application Support/Claude/claude_desktop_config.json`（macOS）または
`%APPDATA%\Claude\claude_desktop_config.json`（Windows）に追記する:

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

### Cursor

`.cursor/mcp.json` または Cursor のグローバル設定に追記する:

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

### VS Code（GitHub Copilot MCP）

`.vscode/mcp.json` に追記する:

```json
{
  "servers": {
    "ndlocr-lite": {
      "type": "stdio",
      "command": "uvx",
      "args": ["ndlocr-lite-mcp"]
    }
  }
}
```

設定を保存してクライアントを再起動してください。
初回起動時にNDLOCR-lite本体（約数百MB）が自動でインストールされます。

## ツールリファレンス

### `ocr_file` — 単一ファイルのOCR

| パラメータ | 型 | デフォルト | 説明 |
|---|---|---|---|
| `source` | string | 必須 | ファイルの絶対パスまたは相対パス |
| `viz` | boolean | false | 認識領域の可視化画像を生成するか |
| `enable_tcy` | boolean | false | 縦中横の読み取り改善を有効にするか |
| `output_dir` | string | null | 出力先ディレクトリ（省略時はtempdir。vizを保持したい場合は指定） |

**レスポンス例:**

```json
{
  "source": "/path/to/image.webp",
  "pages": [
    {
      "page": 1,
      "text": "認識されたテキスト全文",
      "regions": [
        {
          "order": 0,
          "type": "本文",
          "text": "行のテキスト",
          "bbox": [100, 200, 400, 30],
          "conf": 0.942
        }
      ],
      "viz_path": "/path/to/output/viz_image.jpg"
    }
  ]
}
```

`viz_path` は `viz=true` かつ `output_dir` を指定した場合のみ含まれます。
PDFは1ページにつき1エントリが `pages` に追加されます。

### `ocr_directory` — ディレクトリ一括OCR

| パラメータ | 型 | デフォルト | 説明 |
|---|---|---|---|
| `source` | string | 必須 | ディレクトリのパス |
| `viz` | boolean | false | 認識領域の可視化画像を生成するか |
| `enable_tcy` | boolean | false | 縦中横の読み取り改善を有効にするか |
| `output_dir` | string | null | 出力先ディレクトリ |

**レスポンス例:**

```json
{
  "source": "/path/to/dir",
  "files": [
    {
      "file": "image01.jpg",
      "pages": [{ "page": 1, "text": "...", "regions": [] }]
    },
    {
      "file": "broken.heic",
      "error": "conversion failed: ..."
    }
  ]
}
```

## 対応フォーマット

| フォーマット | 拡張子 | 備考 |
|---|---|---|
| JPEG | `.jpg` `.jpeg` | ネイティブ対応 |
| PNG | `.png` | ネイティブ対応 |
| TIFF | `.tiff` `.tif` | ネイティブ対応 |
| JPEG 2000 | `.jp2` | ネイティブ対応 |
| BMP | `.bmp` | ネイティブ対応 |
| WebP | `.webp` | 自動変換（Pillow） |
| GIF | `.gif` | 自動変換（Pillow、最初のフレームのみ） |
| AVIF | `.avif` | 自動変換（Pillow） |
| HEIC/HEIF | `.heic` `.heif` | 自動変換（pillow-heif） |
| SVG | `.svg` | 自動変換（cairosvg、要libcairo2） |
| PDF | `.pdf` | 自動変換（pymupdf、全ページ処理） |

## ライセンス

このMCPサーバは [MIT License](./LICENSE) のもとで公開されています。

---

**NDLOCR-liteについて:**
本サーバが使用するOCRエンジン [NDLOCR-lite](https://github.com/ndl-lab/ndlocr-lite) は、
**国立国会図書館** が [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ja) ライセンスで公開するものです。
```

- [ ] **Step 2: READMEをコミットする**

```bash
git add README.md
git commit -m "docs: READMEにMCPクライアント設定マニュアルとツールリファレンスを追加"
```

---

## セルフレビュー

**Spec対照チェック:**

| 要件 | 対応タスク |
|---|---|
| uvxでNDLOCR-liteを自動インストール | Task 2 (`ensure_installed`) |
| ファイル単体OCR | Task 10 (`ocr_file`) |
| ディレクトリ一括OCR | Task 11 (`ocr_directory`) |
| 画像フォーマット自動変換（webp/gif/avif） | Task 4 |
| HEIC/HEIF変換 | Task 5 |
| PDF変換（ページ分割） | Task 6 |
| SVG変換 | Task 7 |
| 構造化JSON返却 | Task 8, 10, 11 |
| viz対応 | Task 10, 11 |
| プロンプト/description英語 | Task 10, 11（`@mcp.tool()` docstring） |
| README: MCPクライアント設定マニュアル | Task 12 |
| README: ツールリファレンス | Task 12 |
| README: NDLOCR-lite帰属表示 | Task 12 |
| libcairo2-devをDockerfileに追加 | Task 1 |

全要件がカバーされています。

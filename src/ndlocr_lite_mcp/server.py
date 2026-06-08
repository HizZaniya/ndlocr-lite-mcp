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
    {
        ".jpg",
        ".jpeg",
        ".png",
        ".tiff",
        ".tif",
        ".jp2",
        ".bmp",
        ".webp",
        ".gif",
        ".avif",
        ".heic",
        ".heif",
        ".svg",
        ".pdf",
    }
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

    if output_dir is not None:
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        return _process_file(
            source_path, out_path, viz=viz, enable_tcy=enable_tcy, persist_viz=True
        )

    with tempfile.TemporaryDirectory() as tmp:
        return _process_file(
            source_path, Path(tmp), viz=viz, enable_tcy=enable_tcy, persist_viz=False
        )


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
                _process_file_entry(f, Path(tmp), viz=viz, enable_tcy=enable_tcy, persist_viz=False)
                for f in files
            ]

    return {"source": str(source_path), "files": file_results}


def main() -> None:
    mcp.run()

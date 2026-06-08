# NDLOCR-lite MCP Server — Design Spec

**Date:** 2026-06-08
**Status:** Approved

---

## Overview

A Model Context Protocol (MCP) server that wraps the [NDLOCR-lite](https://github.com/ndl-lab/ndlocr-lite) CLI to provide OCR capabilities as MCP tools. The server auto-installs NDLOCR-lite on first launch; users only need to add an MCP configuration entry.

---

## Architecture

### Module structure

```
src/ndlocr_lite_mcp/
├── server.py          # MCP layer: FastMCP tool definitions and server entry point
├── ndlocr_lite.py     # CLI layer: subprocess invocation of ndlocr-lite, XML→JSON parsing
├── image_converter.py # Conversion layer: unsupported format → PNG conversion
└── setup.py           # First-run setup: installs ndlocr-lite via uv tool install
```

**Separation of concerns (SOLID-S):**
- `server.py` knows only MCP protocol; it has no knowledge of CLI details or image conversion
- `ndlocr_lite.py` knows only the ndlocr-lite CLI and its XML output format
- `image_converter.py` knows only image format conversion

### First-run setup

On server startup, `setup.py` checks for the `ndlocr-lite` command. If absent, it runs:

```bash
uv tool install git+https://github.com/ndl-lab/ndlocr-lite
```

This makes the server fully self-contained: users configure their MCP client and NDLOCR-lite is installed automatically on first launch.

### MCP client configuration example (Claude Desktop)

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

---

## MCP Tools

### `ocr_file`

Runs OCR on a single image or PDF file.

**Input parameters:**

| Parameter | Type | Default | Description |
|---|---|---|---|
| `source` | string | required | Absolute or relative path to the file |
| `viz` | boolean | false | Generate layout visualization image |
| `enable_tcy` | boolean | false | Improve vertical-in-horizontal text recognition |
| `output_dir` | string | null | Directory to save output files (temp dir if omitted) |

**Output (JSON):**

```json
{
  "source": "/path/to/original.webp",
  "pages": [
    {
      "page": 1,
      "text": "Extracted full text for this page",
      "regions": [
        {
          "id": 1,
          "text": "region text",
          "bbox": [x, y, width, height],
          "reading_order": 1
        }
      ],
      "viz_path": "/tmp/.../viz_filename.jpg"
    }
  ]
}
```

`viz_path` is present only when `viz=true` and `output_dir` is specified (viz files are written to `output_dir`). When `output_dir` is omitted, viz files are not persisted.

### `ocr_directory`

Runs OCR on all supported image files in a directory.

**Input parameters:** same as `ocr_file` except `source` is a directory path.

**Output (JSON):**

```json
{
  "source": "/path/to/dir",
  "files": [
    {
      "file": "image01.jpg",
      "pages": [ /* same structure as ocr_file pages */ ]
    }
  ]
}
```

---

## Image Format Support

### NDLOCR-lite native formats (no conversion needed)

`jpg` / `jpeg`, `png`, `tiff` / `tif`, `jp2`, `bmp`

### Auto-converted formats (handled by `image_converter.py`)

| Format | Library | Notes |
|---|---|---|
| `webp` | Pillow | |
| `gif` | Pillow | First frame only |
| `avif` | Pillow + pillow-avif-plugin | |
| `heic` / `heif` | pillow-heif | Common on Apple devices |
| `svg` | cairosvg | Requires libcairo system library |
| `pdf` | pymupdf | Each page converted to PNG; 1 page = 1 entry in `pages` |

**Conversion interface:**

```python
def convert_to_supported(path: Path) -> list[Path]:
    # Returns [path] unchanged if already supported.
    # Returns list of temp PNG Paths for unsupported formats.
    # PDF returns one Path per page.
```

### cairosvg dependency note

`cairosvg` requires the system library `libcairo2`. SVG is an uncommon OCR target; conversion failures for SVG files are reported as an error on that file only — other files in a directory batch are unaffected.

---

## Data Flow

### `ocr_file` (single file)

```
source
  → image_converter.convert_to_supported(source)
      → [converted_path, ...]   (one path for images, N paths for PDF)
  → for each converted_path:
      ndlocr_lite.run(converted_path, output_dir)
        → subprocess: ndlocr-lite --sourceimg <path> --output <dir> [--viz] [--enable-tcy]
      parse_xml_to_json(output_dir / "<stem>.xml")
        → page dict
  → assemble pages list → return JSON
```

### `ocr_directory` (directory)

```
source dir
  → enumerate files matching supported extensions
  → for each file: same flow as ocr_file
  → assemble files list → return JSON
```

---

## Error Handling

| Situation | Behavior |
|---|---|
| `ndlocr-lite` not installed | Auto-install on first launch; raise `RuntimeError` if install fails |
| Unsupported format (e.g. `.xyz`) | Return MCP error response with descriptive message |
| ndlocr-lite exits non-zero | Include stderr in MCP error response |
| SVG/cairosvg conversion fails | Skip that file; include `"error"` key for that file in directory results |
| `output_dir` omitted | Use `tempfile.TemporaryDirectory`; cleaned up after response is assembled |

---

## Dependencies

```toml
[project]
dependencies = [
    "fastmcp>=3.3.1",
    "pymupdf>=1.25",       # PDF → PNG conversion
    "pillow>=11.0",        # webp / gif / avif conversion
    "pillow-heif>=0.21",   # heic / heif conversion
    "cairosvg>=2.7",       # SVG conversion (optional; requires libcairo2)
]
```

The `devcontainer` Dockerfile needs `libcairo2-dev` added for cairosvg support.

---

## README Requirements

The `README.md` must include:

1. **MCP configuration manual** — step-by-step setup for Claude Desktop, Cursor, and other MCP clients
2. **Tool reference** — `ocr_file` and `ocr_directory` parameter tables and response schema
3. **Supported formats** — table of natively supported and auto-converted formats
4. **NDLOCR-lite attribution** — "NDLOCR-lite is published by the National Diet Library under CC BY 4.0"

---

## License

This MCP server is licensed under **MIT**.

NDLOCR-lite (CC BY 4.0) is invoked as an external CLI process; its source code is not embedded or modified. Attribution is provided in `README.md` as required by CC BY 4.0.

---

## Testing Strategy

| Module | Approach |
|---|---|
| `image_converter.py` | Unit tests for each format conversion using actual small test images |
| `ndlocr_lite.py` | Unit tests with `pytest-mock` mocking subprocess; XML→JSON parsing tested with fixture XML files |
| `server.py` | Integration tests via FastMCP test client; ndlocr_lite functions mocked |

NDLOCR-lite model execution is never invoked during tests. All subprocess calls are mocked.

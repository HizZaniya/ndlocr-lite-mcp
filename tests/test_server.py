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
            {
                "source": str(tmp_path / "test.jpg"),
                "viz": True,
                "output_dir": str(tmp_path / "out"),
            },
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

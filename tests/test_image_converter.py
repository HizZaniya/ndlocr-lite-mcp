import pytest
from PIL import Image

from ndlocr_lite_mcp.image_converter import convert_to_supported

# Check if cairosvg is available (both importable and system libs present)
try:
    import cairosvg  # noqa: F401

    HAS_CAIROSVG = True
except (ImportError, OSError):
    HAS_CAIROSVG = False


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


def test_heic_converted_to_png(tmp_path):
    import pillow_heif
    from PIL import Image as PILImage

    pillow_heif.register_heif_opener()
    src = tmp_path / "image.heic"
    img = PILImage.new("RGB", (4, 4), color=(0, 128, 255))
    heif_file = pillow_heif.from_pillow(img)
    heif_file.save(str(src))

    results = convert_to_supported(src)

    assert len(results) == 1
    assert results[0].suffix == ".png"
    assert results[0].exists()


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


_MINIMAL_SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">'
    b'<rect width="10" height="10" fill="white"/>'
    b"</svg>"
)


@pytest.mark.skipif(not HAS_CAIROSVG, reason="cairosvg not available")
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

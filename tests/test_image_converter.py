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

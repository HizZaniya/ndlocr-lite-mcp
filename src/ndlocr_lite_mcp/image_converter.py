from pathlib import Path

_NATIVE_SUFFIXES = frozenset({".jpg", ".jpeg", ".png", ".tiff", ".tif", ".jp2", ".bmp"})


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
    import tempfile

    from PIL import Image

    img = Image.open(path)
    if img.mode not in {"RGB", "L"}:
        img = img.convert("RGB")
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.save(tmp.name, "PNG")
    return Path(tmp.name)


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


def _convert_svg(path: Path) -> Path:
    raise NotImplementedError


def _convert_pdf(path: Path) -> list[Path]:
    raise NotImplementedError

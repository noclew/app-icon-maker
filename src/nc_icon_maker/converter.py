from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps
from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer


ICON_SIZES = (16, 32, 64, 128, 256)
SUPPORTED_SUFFIXES = {".png", ".svg", ".webp"}


def output_path(source: Path, output_folder: Path) -> Path:
    return output_folder / f"{source.stem}.ico"


def convert_png(source: Path, destination: Path) -> None:
    """Create a square, transparent, multi-resolution ICO from a PNG."""
    with Image.open(source) as image:
        _write_icon(image.convert("RGBA"), destination, "PNG")


def convert_image(source: Path, destination: Path) -> None:
    suffix = source.suffix.lower()
    if suffix == ".png":
        convert_png(source, destination)
        return
    if suffix == ".webp":
        with Image.open(source, formats=["WEBP"]) as image:
            _write_icon(image.convert("RGBA"), destination, "WebP")
        return
    if suffix != ".svg":
        raise ValueError(f"Unsupported image format: {suffix}")

    renderer = QSvgRenderer()
    renderer.setAnimationEnabled(False)
    if not renderer.load(QByteArray(source.read_bytes())):
        raise ValueError("Could not read the SVG")
    bounds = renderer.viewBoxF()
    if bounds.isEmpty():
        raise ValueError("The SVG has no usable dimensions")
    scale = (max(ICON_SIZES) * 4) / max(bounds.width(), bounds.height())
    raster = QImage(
        max(1, round(bounds.width() * scale)),
        max(1, round(bounds.height() * scale)),
        QImage.Format.Format_RGBA8888,
    )
    raster.fill(Qt.GlobalColor.transparent)
    painter = QPainter(raster)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        renderer.render(painter)
    finally:
        painter.end()
    rgba = Image.frombytes("RGBA", (raster.width(), raster.height()), bytes(raster.constBits()))
    _write_icon(rgba, destination, "SVG")


def _write_icon(rgba: Image.Image, destination: Path, source_format: str) -> None:
    largest = max(ICON_SIZES)
    # Size the visible artwork, not transparent padding in the source canvas.
    alpha_bounds = rgba.getchannel("A").getbbox()
    if alpha_bounds is None:
        raise ValueError(f"The {source_format} is fully transparent")
    artwork = rgba.crop(alpha_bounds)
    contained = ImageOps.contain(artwork, (largest, largest), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (largest, largest), (0, 0, 0, 0))
    offset = ((largest - contained.width) // 2, (largest - contained.height) // 2)
    canvas.alpha_composite(contained, offset)
    destination.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(destination, format="ICO", sizes=[(size, size) for size in ICON_SIZES])

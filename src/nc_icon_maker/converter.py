from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps


ICON_SIZES = (16, 32, 64, 128, 256)


def output_path(source: Path, output_folder: Path) -> Path:
    return output_folder / f"{source.stem}.ico"


def convert_png(source: Path, destination: Path) -> None:
    """Create a square, transparent, multi-resolution ICO from a PNG."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    largest = max(ICON_SIZES)

    with Image.open(source) as image:
        rgba = image.convert("RGBA")
        # Size the visible artwork, not transparent padding in the source canvas.
        alpha_bounds = rgba.getchannel("A").getbbox()
        if alpha_bounds is None:
            raise ValueError("The PNG is fully transparent")
        artwork = rgba.crop(alpha_bounds)
        contained = ImageOps.contain(artwork, (largest, largest), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (largest, largest), (0, 0, 0, 0))
        offset = ((largest - contained.width) // 2, (largest - contained.height) // 2)
        canvas.alpha_composite(contained, offset)
        canvas.save(destination, format="ICO", sizes=[(size, size) for size in ICON_SIZES])

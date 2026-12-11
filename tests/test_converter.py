from pathlib import Path

from PIL import Image

from nc_icon_maker.converter import ICON_SIZES, convert_image, convert_png


def test_creates_all_requested_sizes(tmp_path: Path) -> None:
    source = tmp_path / "wide.png"
    destination = tmp_path / "wide.ico"
    Image.new("RGBA", (500, 200), (240, 80, 70, 255)).save(source)

    convert_png(source, destination)

    assert destination.exists()
    with Image.open(destination) as icon:
        available = {size[0] for size in icon.info["sizes"]}
        assert available == set(ICON_SIZES)
        assert icon.format == "ICO"


def test_converts_svg_with_viewbox_and_transparent_padding(tmp_path: Path) -> None:
    source = tmp_path / "wide.SVG"
    destination = tmp_path / "wide.ico"
    source.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
        '<rect x="10" y="30" width="80" height="40" fill="#ff0000"/></svg>',
        encoding="utf-8",
    )

    convert_image(source, destination)

    with Image.open(destination) as icon:
        assert icon.info["sizes"] == {(size, size) for size in ICON_SIZES}
        rgba = icon.convert("RGBA")
        assert rgba.getchannel("A").getbbox() == (0, 64, 256, 192)
        assert rgba.getpixel((128, 128)) == (255, 0, 0, 255)


def test_converts_webp_with_transparency(tmp_path: Path) -> None:
    source = tmp_path / "wide.WEBP"
    destination = tmp_path / "wide.ico"
    image = Image.new("RGBA", (100, 100))
    image.paste((255, 0, 0, 255), (10, 30, 90, 70))
    image.save(source, format="WEBP", lossless=True)

    convert_image(source, destination)

    with Image.open(destination) as icon:
        assert icon.info["sizes"] == {(size, size) for size in ICON_SIZES}
        rgba = icon.convert("RGBA")
        assert rgba.getchannel("A").getbbox() == (0, 64, 256, 192)
        assert rgba.getpixel((128, 128)) == (255, 0, 0, 255)


def test_converts_first_frame_of_animated_webp(tmp_path: Path) -> None:
    source = tmp_path / "animated.webp"
    destination = tmp_path / "animated.ico"
    first = Image.new("RGB", (32, 32), "red")
    second = Image.new("RGB", first.size, "blue")
    first.save(source, lossless=True, save_all=True, append_images=[second], duration=100)

    convert_image(source, destination)

    with Image.open(destination) as icon:
        assert icon.convert("RGBA").getpixel((128, 128)) == (255, 0, 0, 255)


def test_trims_transparent_padding_before_scaling(tmp_path: Path) -> None:
    source = tmp_path / "padded.png"
    destination = tmp_path / "padded.ico"
    padded = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    padded.paste((255, 0, 0, 255), (206, 206, 306, 306))
    padded.save(source)

    convert_png(source, destination)

    with Image.open(destination) as icon:
        largest = icon.copy().convert("RGBA")
    assert largest.getchannel("A").getbbox() == (0, 0, 256, 256)


def test_rejects_fully_transparent_png(tmp_path: Path) -> None:
    source = tmp_path / "empty.png"
    Image.new("RGBA", (64, 64), (0, 0, 0, 0)).save(source)

    try:
        convert_png(source, tmp_path / "empty.ico")
    except ValueError as error:
        assert str(error) == "The PNG is fully transparent"
    else:
        raise AssertionError("Expected a fully transparent PNG to be rejected")

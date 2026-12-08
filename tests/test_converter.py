from pathlib import Path

from PIL import Image

from nc_icon_maker.converter import ICON_SIZES, convert_png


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

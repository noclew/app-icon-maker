# Icon Maker

A small desktop utility that converts PNG, SVG, and WebP images into Windows `.ico` files. Each icon embeds 16, 32, 64, 128, and 256 pixel versions. Transparent margins are trimmed first, then non-square artwork is centered on a transparent square without stretching. Animated WebP files use the first frame.

## Run

```powershell
uv sync
uv run nc-icon-maker
```

Drag PNG, SVG, or WebP files into the window or add them from a folder, choose an output folder, then select **Run conversion**.
The app remembers the last source and output folders between sessions.

## Build a standalone Windows executable

From PowerShell on Windows:

```powershell
.\packaging\build-windows.ps1
```

Double-click `dist/onefile/Icon Maker.exe`. The executable bundles Python,
PySide6, and Pillow. The destination computer does not need uv or Python.

For a folder build that is easier to troubleshoot, run
`.\packaging\build-windows.ps1 -OneFolder`. Launch
`dist/onedir/Icon Maker/Icon Maker.exe` and keep that whole directory together.

## Test

```powershell
uv run pytest
```

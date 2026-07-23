# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

TextureLab is a Windows desktop GUI app (Python + CustomTkinter) for combining independent texture channel images (R, G, B, A) into a single RGB/RGBA texture map. Each output channel can be sourced from any channel of its input image, optionally inverted. There is no test suite, lint config, or CI.

## Commands

Environment and run (Windows batch scripts in repo root; shell here is Git Bash):

- `CreateVenv.bat` — one-time setup. Creates `.venv` and installs `requirements.txt`. Deliberately picks a standard (non-free-threaded) Python 3.11+ because Tk/Tkinter has no working support on the free-threaded interpreter. Use `CreateVenv.bat force` to wipe and recreate `.venv`.
- `Activate.bat` — activates `.venv` (persists in an open shell; opens an interactive shell on double-click).
- Run the app from an activated env: `python main.py`
- Install deps manually: `pip install -r requirements.txt`
- `build.bat` — builds a standalone `.exe` with PyInstaller via direct command-line args (no `.spec` file). It passes `--onefile --windowed`, `--collect-all` for `customtkinter`/`tkinterdnd2`/`psd_tools`/`imageio` (these ship data files/native libs that must be collected), and bundles `TextureLab/icons` via `--add-data` so the `__file__`-relative icon lookup still resolves inside the bundle.
- `Clean.bat` — removes `.venv`, `build/`, `dist/`, `*.spec`, and all `__pycache__`. Destructive; it deletes the virtualenv too.

There are no test or lint commands.

## Architecture

Three-layer structure (UI → core logic → persistence), each in its own package. All source lives under a top-level `TextureLab/` package (`TextureLab/core`, `TextureLab/ui`, `TextureLab/utils`, `TextureLab/icons`); the `main.py` entry point stays at the repo root and imports the package as `from TextureLab.ui.main_window import create_app`:

**`main.py`** is the only entry point. Before importing the GUI it does a lightweight dependency probe via `importlib.util.find_spec` (avoids loading heavy modules) for the five critical deps, shows a Tk error dialog on failure, then calls `create_app()` from `TextureLab/ui/main_window.py` and runs the mainloop.

**`TextureLab/core/image_processor.py`** — `ImageProcessor` is the pure-logic layer. All images are held internally as NumPy `float32` arrays normalized to `[0, 1]`, shaped `(H, W, C)`. Key design points:
- State is a `channel_configs` dict mapping output channel name (`R`/`G`/`B`/`A`) → `ChannelConfig(file_path, source_channel, inverted)`. `ChannelSource` and `OutputFormat` are `Enum`s; note `ChannelSource.GRAYSCALE` has value `"灰度"` (Chinese) and is matched against the UI dropdown string.
- `combine_channels()` is the core routine: for each output channel it loads the source image, calls `extract_channel()` to pull the requested sub-channel (or computes luminance for grayscale), resizes to the target resolution via OpenCV `INTER_LINEAR`, optionally applies `1.0 - data` inversion, then `np.stack`s the result. Missing channels default to zeros (R/G/B) or ones (A).
- Load dispatches by file extension: `.exr`→imageio, `.psd`→psd-tools, `.hdr`/`.tga`/`.tiff`→OpenCV, everything else→Pillow. Save dispatches by `OutputFormat`. OpenCV paths convert BGR(A)↔RGB(A).
- Two optional libraries are behind feature flags set at import time: `IMAGEIO_AVAILABLE` (EXR load/save) and `PSD_TOOLS_AVAILABLE` (PSD load; save falls back to TIFF). PSD output always saves as TIFF.
- Loaded images and computed `ImageInfo` are cached by file path in `_image_cache` / `_image_info_cache`; call `clear_cache()` when inputs may have changed on disk.

**`TextureLab/ui/main_window.py`** — the GUI. `MainWindow` multiply-inherits from `ctk.CTk` **and** `TkinterDnD.DnDWrapper`; the `TkinterDnD._require(self)` call in `__init__` must happen or drag-and-drop silently breaks. Composition is three custom frames: `CollapsibleChannelFrame` (one per channel, left panel — click header to expand/collapse, supports file drag-and-drop), `PreviewFrame` (right panel, zoom levels where `0` means fit-to-canvas), and `OutputSettingsFrame` (bottom — format/resolution/alpha/export). `create_app()` is the single factory used by `main.py`. Callbacks (`on_file_changed`, `on_settings_changed`) flow UI changes back into `ImageProcessor.set_channel_config()` and then trigger `_update_preview()`, which recomputes the combined image on every change.

**`TextureLab/utils/config_manager.py`** — `ConfigManager` persists JSON settings to `%APPDATA%\TextureLab\config.json` on Windows (`~/.config/TextureLab` elsewhere). It is a **global singleton** accessed via `get_config()`; `MainWindow`, the channel frames, and export flow all call this rather than passing an instance. Keys support dot notation (e.g. `get("channel_settings.R.source_channel")`). `set()` auto-saves by default.

## Conventions and gotchas

- The data contract between layers is the float32 `[0,1]` NumPy array — don't pass raw `uint8`/PIL images between `ImageProcessor` and the UI.
- UI strings are mixed English/Chinese (e.g. the grayscale option is `灰度`). The `ChannelSource` enum value must match what the UI dropdown emits, so keep them in sync.
- `Clean.bat` deletes `.venv` — running it forces a full `CreateVenv.bat` cycle.
- The README is partially aspirational relative to the code: it documents `core/batch_processor.py` and a batch-processing mode, but neither the file nor any batch UI exists in the implementation. Treat batch features as not-yet-built when reading the README. Likewise `ImageProcessor` supports EXR/JPEG/PSD output, but the `OutputSettingsFrame` dropdown only exposes PNG/TGA/TIFF/BMP.

<p align="center">
  <img src="assets/logo/logo.png" alt="Screenshot Plus logo" width="120">
</p>

<h1 align="center">Screenshot Plus</h1>

<p align="center">
  <b>Screenshots for Windows with an annotation editor, scrolling capture and a presentation mode.</b>
  Capture a region, mark it with shapes, arrows or text, then copy or save it.
  <i>It is free, open source and delivered as a single portable executable.</i>
</p>

<p align="center">
  <a href="README.md">Español</a> · <a href="README.en.md">English</a>
</p>

<p align="center">
  <a href="https://github.com/Cris223511/screenshot-plus/actions/workflows/ci.yml"><img src="https://github.com/Cris223511/screenshot-plus/actions/workflows/ci.yml/badge.svg" alt="continuous integration status"></a>
  <a href="https://github.com/Cris223511/screenshot-plus/releases/latest"><img src="https://img.shields.io/github/v/release/Cris223511/screenshot-plus?label=version&color=2f7df6" alt="latest version"></a>
  <a href="https://github.com/Cris223511/screenshot-plus/releases"><img src="https://img.shields.io/github/downloads/Cris223511/screenshot-plus/total?label=downloads&color=2f7df6" alt="downloads"></a>
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-2f7df6" alt="windows 10 and 11">
  <img src="https://img.shields.io/badge/Python-3.10+-2f7df6" alt="python 3.10 or later">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="MIT license"></a>
</p>

---

## Download

The latest version is available in the [releases](https://github.com/Cris223511/screenshot-plus/releases/latest) section. The `ScreenshotPlus.exe` file runs directly, with no installer, no user account and no paid features. The changes of each version are listed in the [changelog](CHANGELOG.md).

Windows SmartScreen may show the message "Windows protected your PC" the first time the file is run, because the executable has no code signing certificate. To open it, select **More info** and then **Run anyway**. The complete source code is in this repository for anyone who wants to review it.

<p align="center">
  <img src="assets/screenshots/editor.png" alt="annotation editor over a region capture" width="49%">
  <img src="assets/screenshots/pizarra.png" alt="presentation board with strokes and side panel" width="49%">
</p>

## Features

### Capture

- **Region (Alt + A).** The screen freezes and a rectangle is dragged over the desired area. A magnifier enlarges the pixels under the cursor and, while dragging, a thin cross spans the whole screen through the corner being moved. When released, the editor opens, and the selection can be moved or resized with its grip and handles. While resizing, a guide line crosses the whole screen through the edge being moved, which helps to measure and crop symmetrically.
- **Full screen (Alt + S) and active window (Alt + W).** They open the same editor with the area already selected.
- **Scrolling capture (Alt + D).** It joins into a single long image the content that does not fit on the screen, such as a web page or a document, while it is scrolled with the mouse wheel. It shows a live preview, tolerates font smoothing and cursor blinking, and discards repeated portions. The resulting image opens in an editor with zoom, hand and crop tools.
- **Native resolution.** Every capture is taken at the real resolution of the monitor, also with Windows scaling at 125% or 150%.
- **Panel kept out of the image.** The application windows are excluded from the capture at system level, so the panel does not appear in the image even when it is visible.

### Annotation editor

- **Shapes.** Rectangle, rounded rectangle, ellipse, triangle, diamond, pentagon, hexagon and star. It is the tool the editor opens with, and it allows drawing several shapes in a row. A second click on the button opens the bar with all the shapes.
- **Lines and arrows.** The end of each side is configured separately (none, arrow, filled arrow, dot, square or diamond) and there are five stroke styles.
- **Brush and text.** The brush draws freehand and with Shift the stroke comes out straight. Text supports every installed typeface, size, bold, italic, underline, strikethrough, spacing, rotation, background, shadow and outline.
- **Hiding information.** A brush leaves the painted area pixelated or blurred, with the chosen intensity and thickness. The eraser removes the annotations it touches.
- **Opacity and images.** Every element supports opacity, and images from the clipboard can be pasted with Ctrl + V.
- **Selection and live editing.** Each element can be selected again to move it, resize it or change its color, thickness and style. Shift selects several elements, and a rubber band takes all those it covers. Changes apply to the whole group and the bar shows only the common options.
- **Modifiers.** Shift straightens lines in 15 degree steps, keeps proportions and restricts movement to one axis. Alt makes the shape grow from its center and, when dragging an element, duplicates it.
- **Single letter shortcuts.** V select, S shapes, L line, F arrow, B brush, T text, P hide and E eraser.
- **History.** Undo with Ctrl + Z, redo with Ctrl + Y, delete with Del, copy with Ctrl + C and save with Ctrl + S.

### Presentation board

It is meant for classes and meetings. A side panel stays above the other windows and, when a tool is activated, it freezes the screen so it can be drawn on. When leaving, the screen returns to its normal state with no trace.

- **Tools.** Zoom with the wheel, select, hand, eraser, brush, line, arrow, shapes, text, hide, highlighter and a laser pointer with a configurable trail.
- **Properties panel.** Color, thickness, stroke styles, arrow ends, opacity and text options. With an element selected, changes apply live.
- **Built-in capture.** Ctrl + C copies the whole board, Ctrl + S saves it and Ctrl + A crops and saves only the chosen part.
- **Shortcuts with the panel minimized.** Each tool responds to Alt plus its letter from any window. They are disabled in front of a game or a full screen application.

### Application

- **Global shortcuts.** They respond with the application in the background, even over games and full screen browsers, and all of them can be customized.
- **Nine languages.** Spanish, English, Portuguese, French, German, Italian, Japanese, Chinese and Russian. The change is applied instantly.
- **Fourteen save formats.** PNG, JPG, JPEG, JFIF, WEBP, GIF, AVIF, BMP, TIFF, TIF, HEIC, HEIF, ICO and TGA, with adjustable quality in those that support it.
- **Appearance.** Light and dark themes, a panel that can stay on top and animated notifications.
- **Single instance and startup with Windows.** Running the file a second time brings the copy that is already open to the front. Startup with Windows leaves the application hidden in the system tray.
- **Built-in updates.** It checks the releases of this repository, downloads and installs the new version without leaving the application, and shows the version history.
- **Remembered folder.** The last save folder is kept between sessions.

<p align="center">
  <img src="assets/screenshots/panel.png" alt="Screenshot Plus main panel" width="70%">
</p>

## Default shortcuts

| Action | Shortcut |
| ------ | -------- |
| Capture region | Alt + A |
| Capture full screen | Alt + S |
| Capture current window | Alt + W |
| Scrolling capture | Alt + D |
| Presentation panel | Alt + Z |
| Show or hide the panel | Alt + Q |
| Copy or save in the editor | Ctrl + C or Ctrl + S |
| Undo or delete element | Ctrl + Z or Del |

Global shortcuts are changed in Options, under the Quick access tab.

## Local development

**Python 3.10** or later is required on Windows.

```
git clone https://github.com/Cris223511/screenshot-plus.git
cd screenshot-plus
pip install -r requirements-dev.txt
python main.py
```

| Command | What it does |
| ------- | ------------ |
| `python main.py` | Starts the application. |
| `python -m pytest` | Runs the automated tests, which run without a screen. |
| `python -m ruff check .` | Checks the code with ruff. |
| `scripts\build.bat` | Builds `dist\ScreenshotPlus.exe`. |
| `python scripts/generar_capturas.py` | Regenerates the images of this README. |

The build script installs PyInstaller if needed, converts the logo to the Windows icon format and leaves the executable in the `dist` folder.

## Settings and data

- **Preferences.** They are stored in `%APPDATA%\ScreenshotPlus\settings.json`.
- **Captures.** They go by default to the `Screenshot Plus` subfolder of the user's Pictures folder, which is requested from Windows and works in any system language.
- **Tool options.** Color, thickness and pixelation intensity are not stored and restart in every session.

## Privacy

- The application does not collect data or use user accounts.
- It connects to the internet only when the user asks to check for updates, install a new version or view the version history. In those cases it queries the public GitHub API.
- Captures stay on the computer and are saved only where the user indicates.

## Technologies

| Component | Tool | Use |
| --------- | ---- | --- |
| Interface | [PySide6](https://doc.qt.io/qtforpython-6/) (Qt) | Windows, overlays, animations, themes and tray |
| Capture | [mss](https://github.com/BoboTiG/python-mss) | Screen reading at native resolution, with several monitors |
| Imaging | [Pillow](https://python-pillow.org/) | Joining the long capture, export and icon creation |
| Global shortcuts | [pynput](https://github.com/moses-palmer/pynput) | Keys that respond with the application in the background |
| Windows | [pywin32](https://github.com/mhammond/pywin32) and ctypes | Active window, registry and capture exclusion |
| Packaging | [PyInstaller](https://pyinstaller.org/) | Single portable executable |
| Quality | [pytest](https://pytest.org/) and [ruff](https://docs.astral.sh/ruff/) | Tests without a screen and code checks |

The live zoom of the board is possible because the application windows are excluded from the capture with `WDA_EXCLUDEFROMCAPTURE`. Thanks to that, the screen can be photographed about 25 times per second without the application capturing itself.

## Structure

| Folder | Content |
| ------ | ------- |
| `main.py` | Entry point and single instance control. |
| `src/config/` | Preferences, paths and shortcuts. |
| `src/core/` | Capture, scrolling capture stitching, clipboard and saving. |
| `src/ui/overlays/` | Region editor with its shared annotation engine, toolbar, annotation model and presentation mode. |
| `src/ui/` | Main window, window editor, dialogs, widgets and themes. |
| `src/i18n/` | Translator and the nine languages in JSON. |
| `src/utils/` | Global shortcuts, single instance, startup with Windows and updates. |
| `tests/` | Tests of the editor, the board and the annotation geometry. |
| `scripts/` | Executable build and generation of the README images. |
| `docs/` | User manual, which is also shown inside the application. |

## Contributing

Bugs and proposals are received in the [issues](https://github.com/Cris223511/screenshot-plus/issues). To contribute code, a *pull request* can be opened. Before sending it, run `python -m pytest` and `python -m ruff check .`.

## License

**MIT** © [Cris223511](https://github.com/Cris223511). The full text is in the [LICENSE](LICENSE) file.

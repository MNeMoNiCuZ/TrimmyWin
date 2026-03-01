# TrimmyWin

A Windows system tray utility that automatically cleans up clipboard text. Designed for developers who copy shell commands, file paths, and URLs from terminals, documentation, or chat — and paste them without formatting artifacts.

Original macOS project by [steipete/Trimmy](https://github.com/steipete/Trimmy).

## Features

- **Auto-trim clipboard** — Monitors your clipboard and automatically flattens multi-line shell commands into single lines, removing backslash continuations, broken paths, and indented arguments
- **Box-drawing character removal** — Strips terminal UI characters (e.g. `│`, `┃`) that sneak into copied text
- **Shell prompt stripping** — Removes leading `$` or `#` prompt characters
- **URL repair** — Reassembles URLs that were broken across multiple lines
- **Path quoting** — Wraps bare file paths containing spaces in double quotes
- **Aggressiveness levels** — Low, Normal, or High detection sensitivity via the tray menu
- **Hotkeys**
  - `Ctrl+Shift+V` — Paste with forced maximum trimming
  - `Ctrl+Alt+V` — Paste original (bypass trimming)
- **Log to file** — Optional file logging (`TrimmyWin.log` next to the executable)
- **Launch at startup** — Register with Windows startup via the tray menu

## Installation

### From source

Requires Python 3.11+ and the [Python Launcher for Windows](https://docs.python.org/3/using/windows.html#python-launcher-for-windows) (`py`).

1. Clone the repository
2. Run `venv_create.bat` — this will guide you through creating a virtual environment and installing dependencies from `requirements.txt`
3. Run `launch_app_venv.bat` to start the app

### Compiled executable

1. Follow the source installation steps above
2. Run `compile.bat` to build a standalone `.exe`
3. The executable will be at `dist/TrimmyWin.exe` — no Python installation required to run it

## Usage

TrimmyWin runs in the system tray. Right-click the scissors icon to access settings:

- Toggle auto-trim on/off
- Set aggressiveness level
- Toggle blank line preservation
- Toggle box-drawing character removal
- Enable file logging
- Enable launch at startup
- Quit

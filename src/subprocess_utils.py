"""Subprocess utilities for TrimmyWin.

Provides helpers to suppress console windows when running subprocesses
from a compiled PyInstaller exe on Windows.
"""

import platform
import subprocess


def no_window_kwargs() -> dict:
    """
    Return subprocess kwargs that suppress console window creation on Windows.

    On non-Windows platforms, returns an empty dict (no-op).
    Apply with: subprocess.run(cmd, **no_window_kwargs())
    """
    if platform.system() != "Windows":
        return {}

    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = 0  # SW_HIDE

    return {
        "startupinfo": startupinfo,
        "creationflags": subprocess.CREATE_NO_WINDOW,
    }

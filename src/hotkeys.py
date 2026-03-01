"""Global hotkey registration for TrimmyWin."""

import threading
import time

import keyboard
import pyperclip


class HotkeyManager:
    """Manages global hotkeys for paste operations."""

    def __init__(self, clipboard_monitor):
        self._monitor = clipboard_monitor
        self._registered = False

    def register(self) -> None:
        """Register global hotkeys."""
        if self._registered:
            return
        try:
            keyboard.add_hotkey(
                "ctrl+shift+v",
                self._paste_trimmed,
                suppress=True,
            )
            keyboard.add_hotkey(
                "ctrl+alt+v",
                self._paste_original,
                suppress=True,
            )
            self._registered = True
        except Exception:
            pass

    def unregister(self) -> None:
        """Unregister all global hotkeys."""
        if not self._registered:
            return
        try:
            keyboard.remove_hotkey("ctrl+shift+v")
            keyboard.remove_hotkey("ctrl+alt+v")
        except Exception:
            pass
        self._registered = False

    def _paste_trimmed(self) -> None:
        """Paste clipboard content with forced maximum trimming."""
        try:
            text = pyperclip.paste()
            if not text:
                return
            trimmed = self._monitor.force_trim(text)
            pyperclip.copy(trimmed)
            time.sleep(0.05)
            keyboard.send("ctrl+v")
        except Exception:
            pass

    def _paste_original(self) -> None:
        """Paste clipboard content without any trimming."""
        try:
            keyboard.send("ctrl+v")
        except Exception:
            pass

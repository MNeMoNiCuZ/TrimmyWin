"""Clipboard monitoring for TrimmyWin."""

import hashlib
import threading
import time

import pyperclip

from src.text_cleaner import transform
from src.config import TrimConfig
from src.logger import get_logger

MAX_AUTO_TRIM_LINES = 10
POLL_INTERVAL_MS = 200


class ClipboardMonitor:
    """Monitors clipboard for text changes and applies transformations."""

    def __init__(self, config: TrimConfig):
        self._config = config
        self._log = get_logger()
        self._last_hash = ""
        self._running = False
        self._thread = None
        self._last_action = ""
        self._on_action_callback = None

    @property
    def config(self) -> TrimConfig:
        return self._config

    @config.setter
    def config(self, value: TrimConfig) -> None:
        self._config = value

    @property
    def last_action(self) -> str:
        return self._last_action

    def set_action_callback(self, callback) -> None:
        """Set a callback to be invoked when an action is performed."""
        self._on_action_callback = callback

    def start(self) -> None:
        """Start monitoring the clipboard in a background thread."""
        if self._running:
            return
        self._running = True
        self._last_hash = self._get_clipboard_hash()
        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop monitoring the clipboard."""
        self._running = False

    def _get_clipboard_hash(self) -> str:
        """Get a hash of the current clipboard content."""
        try:
            text = pyperclip.paste()
            return hashlib.md5(text.encode("utf-8", errors="replace")).hexdigest()
        except Exception:
            return ""

    def _poll_loop(self) -> None:
        """Main polling loop running in a background thread."""
        while self._running:
            try:
                self._check_clipboard()
            except Exception:
                pass
            time.sleep(POLL_INTERVAL_MS / 1000.0)

    def _check_clipboard(self) -> None:
        """Check clipboard for changes and apply transformation if needed."""
        if not self._config.enabled:
            return

        try:
            text = pyperclip.paste()
        except Exception:
            return

        current_hash = hashlib.md5(
            text.encode("utf-8", errors="replace")
        ).hexdigest()

        if current_hash == self._last_hash:
            return

        self._last_hash = current_hash

        if not text or not text.strip():
            return

        line_count = len([l for l in text.split("\n") if l.strip()])
        if line_count > MAX_AUTO_TRIM_LINES:
            self._last_action = f"Skipped ({line_count} lines)"
            self._log.debug("Skipped clipboard text (%d lines exceeds limit)", line_count)
            self._notify_action()
            return

        transformed = transform(text, self._config)
        if transformed is not None and transformed != text:
            try:
                pyperclip.copy(transformed)
                self._last_hash = hashlib.md5(
                    transformed.encode("utf-8", errors="replace")
                ).hexdigest()
                self._last_action = "Trimmed"
                self._log.debug("Trimmed clipboard text (%d lines)", line_count)
                self._notify_action()
            except Exception:
                self._log.exception("Failed to write trimmed text to clipboard")

    def _notify_action(self) -> None:
        """Notify the action callback if set."""
        if self._on_action_callback:
            try:
                self._on_action_callback(self._last_action)
            except Exception:
                pass

    def force_trim(self, text: str) -> str:
        """
        Force-trim text at maximum aggressiveness.

        Used by the Paste Trimmed hotkey.
        """
        from src.config import TrimConfig
        force_config = TrimConfig(
            enabled=True,
            aggressiveness="high",
            preserve_blank_lines=self._config.preserve_blank_lines,
            remove_box_drawing=self._config.remove_box_drawing,
        )
        result = transform(text, force_config)
        return result if result is not None else text

"""Main application module for TrimmyWin."""

import sys
import os
import winreg

import pystray
from pystray import MenuItem as Item, Menu

from src.config import TrimConfig, Aggressiveness, load_config, save_config
from src.clipboard_monitor import ClipboardMonitor
from src.hotkeys import HotkeyManager
from src.tray_icon import create_scissors_icon
from src.logger import setup_logging, get_logger


STARTUP_REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "TrimmyWin"


class TrimmyApp:
    """Main application class managing tray icon and clipboard monitor."""

    def __init__(self):
        self._config = load_config()
        self._logger = setup_logging(enable_file_logging=self._config.log_to_file)
        self._logger.info("TrimmyWin starting up")
        self._monitor = ClipboardMonitor(self._config)
        self._hotkeys = HotkeyManager(self._monitor)
        self._icon = None
        self._status_text = "Ready"

    def _on_action(self, action: str) -> None:
        """Callback when clipboard monitor performs an action."""
        self._status_text = action
        if self._icon:
            self._icon.title = f"TrimmyWin - {action}"

    def _toggle_enabled(self, icon, item) -> None:
        """Toggle auto-trim on/off."""
        self._config.enabled = not self._config.enabled
        save_config(self._config)
        self._monitor.config = self._config
        status = "Enabled" if self._config.enabled else "Disabled"
        icon.title = f"TrimmyWin - {status}"

    def _set_aggressiveness(self, level: Aggressiveness):
        """Return a callback that sets aggressiveness to the given level."""
        def callback(icon, item):
            self._config.aggressiveness_enum = level
            save_config(self._config)
            self._monitor.config = self._config
        return callback

    def _is_aggressiveness(self, level: Aggressiveness):
        """Return a check function for aggressiveness radio items."""
        def check(item) -> bool:
            return self._config.aggressiveness_enum == level
        return check

    def _toggle_blank_lines(self, icon, item) -> None:
        """Toggle preserve blank lines setting."""
        self._config.preserve_blank_lines = not self._config.preserve_blank_lines
        save_config(self._config)
        self._monitor.config = self._config

    def _toggle_box_drawing(self, icon, item) -> None:
        """Toggle remove box-drawing characters setting."""
        self._config.remove_box_drawing = not self._config.remove_box_drawing
        save_config(self._config)
        self._monitor.config = self._config

    def _toggle_log_to_file(self, icon, item) -> None:
        """Toggle file logging. Takes effect on next restart."""
        self._config.log_to_file = not self._config.log_to_file
        save_config(self._config)
        self._logger = setup_logging(enable_file_logging=self._config.log_to_file)
        self._logger.info(
            "File logging %s", "enabled" if self._config.log_to_file else "disabled"
        )

    def _toggle_startup(self, icon, item) -> None:
        """Toggle launch at Windows startup."""
        self._config.launch_at_startup = not self._config.launch_at_startup
        save_config(self._config)
        self._set_windows_startup(self._config.launch_at_startup)

    def _set_windows_startup(self, enable: bool) -> None:
        """Add or remove the app from Windows startup registry."""
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                STARTUP_REG_KEY,
                0,
                winreg.KEY_SET_VALUE,
            )
            if enable:
                app_path = os.path.abspath(sys.argv[0])
                python_path = sys.executable
                winreg.SetValueEx(
                    key, APP_NAME, 0, winreg.REG_SZ,
                    f'"{python_path}" "{app_path}"',
                )
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
            winreg.CloseKey(key)
        except OSError:
            pass

    def _quit(self, icon, item) -> None:
        """Quit the application."""
        self._logger.info("TrimmyWin shutting down")
        self._hotkeys.unregister()
        self._monitor.stop()
        icon.stop()

    def _build_menu(self) -> Menu:
        """Build the system tray context menu."""
        return Menu(
            Item(
                "Auto-Trim Enabled",
                self._toggle_enabled,
                checked=lambda item: self._config.enabled,
            ),
            Menu.SEPARATOR,
            Item(
                "Aggressiveness",
                Menu(
                    Item(
                        "Low",
                        self._set_aggressiveness(Aggressiveness.LOW),
                        checked=self._is_aggressiveness(Aggressiveness.LOW),
                        radio=True,
                    ),
                    Item(
                        "Normal",
                        self._set_aggressiveness(Aggressiveness.NORMAL),
                        checked=self._is_aggressiveness(Aggressiveness.NORMAL),
                        radio=True,
                    ),
                    Item(
                        "High",
                        self._set_aggressiveness(Aggressiveness.HIGH),
                        checked=self._is_aggressiveness(Aggressiveness.HIGH),
                        radio=True,
                    ),
                ),
            ),
            Menu.SEPARATOR,
            Item(
                "Keep Blank Lines",
                self._toggle_blank_lines,
                checked=lambda item: self._config.preserve_blank_lines,
            ),
            Item(
                "Remove Box-Drawing Chars",
                self._toggle_box_drawing,
                checked=lambda item: self._config.remove_box_drawing,
            ),
            Menu.SEPARATOR,
            Item(
                "Paste Trimmed (Ctrl+Shift+V)",
                lambda icon, item: None,
                enabled=False,
            ),
            Item(
                "Paste Original (Ctrl+Alt+V)",
                lambda icon, item: None,
                enabled=False,
            ),
            Menu.SEPARATOR,
            Item(
                "Log to File",
                self._toggle_log_to_file,
                checked=lambda item: self._config.log_to_file,
            ),
            Item(
                "Launch at Startup",
                self._toggle_startup,
                checked=lambda item: self._config.launch_at_startup,
            ),
            Item("Quit", self._quit),
        )

    def run(self) -> None:
        """Start the application."""
        self._monitor.set_action_callback(self._on_action)
        self._monitor.start()
        self._hotkeys.register()

        icon = pystray.Icon(
            APP_NAME,
            create_scissors_icon(),
            "TrimmyWin",
            menu=self._build_menu(),
        )
        self._icon = icon
        icon.run()


def run_app() -> None:
    """Entry point for the application."""
    app = TrimmyApp()
    app.run()

"""
FakePaste - Global Hotkey Manager.

pynput can listen globally on Windows and X11. Wayland intentionally does not
expose unrestricted global key listeners to ordinary desktop applications.
"""

import threading
from typing import Callable, Optional

from utils.keyboard_backend import is_wayland_session


class HotkeyManager:
    """Manages the global emergency-stop hotkey where the desktop allows it."""

    def __init__(self):
        self._listener = None
        self._keyboard = None
        self._callbacks = {}
        self._running = False
        self.error: Optional[str] = None

    @property
    def active(self) -> bool:
        return self._running

    def register(self, key_name: str, callback: Callable):
        """Register a key callback, e.g. 'esc' or 'f1'."""
        self._callbacks[key_name.lower()] = callback

    def unregister(self, key_name: str):
        """Unregister a hotkey callback."""
        self._callbacks.pop(key_name.lower(), None)

    def start(self) -> bool:
        """Start the global listener; return False when the desktop disallows it."""
        if self._running:
            return True

        if is_wayland_session():
            self.error = (
                "Global hotkeys are restricted by Wayland. Use FakePaste's "
                "Stop button to stop typing."
            )
            return False

        try:
            from pynput import keyboard
            self._keyboard = keyboard
            self._listener = keyboard.Listener(on_press=self._on_press)
            self._listener.daemon = True
            self._listener.start()
            self._running = True
            self.error = None
            return True
        except Exception as exc:
            self._listener = None
            self._keyboard = None
            self._running = False
            self.error = f"Could not start global hotkey listener: {exc}"
            return False

    def stop(self):
        """Stop listening for global hotkeys."""
        self._running = False
        if self._listener:
            self._listener.stop()
            self._listener = None

    def _on_press(self, key):
        """Handle key press events."""
        try:
            if isinstance(key, self._keyboard.Key):
                key_name = key.name.lower()
            else:
                key_name = key.char.lower() if key.char else None

            if key_name and key_name in self._callbacks:
                callback = self._callbacks[key_name]
                threading.Thread(target=callback, daemon=True).start()
        except (AttributeError, TypeError):
            pass

    def __del__(self):
        self.stop()

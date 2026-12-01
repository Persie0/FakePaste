"""
Platform-specific keyboard injection for FakePaste.

Wayland deliberately prevents normal desktop applications from injecting
global keyboard events. On Wayland, FakePaste uses ydotool (uinput).
Windows and X11 continue to use pynput.
"""

import os
import shutil
import subprocess
import sys


class KeyboardBackendError(RuntimeError):
    """Raised when keyboard input cannot be initialized or sent."""


def is_wayland_session() -> bool:
    """Return whether this process is running inside a Wayland session."""
    return (
        sys.platform == "linux"
        and (
            os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"
            or bool(os.environ.get("WAYLAND_DISPLAY"))
        )
    )


class PynputKeyboardBackend:
    """Keyboard backend for Windows and X11 sessions."""

    name = "pynput"

    def __init__(self):
        try:
            from pynput.keyboard import Controller, Key
            self._controller = Controller()
            self._key = Key
        except Exception as exc:
            raise KeyboardBackendError(
                f"Could not initialize pynput keyboard input: {exc}"
            ) from exc

    def check_ready(self):
        # Creating the controller validates the underlying pynput backend.
        return None

    def type_char(self, char: str):
        if char == "\n":
            self._controller.press(self._key.enter)
            self._controller.release(self._key.enter)
        elif char == "\t":
            self._controller.press(self._key.tab)
            self._controller.release(self._key.tab)
        else:
            self._controller.type(char)

    def press_backspace(self):
        self._controller.press(self._key.backspace)
        self._controller.release(self._key.backspace)


class YdotoolKeyboardBackend:
    """Keyboard backend for Linux Wayland sessions."""

    name = "ydotool"

    # Linux input-event key codes.
    KEY_ENTER = "28"
    KEY_TAB = "15"
    KEY_BACKSPACE = "14"

    def __init__(self):
        # Defer missing-tool errors until Start is pressed so the UI can open.
        self._executable = shutil.which("ydotool")

    def _run(self, *args):
        if not self._executable:
            raise KeyboardBackendError(
                "Wayland keyboard input requires ydotool. Install it with "
                "'sudo pacman -S ydotool' and enable its user service."
            )

        try:
            result = subprocess.run(
                [self._executable, *args],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                timeout=5,
            )
        except subprocess.TimeoutExpired as exc:
            raise KeyboardBackendError(
                "ydotool did not respond. Check that ydotool.service is running."
            ) from exc
        except subprocess.CalledProcessError as exc:
            details = (exc.stderr or "").strip()
            hint = (
                " Check that 'systemctl --user status ydotool.service' is "
                "healthy and that your user can access /dev/uinput."
            )
            raise KeyboardBackendError(
                f"ydotool failed{': ' + details if details else '.'}{hint}"
            ) from exc
        except OSError as exc:
            raise KeyboardBackendError(f"Could not run ydotool: {exc}") from exc
        return result

    def check_ready(self):
        # Key code 0 is KEY_RESERVED and does not produce a visible key press.
        # This verifies that the client can reach the daemon before countdown.
        self._run("key", "0:0")

    def type_char(self, char: str):
        if char == "\n":
            self._run("key", f"{self.KEY_ENTER}:1", f"{self.KEY_ENTER}:0")
        elif char == "\t":
            self._run("key", f"{self.KEY_TAB}:1", f"{self.KEY_TAB}:0")
        else:
            # '--' prevents characters such as '-' from being parsed as options.
            self._run("type", "--key-delay", "0", "--", char)

    def press_backspace(self):
        self._run("key", f"{self.KEY_BACKSPACE}:1", f"{self.KEY_BACKSPACE}:0")


def create_keyboard_backend():
    """Choose the backend without importing pynput on Wayland."""
    if is_wayland_session():
        return YdotoolKeyboardBackend()

    if sys.platform in ("win32", "linux"):
        return PynputKeyboardBackend()

    raise KeyboardBackendError(
        f"Keyboard input is not supported on platform: {sys.platform}"
    )

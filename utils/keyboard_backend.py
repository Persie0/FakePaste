"""
Platform-specific keyboard injection for FakePaste.

Wayland deliberately prevents normal desktop applications from injecting
global keyboard events. On Wayland, FakePaste uses dotool's uinput backend.
Windows and X11 continue to use pynput.
"""

import configparser
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path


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


def _detect_xkb_layout():
    """Find a likely XKB layout, preferring explicit user configuration."""
    layout = os.environ.get("DOTOOL_XKB_LAYOUT")
    variant = os.environ.get("DOTOOL_XKB_VARIANT", "")

    if layout:
        return layout.split(",")[0].strip(), variant.split(",")[0].strip()

    # KDE stores its configured layouts in this file. For multiple layouts,
    # use the first configured layout; users can override it with the env var.
    kxkbrc = Path.home() / ".config" / "kxkbrc"
    if kxkbrc.is_file():
        parser = configparser.ConfigParser(interpolation=None)
        try:
            parser.read(kxkbrc, encoding="utf-8")
            if parser.has_section("Layout"):
                layouts = parser.get("Layout", "LayoutList", fallback="").split(",")
                variants = parser.get("Layout", "VariantList", fallback="").split(",")
                if layouts and layouts[0].strip():
                    detected_variant = variants[0].strip() if variants else ""
                    return layouts[0].strip(), detected_variant
        except (OSError, configparser.Error):
            pass

    # Fallback to the system keyboard configuration.
    try:
        result = subprocess.run(
            ["localectl", "status"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        match = re.search(r"^\s*X11 Layout:\s*(\S+)", result.stdout, re.MULTILINE)
        if match:
            layouts = match.group(1).split(",")
            return layouts[0].strip(), ""
    except (OSError, subprocess.TimeoutExpired):
        pass

    # dotool's default keymap is US. This is only a fallback if the system's
    # keyboard layout could not be discovered.
    return "us", ""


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

    def close(self):
        return None


class DotoolKeyboardBackend:
    """Layout-aware keyboard backend for Linux Wayland sessions."""

    name = "dotool"

    def __init__(self):
        self._executable = shutil.which("dotool")
        self._process = None
        self._layout, self._variant = _detect_xkb_layout()

        # Defer dependency errors until Start is pressed so the UI can open.

    def _process_error(self) -> str:
        if not self._process:
            return "dotool is not running."
        try:
            details = self._process.stderr.read().strip() if self._process.stderr else ""
        except OSError:
            details = ""
        return details or f"dotool exited with code {self._process.returncode}."

    def check_ready(self):
        """Start one persistent dotool process and validate that it stays alive."""
        if not self._executable:
            raise KeyboardBackendError(
                "Wayland keyboard input requires dotool. On CachyOS, install "
                "it from the AUR (for example: 'paru -S dotool'). Then ensure "
                "your user can access /dev/uinput."
            )
        if self._process and self._process.poll() is None:
            return

        env = os.environ.copy()
        env["DOTOOL_XKB_LAYOUT"] = self._layout
        if self._variant:
            env["DOTOOL_XKB_VARIANT"] = self._variant

        try:
            self._process = subprocess.Popen(
                [self._executable],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                bufsize=1,
                env=env,
            )
            # dotool needs a moment to create its virtual input device.
            time.sleep(0.25)
            if self._process.poll() is not None:
                raise KeyboardBackendError(
                    f"dotool could not initialize keyboard input: {self._process_error()} "
                    "Check /dev/uinput permissions and your input-group membership."
                )
        except OSError as exc:
            raise KeyboardBackendError(f"Could not start dotool: {exc}") from exc

    def _send(self, command: str):
        self.check_ready()
        try:
            self._process.stdin.write(command + "\n")
            self._process.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            raise KeyboardBackendError(
                f"dotool stopped while typing: {self._process_error()}"
            ) from exc

        if self._process.poll() is not None:
            raise KeyboardBackendError(
                f"dotool stopped while typing: {self._process_error()}"
            )

    def type_char(self, char: str):
        if char == "\n":
            self._send("key enter")
        elif char == "\t":
            self._send("key tab")
        elif char == " ":
            self._send("key space")
        else:
            # dotool resolves text through XKB, including non-US layouts.
            self._send("type " + char)

    def press_backspace(self):
        self._send("key backspace")

    def close(self):
        if not self._process:
            return
        try:
            if self._process.stdin:
                self._process.stdin.close()
            self._process.wait(timeout=1)
        except (OSError, subprocess.TimeoutExpired):
            self._process.terminate()
            try:
                self._process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                self._process.kill()
        finally:
            self._process = None


def create_keyboard_backend():
    """Choose the backend without importing pynput on Wayland."""
    if is_wayland_session():
        return DotoolKeyboardBackend()

    if sys.platform in ("win32", "linux"):
        return PynputKeyboardBackend()

    raise KeyboardBackendError(
        f"Keyboard input is not supported on platform: {sys.platform}"
    )

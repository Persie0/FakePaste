# FakePaste 🎹

**Realistic human-like typing simulator for Windows and Linux**

FakePaste simulates natural, human-like typing into any application. Paste your text, press Start, switch to any window, and watch it type as if a real person were at the keyboard — complete with realistic speed variations, hesitations, and even occasional typos with corrections.

---

## ✨ Features

### Core
- 📝 Large multiline text input
- ▶️ Start / Pause / Resume / Stop controls
- ⏱ Configurable countdown (1-30 seconds) before typing begins
- 📊 Real-time progress bar with percentage
- 🔢 Live characters typed / remaining counter
- ⌛ Predicted completion time (ETA)
- ⚡ Global ESC hotkey on Windows/X11; in-app Stop button on Wayland

### Human-like Simulation
- 🎚 Adjustable typing speed (10-200 WPM)
- 🎲 Random speed variation per keystroke
- ⏳ Thinking delays between words
- 📌 Longer pauses after punctuation (. , ? ! : ;)
- 🔤 Realistic typo mode — makes small mistakes, backspaces, retypes correctly
- 💭 Random hesitation moments
- ¶ Paragraph break pauses

### Controls & Customization
- 🏷 Speed presets: Slow / Normal / Fast / Blazing / Custom
- 🎯 Accuracy slider (85%–100%)
- ⏩ Global delay multiplier
- 🔁 Repeat/loop mode
- 📐 Preserve or ignore line breaks
- 💾 Save/load custom presets

### Analytics
- 📈 Average WPM
- 🎯 Effective accuracy
- 🔢 Total keystrokes, typos, corrections
- ⏱ Session duration and pause time

### UI/UX
- 🌙 Premium dark mode interface
- 📋 Settings auto-saved on close
- ⚠️ Pre-start reminder to place cursor
- 🖥 Windows 10/11 and Linux (X11/Wayland)

### Platform support
- **Windows:** `pynput` keyboard input and global ESC hotkey.
- **Linux X11:** `pynput` keyboard input and global ESC hotkey.
- **Linux Wayland:** `dotool` keyboard input with XKB layout support. Wayland does not allow ordinary apps to listen for unrestricted global hotkeys, so use the Stop button in FakePaste.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+ (for running from source)
- Windows 10/11 or Linux
- On Linux Wayland: `dotool` and user access to `/dev/uinput` (see below)

### Install from Source

```bash
# Clone the project
git clone https://github.com/Persie0/FakePaste.git
cd FakePaste

# Create and activate a virtual environment
python -m venv .venv

# Linux:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1

# Install Python dependencies
python -m pip install -r requirements.txt

# Run
python main.py
```

### Linux Wayland setup (CachyOS / Arch Linux)

Wayland blocks the keyboard injection method used by `pynput`. FakePaste uses `dotool` on Wayland because it supports XKB keyboard layouts:

```bash
# Install dotool from the AUR (using paru or yay)
paru -S dotool

# Give dotool access to the virtual-input device without running FakePaste as root
sudo groupadd -f uinput
sudo usermod -aG uinput "$USER"
echo 'KERNEL=="uinput", GROUP="uinput", MODE="0660", OPTIONS+="static_node=uinput"' | sudo tee /etc/udev/rules.d/80-uinput.rules
sudo udevadm control --reload-rules
sudo modprobe uinput
sudo udevadm trigger /dev/uinput
```

Log out and back in after adding your user to the `uinput` group. Then verify that dotool works by focusing a text field and running:

```bash
echo 'type FakePaste test' | dotool
```

FakePaste reads the first configured KDE keyboard layout from `~/.config/kxkbrc`, or falls back to `localectl`. If it detects the wrong layout, set it explicitly before launching the app. For an Austrian layout, for example:

```bash
DOTOOL_XKB_LAYOUT=at python main.py
```

Do not run FakePaste with `sudo`.

### Run the Standalone EXE

Just download `FakePaste.exe` from the releases and double-click to run. No installation required (portable mode).

Or use the installer (`FakePaste_Setup.exe`) for an installed experience with a desktop shortcut.

---

## 📖 Usage

1. **Open FakePaste**
2. **Paste your text** in the large text box
3. **Adjust settings** — pick a speed preset or customize WPM, accuracy, delays
4. **Click "▶ Start Typing"**
5. **A confirmation dialog appears** — click OK
6. **Countdown begins** — quickly switch to your target application and place your cursor
7. **Watch it type!** — the text types character by character with human-like behavior
8. **Stop typing:** press ESC on Windows/X11, or use FakePaste's Stop button on Wayland

### Speed Presets

| Preset | WPM | Description |
|--------|-----|-------------|
| Slow | ~25 | Hunt-and-peck style |
| Normal | ~55 | Average typist |
| Fast | ~90 | Experienced typist |
| Blazing | ~130 | Professional speed |
| Custom | — | Your own settings |

---

## 🔧 Build from Source

### Build Standalone EXE

```bash
pip install pyinstaller
python build.py
```

The executable will be created at `dist/FakePaste.exe`.

### Build Installer

1. Install [Inno Setup](https://jrsoftware.org/isinfo.php)
2. Build the EXE first (see above)
3. Open `installer.iss` in Inno Setup Compiler
4. Click Build → Compile
5. Installer will be created in `installer_output/`

---

## 📁 Project Structure

```
FakePaste/
├── main.py              # Application entry point
├── core/
│   ├── typer.py         # Typing simulation engine
│   └── presets.py       # Speed preset definitions
├── ui/
│   ├── main_window.py   # Main window and all UI
│   └── styles.py        # Dark mode stylesheet
├── utils/
│   ├── settings.py      # Settings persistence
│   ├── hotkeys.py       # Global hotkey manager
│   └── keyboard_backend.py # Platform keyboard input
├── build.py             # PyInstaller build script
├── installer.iss        # Inno Setup installer script
├── requirements.txt     # Python dependencies
└── README.md            # This file
```

---

## ⚠️ Important Notes

- **ESC Key**: On Windows and X11, ESC globally stops typing. On Wayland, use FakePaste's Stop button because global key listening is restricted.
- **Target App**: Make sure to click on the target application and place your cursor **during the countdown**.
- **Permissions**: Windows and X11 typing do not normally require admin rights. On Linux Wayland, `dotool` needs access to `/dev/uinput`; configure a dedicated `uinput` group instead of running FakePaste as root. Some protected applications may still block synthetic input.
- **Unicode**: Supports Unicode characters and emojis (dependent on the target application's support).

---

## 🛠 Tech Stack

- **Python 3.10+**
- **PyQt6** — Modern Qt-based GUI framework
- **pynput** — Keyboard simulation on Windows and X11
- **dotool** — Layout-aware keyboard simulation on Linux Wayland
- **PyInstaller** — Standalone executable packaging
- **Inno Setup** — Windows installer creation

---

## 📜 License

MIT License — free for personal and commercial use.

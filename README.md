# Calc

A lightweight, keyboard-first desktop calculator built with Python and GTK4 (`PyGObject`), designed for Arch Linux + Hyprland (also works on GNOME and KDE).

![Calc Screenshot](screenshot.png)

## Features
- Fixed `400x480` floating window with a retro LCD-style display
- Full keyboard support (digits, operators, `%`, `Enter`/`=`, `Backspace`, `Esc`/`AC`)
- Percentage calculations (e.g., `1250 * 18% = 225`)
- Persistent JSON calculation history

## Requirements (Arch Linux)
```bash
sudo pacman -S --needed gtk4 python-gobject ttf-dejavu ttf-jetbrains-mono
```
*(Optional dot-matrix font from AUR: `yay -S ttf-dotgothic16`)*

## Installation

### Option 1: Automated Installer (Recommended)
Copies the app to `~/.local/share/calc-hypr` and registers the `.desktop` launcher entry:

```bash
git clone https://github.com/Hemang-codes/Calc.git
cd Calc
chmod +x install.sh
./install.sh
```

### Option 2: Run Directly (Without Installing)
Use **system Python** (`/usr/bin/python3`) rather than a virtual environment so `gi` (PyGObject) resolves cleanly:

```bash
git clone https://github.com/Hemang-codes/Calc.git
cd Calc
/usr/bin/python3 app.py
```

## Hyprland Configuration (Optional)
If you use Hyprland with Lua configuration, add the contents of `hyprland-calc.lua` to `~/.config/hypr/hyprland.lua` and reload Hyprland.

## Testing & Feedback
If you test this, please open an issue with:
- Your distro and desktop/WM (Hyprland, GNOME, KDE, etc.)
- Whether fonts and window sizing (`400x480`) look right
- Any keyboard shortcut or calculation bugs

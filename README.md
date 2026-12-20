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

#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="$HOME/.local/share/calc-hypr"
APPS="$HOME/.local/share/applications"

sudo pacman -S --needed gtk4 python-gobject ttf-dejavu ttf-jetbrains-mono
# optional dot-matrix font (AUR): yay -S ttf-dotgothic16

mkdir -p "$DEST" "$APPS"
cp "$HERE"/{app.py,ui.py,engine.py,history.py,style.css} "$DEST/"
cp "$HERE/dev.calc.hypr.desktop" "$APPS/"
chmod +x "$DEST/app.py"
update-desktop-database "$APPS" 2>/dev/null || true

echo "Installed. Add hyprland-calc.lua contents to ~/.config/hypr/hyprland.lua"

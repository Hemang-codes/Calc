#!/usr/bin/env bash
# Install calc-hypr for the current user (Arch Linux + Hyprland).
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/calc-hypr/app"
BIN_DIR="$HOME/.local/bin"
DESKTOP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"

# Runtime deps: python, PyGObject, GTK4, LibAdwaita. (python-pytest only for tests.)
DEPS=(python python-gobject gtk4 libadwaita)
missing=()
for pkg in "${DEPS[@]}"; do
    pacman -Qi "$pkg" >/dev/null 2>&1 || missing+=("$pkg")
done
if ((${#missing[@]})); then
    echo "Installing missing packages: ${missing[*]}"
    sudo pacman -S --needed --noconfirm "${missing[@]}"
fi

# Optional: DotGothic16 (OFL) gives the dot-matrix display. Failure is not fatal;
# the display falls back to a monospace font.
if command -v fc-list >/dev/null && ! fc-list | grep -qi dotgothic16; then
    FONT_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/fonts"
    mkdir -p "$FONT_DIR"
    if curl -fsSL -o "$FONT_DIR/DotGothic16-Regular.ttf" \
        "https://github.com/google/fonts/raw/main/ofl/dotgothic16/DotGothic16-Regular.ttf"; then
        fc-cache -f "$FONT_DIR" >/dev/null 2>&1 || true
        echo "Installed DotGothic16 font."
    else
        rm -f "$FONT_DIR/DotGothic16-Regular.ttf"
        echo "Could not download DotGothic16; using a monospace fallback."
    fi
fi

mkdir -p "$APP_DIR" "$BIN_DIR" "$DESKTOP_DIR"
rm -rf "$APP_DIR/calc"
cp -r "$SRC/calc" "$SRC/app.py" "$APP_DIR/"
find "$APP_DIR" -name __pycache__ -type d -prune -exec rm -rf {} +

cat > "$BIN_DIR/calc-hypr" <<EOF
#!/usr/bin/env bash
exec python3 "$APP_DIR/app.py" "\$@"
EOF
chmod +x "$BIN_DIR/calc-hypr"

cat > "$DESKTOP_DIR/dev.calc.hypr.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Calc
Comment=Simple calculator
Exec=$BIN_DIR/calc-hypr
Icon=accessories-calculator
Categories=Utility;Calculator;
StartupWMClass=dev.calc.hypr
Terminal=false
EOF

echo "Installed. Run: calc-hypr  (ensure $BIN_DIR is on your PATH)"
echo "For a floating 400x480 window on Hyprland, see the 'Hyprland' section of README.md."

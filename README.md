# Calc

A small calculator for Arch Linux + Hyprland, built with PyGObject, GTK4 and
LibAdwaita. Styling lives in `calc/style.css` (light and dark palettes, LCD-style
display). The theme follows the system by default; the sun/moon button in the
header bar overrides it and the choice is remembered.

| Light Mode | Dark Mode |
| :---: | :---: |
| <img src="assets/light.png" alt="Calc Light Mode" width="100%" /> | <img src="assets/dark.png" alt="Calc Dark Mode" width="100%" /> |

## Requirements

```
sudo pacman -S python python-gobject gtk4 libadwaita
sudo pacman -S python-pytest      # only to run the tests
```

Optional but needed for the dot-matrix display: the DotGothic16 font. Without
it the display falls back to a plain monospace font. `./install.sh` tries to
download it; to install it by hand:

```
mkdir -p ~/.local/share/fonts
curl -L -o ~/.local/share/fonts/DotGothic16-Regular.ttf \
  https://github.com/google/fonts/raw/main/ofl/dotgothic16/DotGothic16-Regular.ttf
fc-cache -f
fc-list | grep -i dotgothic    # should print one line
```

## Run / install

```
python app.py          # run from the source tree
./install.sh           # install to ~/.local (adds `calc-hypr` and a desktop entry)
```

## Layout

| Path | Purpose |
| --- | --- |
| `app.py` | Entry point |
| `calc/engine.py` | Safe expression evaluator and keypad state machine (no GTK) |
| `calc/history.py` | JSON history storage, `~/.local/share/calc-hypr/history.json`, max 100 entries (no GTK) |
| `calc/keymap.py` | Keyboard to keypad-token mapping (no GTK) |
| `calc/settings.py` | Theme preference storage, `~/.local/share/calc-hypr/settings.json` (no GTK) |
| `calc/ui.py` | LibAdwaita window and application (the only GTK module) |
| `calc/style.css` | All custom styling |
| `tests/` | pytest suite, runs headlessly |

## Tests

```
python -m pytest
```

## Keyboard

Digits, `+ - * /` (also `x`), `.`, `%`, `Enter`/`=` to evaluate, `Backspace`
to delete, `Esc` for AC. Keypad keys work too.

Percent works like a pocket calculator: `1250 * 18%` is 225, and `200 + 10%` is 220.

## Hyprland

The app id is `dev.calc.hypr` and the window opens at 400x480 (resizable, so the maximize button works). The header bar shows minimize, maximize and close (`DECORATION_LAYOUT` in `calc/ui.py`). Hyprland has no minimize, so that button may do nothing there; use `":close"` if you prefer to hide it.
Hyprland decides floating, so add a rule to `hyprland.conf`:

```
# Hyprland 0.53 and newer
windowrule = float on, match:class ^(dev\.calc\.hypr)$
windowrule = size 400 480, match:class ^(dev\.calc\.hypr)$
windowrule = center on, match:class ^(dev\.calc\.hypr)$

# Older versions
windowrulev2 = float, class:^(dev\.calc\.hypr)$
windowrulev2 = size 400 480, class:^(dev\.calc\.hypr)$
windowrulev2 = center, class:^(dev\.calc\.hypr)$
```

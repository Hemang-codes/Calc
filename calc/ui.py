"""LibAdwaita user interface. The only module that imports GTK.

Styling lives in ``calc/style.css``. Light/dark follows ``Adw.StyleManager``
(system by default) and can be overridden with the header-bar toggle; the
choice is persisted via ``calc.settings``.
"""

from __future__ import annotations

from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

from .engine import Calculator  # noqa: E402
from .history import HistoryStore  # noqa: E402
from .keymap import token_for_key  # noqa: E402
from .settings import Settings  # noqa: E402

APP_ID = "dev.calc.hypr"
WINDOW_WIDTH = 400
WINDOW_HEIGHT = 480
CSS_PATH = Path(__file__).with_name("style.css")

# Which window buttons the header bar shows, in GTK decoration-layout syntax
# ("left:right"), set explicitly so they appear even without GNOME settings
# (GTK's own default on a bare Hyprland session is close only). Maximize needs
# a resizable window: GTK hides it otherwise. Use ":close" for close only.
DECORATION_LAYOUT = ":minimize,maximize,close"
GRID_SPACING = 6

# (label, token, column, row, column-span)
BUTTONS = [
    ("AC", "clear", 0, 0, 1), ("%", "%", 1, 0, 1), ("⌫", "backspace", 2, 0, 1), ("÷", "/", 3, 0, 1),
    ("7", "7", 0, 1, 1), ("8", "8", 1, 1, 1), ("9", "9", 2, 1, 1), ("×", "*", 3, 1, 1),
    ("4", "4", 0, 2, 1), ("5", "5", 1, 2, 1), ("6", "6", 2, 2, 1), ("−", "-", 3, 2, 1),
    ("1", "1", 0, 3, 1), ("2", "2", 1, 3, 1), ("3", "3", 2, 3, 1), ("+", "+", 3, 3, 1),
    ("0", "0", 0, 4, 2), (".", ".", 2, 4, 1), ("=", "=", 3, 4, 1),
]


def _key_class(token: str) -> str:
    if token == "clear":
        return "calc-clear"
    if token == "=":
        return "calc-equals"
    if token in ("/", "*", "-", "+"):
        return "calc-op"
    return "calc-digit"  # digits, %, backspace, dot


def _load_css() -> None:
    provider = Gtk.CssProvider()
    text = CSS_PATH.read_text(encoding="utf-8")
    if hasattr(provider, "load_from_string"):  # GTK >= 4.12
        provider.load_from_string(text)
    else:
        provider.load_from_data(text.encode("utf-8"))
    Gtk.StyleContext.add_provider_for_display(
        Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )


class CalcWindow(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application, history: HistoryStore, settings: Settings) -> None:
        super().__init__(application=app, title="Calc")
        self.calc = Calculator()
        self.history = history
        self.settings = settings
        self.style_manager = Adw.StyleManager.get_default()
        self._shown_entries: list[dict[str, str]] = []

        self.add_css_class("calc-window")
        # 400x480 on open. Resizable so the maximize button works; the grid scales.
        self.set_default_size(WINDOW_WIDTH, WINDOW_HEIGHT)

        toolbar_view = Adw.ToolbarView()
        toolbar_view.add_top_bar(self._build_header())
        toolbar_view.set_content(self._build_body())
        self.set_content(toolbar_view)

        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed", self._on_key_pressed)
        self.add_controller(keys)

        self.style_manager.connect("notify::dark", self._on_dark_changed)
        self._apply_theme()
        self._sync_theme_ui()
        self._rebuild_history()
        self._refresh()

    # -- construction -------------------------------------------------------
    def _build_header(self) -> Adw.HeaderBar:
        header = Adw.HeaderBar()
        header.set_decoration_layout(DECORATION_LAYOUT)
        header.set_title_widget(Gtk.Label())  # hide the centred window title

        header.pack_start(Gtk.Label(label=">_ CALC", css_classes=["calc-title"]))

        # pack_end order: first packed is rightmost (next to the window controls).
        self.history_button = Gtk.MenuButton(
            icon_name="document-open-recent-symbolic",
            tooltip_text="History",
            popover=self._build_history_popover(),
        )
        header.pack_end(self.history_button)

        self.theme_button = Gtk.Button()
        self.theme_button.connect("clicked", self._on_toggle_theme)
        header.pack_end(self.theme_button)
        return header

    def _build_history_popover(self) -> Gtk.Popover:
        self.history_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.history_list.set_placeholder(Gtk.Label(label="No history yet", margin_top=24, margin_bottom=24))
        self.history_list.connect("row-activated", self._on_history_row_activated)

        scroller = Gtk.ScrolledWindow(
            child=self.history_list,
            hscrollbar_policy=Gtk.PolicyType.NEVER,
            min_content_width=280,
            min_content_height=240,
            max_content_height=320,
            propagate_natural_height=True,
        )
        clear_button = Gtk.Button(label="Clear History")
        clear_button.connect("clicked", self._on_clear_history)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6,
                      margin_top=6, margin_bottom=6, margin_start=6, margin_end=6)
        box.append(scroller)
        box.append(clear_button)
        return Gtk.Popover(child=box)

    def _build_body(self) -> Gtk.Widget:
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=GRID_SPACING,
                       margin_top=2, margin_bottom=8, margin_start=8, margin_end=8)

        # Recessed LCD: expression top-left, result bottom-right.
        # vexpand=False is explicit on purpose: the result label below has
        # vexpand=True, which would otherwise propagate up and make the LCD
        # share the spare height with the key grid (the tall display bug).
        lcd = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0,
                      vexpand=False, css_classes=["lcd"])
        self.previous_label = Gtk.Label(
            xalign=0.0, hexpand=True, ellipsize=Pango.EllipsizeMode.END,
            css_classes=["lcd-text", "lcd-expression"],
        )
        self.display_label = Gtk.Label(
            xalign=1.0, hexpand=True, vexpand=True, valign=Gtk.Align.END,
            ellipsize=Pango.EllipsizeMode.START,
            css_classes=["lcd-text", "lcd-result"],
        )
        lcd.append(self.previous_label)
        lcd.append(self.display_label)
        body.append(lcd)

        grid = Gtk.Grid(row_spacing=GRID_SPACING, column_spacing=GRID_SPACING, row_homogeneous=True,
                        column_homogeneous=True, vexpand=True)
        for label, token, col, row, span in BUTTONS:
            button = Gtk.Button(label=label, css_classes=["calc-key", _key_class(token)])
            button.set_focusable(False)  # keep Enter/Space for the keyboard handler
            button.set_focus_on_click(False)
            button.connect("clicked", self._on_button_clicked, token)
            grid.attach(button, col, row, span, 1)
        body.append(grid)
        return body

    # -- theme --------------------------------------------------------------
    def _apply_theme(self) -> None:
        scheme = {
            "light": Adw.ColorScheme.FORCE_LIGHT,
            "dark": Adw.ColorScheme.FORCE_DARK,
        }.get(self.settings.theme, Adw.ColorScheme.DEFAULT)
        self.style_manager.set_color_scheme(scheme)

    def _sync_theme_ui(self) -> None:
        """Mirror the effective theme into window classes and the toggle icon."""
        dark = self.style_manager.get_dark()
        self.remove_css_class("light" if dark else "dark")
        self.add_css_class("dark" if dark else "light")
        # The icon shows the mode you will switch *to*.
        self.theme_button.set_icon_name("weather-clear-symbolic" if dark
                                        else "weather-clear-night-symbolic")
        self.theme_button.set_tooltip_text("Switch to light mode" if dark
                                           else "Switch to dark mode")

    # -- behaviour ----------------------------------------------------------
    def _press(self, token: str) -> None:
        entry = self.calc.press(token)
        if entry:
            self.history.add(entry["expression"], entry["result"])
            self._rebuild_history()
        self._refresh()

    def _refresh(self) -> None:
        self.previous_label.set_text(self.calc.previous or " ")  # keep row height stable
        self.display_label.set_text(self.calc.display)

    def _rebuild_history(self) -> None:
        self.history_list.remove_all()
        self._shown_entries = list(reversed(self.history.entries))  # newest first
        for entry in self._shown_entries:
            row = Adw.ActionRow(
                title=GLib.markup_escape_text(entry["result"]),
                subtitle=GLib.markup_escape_text(entry["expression"]),
                activatable=True,
            )
            self.history_list.append(row)

    # -- signal handlers ----------------------------------------------------
    def _on_button_clicked(self, _button: Gtk.Button, token: str) -> None:
        self._press(token)

    def _on_toggle_theme(self, _button: Gtk.Button) -> None:
        self.settings.theme = "light" if self.style_manager.get_dark() else "dark"
        self.settings.save()
        self._apply_theme()
        self._sync_theme_ui()  # also runs via notify::dark; harmless to repeat

    def _on_dark_changed(self, _manager: Adw.StyleManager, _pspec) -> None:
        self._sync_theme_ui()  # follows the system theme while set to "system"

    def _on_key_pressed(self, _ctrl: Gtk.EventControllerKey, keyval: int,
                        _keycode: int, state: Gdk.ModifierType) -> bool:
        if state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.ALT_MASK):
            return False  # leave Ctrl/Alt shortcuts alone
        codepoint = Gdk.keyval_to_unicode(keyval)
        token = token_for_key(Gdk.keyval_name(keyval), chr(codepoint) if codepoint else "")
        if token is None:
            return False
        self._press(token)
        return True

    def _on_history_row_activated(self, _listbox: Gtk.ListBox, row: Gtk.ListBoxRow) -> None:
        index = row.get_index()
        if 0 <= index < len(self._shown_entries):
            self.calc.load(self._shown_entries[index]["result"])
            self._refresh()
        self.history_button.get_popover().popdown()

    def _on_clear_history(self, _button: Gtk.Button) -> None:
        self.history.clear()
        self._rebuild_history()


class CalcApplication(Adw.Application):
    def __init__(self, history: HistoryStore | None = None,
                 settings: Settings | None = None) -> None:
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self._history = history
        self._settings = settings

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        _load_css()

    def do_activate(self) -> None:
        window = self.props.active_window
        if window is None:
            self._history = self._history or HistoryStore()
            self._settings = self._settings or Settings()
            window = CalcWindow(self, self._history, self._settings)
        window.present()

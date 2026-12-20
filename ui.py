# ui.py - calc-hypr GTK4 UI
import os

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Pango", "1.0")
from gi.repository import Gtk, Gdk, GLib, Gio, Pango

import engine
import history

CSS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "style.css")

# (label, key sent to engine, css class, col, row, colspan)
KEYS = [
    ("AC", "AC", "ac", 0, 0, 1), ("%", "%", "op", 1, 0, 1), ("⌫", "BACKSPACE", "op", 2, 0, 1), ("÷", "/", "op", 3, 0, 1),
    ("7", "7", "num", 0, 1, 1), ("8", "8", "num", 1, 1, 1), ("9", "9", "num", 2, 1, 1), ("×", "*", "op", 3, 1, 1),
    ("4", "4", "num", 0, 2, 1), ("5", "5", "num", 1, 2, 1), ("6", "6", "num", 2, 2, 1), ("-", "-", "op", 3, 2, 1),
    ("1", "1", "num", 0, 3, 1), ("2", "2", "num", 1, 3, 1), ("3", "3", "num", 2, 3, 1), ("+", "+", "op", 3, 3, 1),
    ("0", "0", "num", 0, 4, 2), (".", ".", "num", 2, 4, 1), ("=", "=", "eq", 3, 4, 1),
]

KEYMAP = {
    Gdk.KEY_asterisk: "*", Gdk.KEY_KP_Multiply: "*", Gdk.KEY_slash: "/", Gdk.KEY_KP_Divide: "/",
    Gdk.KEY_plus: "+", Gdk.KEY_KP_Add: "+", Gdk.KEY_minus: "-", Gdk.KEY_KP_Subtract: "-",
    Gdk.KEY_percent: "%", Gdk.KEY_period: ".", Gdk.KEY_KP_Decimal: ".", Gdk.KEY_comma: ".",
    Gdk.KEY_parenleft: "(", Gdk.KEY_parenright: ")",
}


class CalcWindow(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="CALC")
        self.add_css_class("calc")
        self.set_default_size(400, 480)
        self.set_resizable(False)

        self.expr = ""
        self.sub = ""            # small top-left label: submitted expression
        self.display = "0"       # large bottom-right label: live expr / result
        self.just_eval = False   # True right after "=" / Enter
        self._status_timeout = 0

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_child(root)
        root.append(self._build_header())
        root.append(self._build_lcd())
        root.append(self._build_grid())
        root.append(self._build_footer())

        key = Gtk.EventControllerKey()
        key.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        key.connect("key-pressed", self.on_key)
        self.add_controller(key)

        self._refresh()

    # ---------- UI building ----------
    def _build_header(self):
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        bar.add_css_class("header")

        prompt = Gtk.Label(label=">_")
        prompt.add_css_class("prompt")
        bar.append(prompt)

        title = Gtk.Label(label="CALC")
        title.add_css_class("title")
        title.set_hexpand(True)
        title.set_halign(Gtk.Align.START)
        bar.append(title)

        self.hist_btn = Gtk.MenuButton(label="History")
        self.hist_btn.add_css_class("hist-btn")
        self.hist_btn.set_can_focus(False)
        self.popover = Gtk.Popover()
        self.popover.add_css_class("hist")
        self.popover.connect("show", lambda *_: self._populate_history())
        self.hist_btn.set_popover(self.popover)
        bar.append(self.hist_btn)
        return bar

    def _build_lcd(self):
        lcd = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        lcd.add_css_class("lcd")
        lcd.set_margin_top(10)
        lcd.set_margin_start(12)
        lcd.set_margin_end(12)
        lcd.set_vexpand(False)
        lcd.set_valign(Gtk.Align.START)
        lcd.set_size_request(-1, 100)

        self.expr_label = Gtk.Label(label="", xalign=0.0)
        self.expr_label.add_css_class("lcd-expr")
        self.expr_label.set_ellipsize(Pango.EllipsizeMode.START)
        self.expr_label.set_halign(Gtk.Align.START)
        lcd.append(self.expr_label)

        self.result_label = Gtk.Label(label="0", xalign=1.0)
        self.result_label.add_css_class("lcd-result")
        self.result_label.set_vexpand(True)
        self.result_label.set_halign(Gtk.Align.END)
        self.result_label.set_valign(Gtk.Align.END)
        self.result_label.set_ellipsize(Pango.EllipsizeMode.START)
        lcd.append(self.result_label)
        return lcd

    def _build_grid(self):
        grid = Gtk.Grid(column_spacing=8, row_spacing=8)
        grid.set_column_homogeneous(True)
        grid.set_row_homogeneous(True)
        grid.set_vexpand(True)
        grid.set_margin_top(10)
        grid.set_margin_bottom(10)
        grid.set_margin_start(12)
        grid.set_margin_end(12)
        for label, key, css, col, row, span in KEYS:
            btn = Gtk.Button(label=label)
            btn.add_css_class("key")
            btn.add_css_class(css)
            btn.set_can_focus(False)
            btn.set_vexpand(True)
            btn.set_hexpand(True)
            btn.connect("clicked", lambda _b, k=key: self.press(k))
            grid.attach(btn, col, row, span, 1)
        return grid

    def _build_footer(self):
        foot = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        foot.add_css_class("footer")
        ver = Gtk.Label(label="v1.0.0")
        ver.set_hexpand(True)
        ver.set_halign(Gtk.Align.START)
        foot.append(ver)
        self.status = Gtk.Label(label="• Ready")
        self.status.add_css_class("status")
        foot.append(self.status)
        return foot

    # ---------- behavior ----------
    @staticmethod
    def _pretty(s):
        return s.replace("*", "×").replace("/", "÷")

    def _refresh(self):
        self.expr_label.set_text(self.sub)
        self.result_label.set_text(self.display)

    def set_status(self, text):
        self.status.set_text(text)
        if self._status_timeout:
            GLib.source_remove(self._status_timeout)
        self._status_timeout = GLib.timeout_add(1500, self._reset_status)

    def _reset_status(self):
        self.status.set_text("• Ready")
        self._status_timeout = 0
        return GLib.SOURCE_REMOVE

    def _copy(self, text):
        Gdk.Display.get_default().get_clipboard().set(text)

    def press(self, key):
        if key == "AC":
            self.expr = engine.clear()
            self.sub, self.display, self.just_eval = "", "0", False
        elif key == "BACKSPACE":
            self.expr = engine.backspace(self.expr)
            self.sub, self.just_eval = "", False
            self.display = self._pretty(self.expr) or "0"
        elif key == "=":
            self._equals()
            return
        else:
            if self.just_eval and key not in "+-*/%":
                self.expr = ""          # digit/dot after a result starts fresh
            self.just_eval = False
            self.expr = engine.press(self.expr, key)
            self.sub = ""
            self.display = self._pretty(self.expr) or "0"
        self._refresh()

    def _equals(self):
        if not self.expr:
            return
        out = engine.evaluate(self.expr)
        if isinstance(out, str):
            self.sub = self._pretty(self.expr)
            self.display = out.replace("Error: ", "Err: ")
            self.just_eval = False
            self.set_status("• Error")
            self._refresh()
            return
        expr, res = out
        history.add(expr, res)
        self._copy(res)
        self.sub = self._pretty(expr)
        self.display = res
        self.expr = res          # allows chaining
        self.just_eval = True
        self.set_status("Copied")
        self._refresh()

    def _populate_history(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for m in ("top", "bottom", "start", "end"):
            getattr(box, f"set_margin_{m}")(6)
        entries = history.list()[:20]
        if not entries:
            lbl = Gtk.Label(label="No history yet")
            lbl.add_css_class("hist-empty")
            box.append(lbl)
        for e in entries:
            row = Gtk.Button()
            row.add_css_class("hist-row")
            row.set_can_focus(False)
            row.set_child(Gtk.Label(label=f"{self._pretty(e['expr'])} = {e['result']}", xalign=0.0))
            row.connect("clicked", lambda _b, ent=e: self._load_entry(ent))
            box.append(row)
        if entries:
            clr = Gtk.Button(label="Clear history")
            clr.add_css_class("hist-row")
            clr.connect("clicked", lambda _b: (history.clear(), self.popover.popdown()))
            box.append(clr)
        scroll = Gtk.ScrolledWindow()
        scroll.set_min_content_width(240)
        scroll.set_max_content_height(260)
        scroll.set_propagate_natural_height(True)
        scroll.set_child(box)
        self.popover.set_child(scroll)

    def _load_entry(self, entry):
        self.expr = entry["expr"]
        self.sub, self.just_eval = "", False
        self.display = self._pretty(self.expr)
        self._refresh()
        self.popover.popdown()

    def _paste(self):
        cb = Gdk.Display.get_default().get_clipboard()

        def done(clipboard, res):
            try:
                text = clipboard.read_text_finish(res)
            except GLib.Error:
                return
            if text:
                allowed = set("0123456789+-*/%.()×÷ ")
                cleaned = "".join(c for c in text.strip() if c in allowed)
                if cleaned:
                    self.expr = (self.expr + cleaned)[:engine.MAX_LEN]
                    self.sub, self.just_eval = "", False
                    self.display = self._pretty(self.expr) or "0"
                    self._refresh()
                    self.set_status("Pasted")

        cb.read_text_async(None, done)

    def on_key(self, _ctrl, keyval, _keycode, state):
        ctrl = bool(state & Gdk.ModifierType.CONTROL_MASK)
        name = Gdk.keyval_name(keyval) or ""

        if ctrl and name.lower() == "c":
            if self.expr and not self.display.startswith("Err"):
                self._copy(self.expr)
                self.set_status("Copied")
            return True
        if ctrl and name.lower() == "v":
            self._paste()
            return True
        if ctrl:
            return False

        if name.lower() == "h":
            if self.popover.is_visible():
                self.popover.popdown()
            else:
                self.hist_btn.popup()
            return True
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_equal):
            self.press("=")
            return True
        if keyval == Gdk.KEY_BackSpace:
            self.press("BACKSPACE")
            return True
        if keyval == Gdk.KEY_Escape:
            if self.popover.is_visible():
                self.popover.popdown()
            else:
                self.press("AC")
            return True
        if keyval in KEYMAP:
            self.press(KEYMAP[keyval])
            return True
        uni = Gdk.keyval_to_unicode(keyval)
        if uni and chr(uni).isdigit():
            self.press(chr(uni))
            return True
        return False


class CalcApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="dev.calc.hypr", flags=Gio.ApplicationFlags.FLAGS_NONE)

    def do_activate(self):
        provider = Gtk.CssProvider()
        provider.load_from_path(CSS_PATH)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        win = self.props.active_window or CalcWindow(self)
        win.present()

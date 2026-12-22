"""Accessible tooltips for tkinter. Developed by www.3SVerse.com

install(root) once, after the window is built. Every Button, Checkbutton,
Radiobutton, Entry, Spinbox, Combobox and Scale without its own tip gets a
plain-language one (text on the button, or the Label sitting just before an
input in the same grid row / pack order). Rules:
  - shows on mouse hover after 400 ms AND when the widget gets keyboard focus
  - Esc, leaving, clicking or losing focus hides it
  - no animation; colours are fixed light-on-dark (>= 4.5:1)
  - widgets added later are picked up on the next <Map> sweep
Explicit text always wins: tips_tk.set_tip(widget, "text").
"""
from __future__ import annotations

import re
import tkinter as tk
from tkinter import ttk

_TIPS: dict = {}
_COMMON = {
    "start": "Begin now.", "stop": "Stop right now. Results found so far are kept.",
    "save": "Save your changes.", "cancel": "Close without making a change.",
    "browse": "Pick a file or folder from your computer.", "export": "Save the results to a file.",
    "clear": "Empty this list or field.", "run": "Begin now.", "search": "Find matching items.",
    "open": "Open this.", "copy": "Copy to the clipboard.", "delete": "Delete the selected item.",
    "refresh": "Reload with the latest data.", "settings": "Change how the app behaves.",
}
_ROLE = (
    (tk.Button, "Click to"), (ttk.Button, "Click to"),
    (tk.Checkbutton, "Turn on or off:"), (ttk.Checkbutton, "Turn on or off:"),
    (tk.Radiobutton, "Choose:"), (ttk.Radiobutton, "Choose:"),
    (ttk.Combobox, "Pick an option for"), (tk.Spinbox, "Set the number for"), (ttk.Spinbox, "Set the number for"),
    (tk.Scale, "Drag to set"), (ttk.Scale, "Drag to set"),
    (tk.Entry, "Type here:"), (ttk.Entry, "Type here:"),
)
_CLEAN = re.compile(r"[^\w\s/\-+&]")


def set_tip(widget, text: str) -> None:
    _TIPS[str(widget)] = text


def _own_text(w) -> str:
    try:
        return str(w.cget("text")).strip()
    except Exception:
        return ""


def _neighbor_label(w) -> str:
    """Text of the Label in the previous grid column of the same row, or the previous packed sibling."""
    try:
        info = w.grid_info()
        if info:
            row, col = int(info.get("row", 0)), int(info.get("column", 0))
            for sib in w.master.grid_slaves(row=row):
                if int(sib.grid_info().get("column", 0)) < col and isinstance(sib, (tk.Label, ttk.Label)):
                    return _own_text(sib)
        sibs = w.master.pack_slaves()
        if w in sibs:
            i = sibs.index(w)
            for sib in reversed(sibs[:i]):
                if isinstance(sib, (tk.Label, ttk.Label)) and _own_text(sib):
                    return _own_text(sib)
                break
    except Exception:
        pass
    return ""


def describe(w) -> str:
    own = _TIPS.get(str(w))
    if own:
        return own
    label = _own_text(w) or _neighbor_label(w)
    label = _CLEAN.sub("", label).strip().rstrip(":")
    if not label:
        return ""
    low = label.lower()
    if low in _COMMON:
        return _COMMON[low]
    for cls, lead in _ROLE:
        if isinstance(w, cls):
            if lead.endswith(":"):
                return f"{lead} {label}."
            tail = label if lead == "Click to" and False else label[:1].lower() + label[1:]
            return f"{lead} {tail}."
    return ""


class _Tip:
    def __init__(self, root):
        self.root, self.win, self.job, self.cur = root, None, None, None

    def schedule(self, w, delay=400):
        self.hide()
        self.cur = w
        self.job = w.after(delay, lambda: self.show(w))

    def show(self, w):
        text = describe(w)
        if not text or self.cur is not w:
            return
        self.win = tk.Toplevel(w)
        self.win.wm_overrideredirect(True)
        self.win.attributes("-topmost", True)
        tk.Label(self.win, text=text, justify="left", wraplength=300, bg="#111827", fg="#f9fafb",
                 bd=1, relief="solid", padx=8, pady=5, font=("Segoe UI", 9)).pack()
        self.win.update_idletasks()
        x = w.winfo_rootx() + 8
        y = w.winfo_rooty() + w.winfo_height() + 6
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        x = max(4, min(x, sw - self.win.winfo_width() - 4))
        if y + self.win.winfo_height() > sh - 4:
            y = w.winfo_rooty() - self.win.winfo_height() - 6
        self.win.wm_geometry(f"+{x}+{y}")

    def hide(self, *_):
        if self.job and self.cur is not None:
            try:
                self.cur.after_cancel(self.job)
            except Exception:
                pass
        self.job = None
        if self.win is not None:
            try:
                self.win.destroy()
            except Exception:
                pass
            self.win = None


def install(root) -> None:
    tip = _Tip(root)
    kinds = tuple(c for c, _ in _ROLE)
    seen: set = set()

    def hook(w):
        if str(w) in seen:
            return
        seen.add(str(w))
        w.bind("<Enter>", lambda e, w=w: tip.schedule(w), add="+")
        w.bind("<Leave>", tip.hide, add="+")
        w.bind("<ButtonPress>", tip.hide, add="+")
        w.bind("<FocusIn>", lambda e, w=w: tip.schedule(w), add="+")
        w.bind("<FocusOut>", tip.hide, add="+")
        w.bind("<Escape>", tip.hide, add="+")

    def sweep(widget=None):
        widget = widget or root
        try:
            if isinstance(widget, kinds):
                hook(widget)
            for c in widget.winfo_children():
                sweep(c)
        except tk.TclError:
            pass

    sweep()
    root.bind_all("<Escape>", tip.hide, add="+")
    root.bind_all("<Map>", lambda e: sweep(e.widget) if isinstance(e.widget, tk.Widget) else None, add="+")

"""
PDF Studio – UI Shell
─────────────────────────────────────────────────────────────────────────────
A modern, IDE-inspired Tkinter UI for PDF Studio v4.

Design language
    • Warm coral/amber accent on deep indigo-black (dark) / warm cream (light)
    • Sharp card-based page rows with hover-reveal actions
    • Monospace numerals for page counters • tooltip micro-interactions
    • Subtle depth via layered frames, never gradients on dark

This file exposes:
    C                 – currently active palette (dict)
    PDFStudioUI       – mixin class providing all `_build_*` methods plus
                        add_page_row(...), clear_page_rows(), update_titlebar(),
                        refresh_recent_menu(), update_undo_redo()

The mixin NEVER touches business logic — it only wires buttons/menus to
method names that exist on the subclass (PDFStudio). Every callable it
references is defined in the PDF Studio backend.
"""

import os
import sys
import tkinter as tk
from tkinter import ttk
import tkinter.font as tkfont


# ─────────────────────────────────────────────────────────────────────────────
#  DESIGN TOKENS
# ─────────────────────────────────────────────────────────────────────────────

C_DARK = {
    # surfaces
    "bg":             "#0E0E17",   # window background
    "panel":          "#141423",   # primary panels (list, toolbars)
    "panel_alt":      "#1A1A2C",   # sub-toolbar, status bar
    "elevated":       "#1F1F33",   # card / row rest state
    "elevated_hover": "#272742",   # card hover
    "elevated_sel":   "#2E2A4D",   # card selected
    "border":         "#262638",
    "border_strong":  "#35354F",
    "divider":        "#1F1F33",

    # text
    "fg":             "#E6E6F0",
    "fg_muted":       "#9A9AB8",
    "fg_dim":         "#5E5E78",
    "fg_on_accent":   "#1A0F08",

    # accents
    "accent":         "#FF7B54",   # coral primary
    "accent_hover":   "#FF9671",
    "accent_dim":     "#8A3F26",
    "accent2":        "#5EE6D0",   # mint secondary

    # semantic
    "success":        "#4ADE80",
    "warning":        "#FBBF24",
    "danger":         "#F87171",
    "info":           "#60A5FA",

    # states
    "row_even":       "#141423",
    "row_odd":        "#181828",
    "excluded":       "#2A1A20",
    "excluded_tint":  "#4A2030",
    "selected_bar":   "#FF7B54",
    "preview_bg":     "#07070D",
    "scroll_trough":  "#141423",
    "scroll_thumb":   "#2F2F47",
    "scroll_hover":   "#FF7B54",

    # misc
    "toolbar":        "#141423",
    "statusbar":      "#0B0B13",
    "shadow":         "#05050A",
    "kbd_bg":         "#1F1F33",
    "kbd_fg":         "#FFB08E",
}

C_LIGHT = {
    "bg":             "#F7F5F0",
    "panel":          "#FFFFFF",
    "panel_alt":      "#FBF8F1",
    "elevated":       "#FFFFFF",
    "elevated_hover": "#FBEFE7",
    "elevated_sel":   "#FFE1D1",
    "border":         "#E6E0D4",
    "border_strong":  "#D4CCBB",
    "divider":        "#EDE7D9",

    "fg":             "#1F1F2E",
    "fg_muted":       "#5E5E78",
    "fg_dim":         "#94909E",
    "fg_on_accent":   "#FFFFFF",

    "accent":         "#E95A2C",
    "accent_hover":   "#D24717",
    "accent_dim":     "#F5B599",
    "accent2":        "#0EA88B",

    "success":        "#16A34A",
    "warning":        "#D97706",
    "danger":         "#DC2626",
    "info":           "#2563EB",

    "row_even":       "#FFFFFF",
    "row_odd":        "#FBF8F1",
    "excluded":       "#FDECE7",
    "excluded_tint":  "#F8C5B5",
    "selected_bar":   "#E95A2C",
    "preview_bg":     "#1A1A24",
    "scroll_trough":  "#EDE7D9",
    "scroll_thumb":   "#C9C0AE",
    "scroll_hover":   "#E95A2C",

    "toolbar":        "#FFFFFF",
    "statusbar":      "#FBF8F1",
    "shadow":         "#D4CCBB",
    "kbd_bg":         "#FFE1D1",
    "kbd_fg":         "#8A2F10",
}

# Active palette — mutated in-place on theme toggle so the imported `C`
# reference in the host script always reads current colors.
C = dict(C_DARK)


def _set_palette(dark: bool) -> None:
    """Swap all keys in the shared C dict to match the requested theme."""
    src = C_DARK if dark else C_LIGHT
    for k in list(C.keys()):
        C.pop(k)
    C.update(src)


# ─────────────────────────────────────────────────────────────────────────────
#  FONT HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _pick_font(candidates, fallback="TkDefaultFont"):
    """Return the first installed font family from candidates."""
    try:
        available = set(tkfont.families())
    except Exception:
        return fallback
    for name in candidates:
        if name in available:
            return name
    return fallback


def _fonts():
    """Pick the best-available font families for this OS."""
    ui = _pick_font([
        "Inter", "Segoe UI Variable", "Segoe UI", "SF Pro Text",
        "Ubuntu", "Cantarell", "Helvetica Neue", "Helvetica", "Arial",
    ])
    mono = _pick_font([
        "JetBrains Mono", "Fira Code", "Cascadia Code", "SF Mono",
        "Consolas", "Menlo", "DejaVu Sans Mono", "Courier New",
    ])
    display = _pick_font([
        "Space Grotesk", "Inter", "Segoe UI Semibold", "SF Pro Display",
        "Helvetica Neue", "Helvetica", "Arial",
    ])
    return ui, mono, display


# ─────────────────────────────────────────────────────────────────────────────
#  LOW-LEVEL WIDGET HELPERS
# ─────────────────────────────────────────────────────────────────────────────

class _Tooltip:
    """Lightweight, delay-free tooltip that respects the theme."""
    def __init__(self, widget, text, delay_ms=420):
        self.widget = widget
        self.text = text
        self.delay = delay_ms
        self.tip = None
        self._after = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _=None):
        self._cancel()
        self._after = self.widget.after(self.delay, self._show)

    def _cancel(self):
        if self._after:
            try:
                self.widget.after_cancel(self._after)
            except Exception:
                pass
            self._after = None

    def _show(self):
        if self.tip or not self.text:
            return
        x = self.widget.winfo_rootx() + self.widget.winfo_width() // 2
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        self.tip.configure(bg=C["border_strong"])
        inner = tk.Frame(self.tip, bg=C["panel_alt"], bd=0,
                         highlightthickness=1,
                         highlightbackground=C["border_strong"])
        inner.pack(padx=1, pady=1)
        tk.Label(inner, text=self.text, bg=C["panel_alt"], fg=C["fg"],
                 font=("TkDefaultFont", 9), padx=10, pady=5).pack()

    def _hide(self, _=None):
        self._cancel()
        if self.tip:
            try:
                self.tip.destroy()
            except Exception:
                pass
            self.tip = None


class _HoverButton(tk.Frame):
    """A flat pill-style button with hover + active states.

    Supports optional glyph/icon (unicode char) + label, or label-only.
    """
    def __init__(self, master, label="", glyph="", command=None,
                 style="ghost", tooltip=None, accent=None, compact=False,
                 font=None, fg_override=None):
        super().__init__(master, bg=master.cget("bg"), bd=0,
                         highlightthickness=0)
        self._command = command or (lambda: None)
        self._style = style
        self._accent = accent
        self._enabled = True
        self._fg_override = fg_override

        self._base_bg, self._base_fg = self._resolve_colors(False)
        self._hover_bg, self._hover_fg = self._resolve_colors(True)

        padx = 8 if compact else 12
        pady = 4 if compact else 6

        self._inner = tk.Frame(self, bg=self._base_bg, bd=0,
                               highlightthickness=0)
        self._inner.pack(fill="both", expand=True, ipadx=0, ipady=0)

        f_ui = font or ("TkDefaultFont", 9 if compact else 10,
                        "bold" if style == "accent" else "normal")

        if glyph:
            self._glyph_lbl = tk.Label(
                self._inner, text=glyph, bg=self._base_bg, fg=self._base_fg,
                font=("TkDefaultFont", 11 if compact else 13),
                padx=0, pady=0)
            self._glyph_lbl.pack(side="left", padx=(padx, 4 if label else padx),
                                 pady=pady)
        else:
            self._glyph_lbl = None

        if label:
            self._label = tk.Label(
                self._inner, text=label, bg=self._base_bg, fg=self._base_fg,
                font=f_ui, padx=0, pady=0)
            self._label.pack(side="left",
                             padx=(0 if glyph else padx, padx), pady=pady)
        else:
            self._label = None

        for w in (self, self._inner, self._glyph_lbl, self._label):
            if w is None:
                continue
            w.bind("<Enter>", self._on_enter)
            w.bind("<Leave>", self._on_leave)
            w.bind("<Button-1>", self._on_click)
            w.bind("<ButtonRelease-1>", self._on_release)

        if tooltip:
            _Tooltip(self, tooltip)

    def _resolve_colors(self, hover):
        if self._style == "accent":
            bg = C["accent_hover"] if hover else C["accent"]
            fg = C["fg_on_accent"]
        elif self._style == "solid":
            bg = C["elevated_hover"] if hover else C["elevated"]
            fg = self._fg_override or C["fg"]
        elif self._style == "danger":
            bg = C["danger"] if hover else C["elevated"]
            fg = "#FFFFFF" if hover else C["danger"]
        elif self._style == "success":
            bg = C["success"] if hover else C["elevated"]
            fg = "#FFFFFF" if hover else C["success"]
        else:  # ghost
            bg = C["elevated_hover"] if hover else self.master.cget("bg")
            fg = self._fg_override or (C["fg"] if hover else C["fg_muted"])
        return bg, fg

    def _apply(self, bg, fg):
        self._inner.configure(bg=bg)
        if self._glyph_lbl:
            self._glyph_lbl.configure(bg=bg, fg=fg)
        if self._label:
            self._label.configure(bg=bg, fg=fg)

    def _on_enter(self, _=None):
        if self._enabled:
            self._apply(self._hover_bg, self._hover_fg)

    def _on_leave(self, _=None):
        if self._enabled:
            self._apply(self._base_bg, self._base_fg)

    def _on_click(self, _=None):
        if not self._enabled:
            return
        # Flash press
        self._apply(self._hover_bg, self._hover_fg)

    def _on_release(self, _=None):
        if not self._enabled:
            return
        self._on_enter()
        self._command()

    def set_enabled(self, state):
        self._enabled = bool(state)
        if self._enabled:
            self._apply(self._base_bg, self._base_fg)
        else:
            self._apply(self._base_bg, C["fg_dim"])

    def set_text(self, text):
        if self._label:
            self._label.configure(text=text)


def _divider(parent, orient="vertical", pad=8):
    if orient == "vertical":
        f = tk.Frame(parent, bg=C["border"], width=1)
        f.pack(side="left", fill="y", padx=pad, pady=6)
    else:
        f = tk.Frame(parent, bg=C["border"], height=1)
        f.pack(side="top", fill="x", padx=pad, pady=4)
    return f


# ─────────────────────────────────────────────────────────────────────────────
#  MAIN UI MIXIN
# ─────────────────────────────────────────────────────────────────────────────

class PDFStudioUI:
    """All the UI-shell methods the PDFStudio backend expects."""

    # ───────────────────────── TITLEBAR (brand strip) ────────────────────────

    def _build_titlebar(self):
        ui_font, mono_font, display_font = _fonts()
        self._f_ui = ui_font
        self._f_mono = mono_font
        self._f_display = display_font

        bar = tk.Frame(self.root, bg=C["panel"], height=46,
                       highlightthickness=0)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.columnconfigure(1, weight=1)
        self._titlebar = bar

        # Left: logo badge + wordmark
        left = tk.Frame(bar, bg=C["panel"])
        left.grid(row=0, column=0, sticky="w", padx=16)

        logo = tk.Canvas(left, width=28, height=28, bg=C["panel"],
                         highlightthickness=0, bd=0)
        logo.create_rectangle(0, 0, 28, 28, fill=C["accent"], outline="")
        logo.create_polygon(6, 6, 22, 6, 22, 22, 14, 22, 14, 14, 6, 14,
                            fill=C["fg_on_accent"], outline="")
        logo.create_rectangle(17, 17, 22, 22, fill=C["accent2"], outline="")
        logo.pack(side="left", pady=9)

        brand = tk.Frame(left, bg=C["panel"])
        brand.pack(side="left", padx=(10, 0))
        tk.Label(brand, text="PDF STUDIO", bg=C["panel"], fg=C["fg"],
                 font=(display_font, 11, "bold")).pack(anchor="w")
        tk.Label(brand, text="v4  ·  document workbench",
                 bg=C["panel"], fg=C["fg_dim"],
                 font=(ui_font, 8)).pack(anchor="w")

        # Center: current filename pill
        center = tk.Frame(bar, bg=C["panel"])
        center.grid(row=0, column=1, sticky="")
        self._file_pill = tk.Frame(center, bg=C["panel_alt"],
                                   highlightthickness=1,
                                   highlightbackground=C["border"])
        self._file_pill.pack(pady=10)
        self._file_icon = tk.Label(self._file_pill, text="◦",
                                   bg=C["panel_alt"], fg=C["fg_dim"],
                                   font=(ui_font, 11), padx=12)
        self._file_icon.pack(side="left")
        self._file_name_lbl = tk.Label(
            self._file_pill, text="No document opened",
            bg=C["panel_alt"], fg=C["fg_muted"],
            font=(ui_font, 10), padx=0, pady=6)
        self._file_name_lbl.pack(side="left")
        tk.Label(self._file_pill, text=" ",
                 bg=C["panel_alt"]).pack(side="left", padx=8)

        # Right: theme toggle + quick-help
        right = tk.Frame(bar, bg=C["panel"])
        right.grid(row=0, column=2, sticky="e", padx=12)

        self._dark_var = tk.BooleanVar(value=True)
        _set_palette(self._dark_var.get())

        self._theme_btn = _HoverButton(
            right, glyph="◐", tooltip="Toggle theme  (Ctrl+T)",
            command=self._invoke_toggle_theme, compact=True)
        self._theme_btn.pack(side="left", padx=2)

        _HoverButton(right, glyph="?", tooltip="Keyboard shortcuts  (F1)",
                     command=self._safe("show_shortcuts"),
                     compact=True).pack(side="left", padx=2)

        # underline accent
        tk.Frame(self.root, bg=C["border"], height=1).grid(
            row=0, column=0, sticky="sew")

    def update_titlebar(self, path):
        name = os.path.basename(path) if path else "No document opened"
        self._file_name_lbl.config(text=name,
                                   fg=C["fg"] if path else C["fg_muted"])
        self._file_icon.config(fg=C["accent"] if path else C["fg_dim"],
                               text="●" if path else "◦")

    # ───────────────────────── MENUBAR ───────────────────────────────────────

    def _build_menubar(self):
        # Native menubar — works on Windows / Linux / macOS
        menubar = tk.Menu(self.root, tearoff=0,
                          bg=C["panel"], fg=C["fg"],
                          activebackground=C["accent"],
                          activeforeground=C["fg_on_accent"],
                          borderwidth=0)
        self.root.config(menu=menubar)
        self._menubar = menubar

        def mk(label):
            m = tk.Menu(menubar, tearoff=0,
                        bg=C["panel"], fg=C["fg"],
                        activebackground=C["accent"],
                        activeforeground=C["fg_on_accent"],
                        borderwidth=0,
                        font=(self._f_ui, 10))
            menubar.add_cascade(label=label, menu=m)
            return m

        # File ------------------------------------------------------------
        mf = mk("File")
        mf.add_command(label="Open PDF…", accelerator="Ctrl+O",
                       command=self._safe("browse_file"))
        mf.add_command(label="Merge PDF…",
                       command=self._safe("merge_pdf"))
        mf.add_command(label="Import Images…",
                       command=self._safe("import_images"))

        self._recent_menu = tk.Menu(mf, tearoff=0,
                                    bg=C["panel"], fg=C["fg"],
                                    activebackground=C["accent"],
                                    activeforeground=C["fg_on_accent"])
        mf.add_cascade(label="Open Recent", menu=self._recent_menu)
        mf.add_separator()
        mf.add_command(label="Save PDF…", accelerator="Ctrl+S",
                       command=self._safe("save_pdf"))
        mf.add_command(label="Export as Images…",
                       command=self._safe("export_as_images"))
        mf.add_command(label="Extract Included Pages…",
                       command=self._safe("extract_pages"))
        mf.add_separator()
        mf.add_command(label="Batch Process Folder…",
                       command=self._safe("batch_process_dialog"))
        mf.add_command(label="Save Preset…",
                       command=self._safe("save_preset"))
        mf.add_command(label="Load Preset…",
                       command=self._safe("load_preset"))
        mf.add_separator()
        mf.add_command(label="Exit", command=self.root.destroy)

        # Edit ------------------------------------------------------------
        me = mk("Edit")
        me.add_command(label="Undo", accelerator="Ctrl+Z",
                       command=self._safe("do_undo"))
        me.add_command(label="Redo", accelerator="Ctrl+Y",
                       command=self._safe("do_redo"))
        me.add_separator()
        me.add_command(label="Select All", accelerator="Ctrl+A",
                       command=self._safe("select_all_pages"))
        me.add_command(label="Deselect All",
                       command=self._safe("deselect_all_pages"))
        me.add_separator()
        me.add_command(label="Duplicate Selected",
                       command=self._safe("duplicate_selected"))
        me.add_command(label="Delete Selected", accelerator="Del",
                       command=self._safe("delete_selected"))

        # Page ------------------------------------------------------------
        mp = mk("Page")
        mp.add_command(label="Insert Blank Page",
                       command=self._safe("insert_blank"))
        mp.add_command(label="Reverse Page Order",
                       command=self._safe("reverse_pages"))
        mp.add_separator()
        mp.add_command(label="Rotate All CW",
                       command=lambda: self._safe("rotate_all_pages")(90))
        mp.add_command(label="Rotate All CCW",
                       command=lambda: self._safe("rotate_all_pages")(-90))
        mp.add_command(label="Reset Orientations",
                       command=self._safe("reset_all_orient"))
        mp.add_separator()
        mp.add_command(label="Include All",
                       command=lambda: self._safe("set_all_include")(True))
        mp.add_command(label="Exclude All",
                       command=lambda: self._safe("set_all_include")(False))
        mp.add_command(label="Select Odd Pages",
                       command=lambda: self._safe("select_odd_even")("odd"))
        mp.add_command(label="Select Even Pages",
                       command=lambda: self._safe("select_odd_even")("even"))

        # Tools -----------------------------------------------------------
        mt = mk("Tools")
        mt.add_command(label="Add Text Annotation…",
                       command=self._safe("add_text_annotation"))
        mt.add_command(label="Add Image Stamp…",
                       command=self._safe("add_stamp_dialog"))
        mt.add_command(label="Redact Region…",
                       command=self._safe("redact_dialog"))
        mt.add_separator()
        mt.add_command(label="Crop Margins…",
                       command=self._safe("crop_margins_dialog"))
        mt.add_command(label="Resize Pages…",
                       command=self._safe("resize_pages_dialog"))
        mt.add_command(label="Header / Footer…",
                       command=self._safe("header_footer_dialog"))
        mt.add_separator()
        mt.add_command(label="Run OCR…",
                       command=self._safe("ocr_dialog"))
        mt.add_command(label="Find & Replace Text…",
                       command=self._safe("find_replace_dialog"))
        mt.add_command(label="Compare Pages…",
                       command=self._safe("compare_pages_dialog"))
        mt.add_command(label="Page Inspector…",
                       command=self._safe("page_inspector_dialog"))
        mt.add_separator()
        mt.add_command(label="Encrypt PDF…",
                       command=self._safe("encryption_dialog"))
        mt.add_command(label="Unlock Password PDF…",
                       command=self._safe("unlock_pdf_dialog"))
        mt.add_separator()
        mt.add_command(label="Add Bookmark…",
                       command=self._safe("add_bookmark_dialog"))
        mt.add_command(label="Manage Bookmarks…",
                       command=self._safe("bookmarks_dialog"))

        # Output ----------------------------------------------------------
        mo = mk("Output")
        mo.add_command(label="Output Options…",
                       command=self._safe("show_output_options"))
        mo.add_command(label="Document Metadata…",
                       command=self._safe("show_metadata_dialog"))

        # View ------------------------------------------------------------
        mv = mk("View")
        mv.add_command(label="Toggle Theme", accelerator="Ctrl+T",
                       command=self._invoke_toggle_theme)
        mv.add_separator()
        mv.add_command(label="Zoom In", accelerator="Ctrl+=",
                       command=self._safe("_zoom_in"))
        mv.add_command(label="Zoom Out", accelerator="Ctrl+-",
                       command=self._safe("_zoom_out"))
        mv.add_command(label="Fit Preview", accelerator="Ctrl+0",
                       command=self._safe("_zoom_fit"))

        # Help ------------------------------------------------------------
        mh = mk("Help")
        mh.add_command(label="Keyboard Shortcuts", accelerator="F1",
                       command=self._safe("show_shortcuts"))

    def refresh_recent_menu(self, recent):
        self._recent_menu.delete(0, "end")
        if not recent:
            self._recent_menu.add_command(label="(no recent files)",
                                          state="disabled")
            return
        for path in recent:
            label = f"  {os.path.basename(path)}   ·   {path}"
            if len(label) > 70:
                label = label[:67] + "…"
            self._recent_menu.add_command(
                label=label,
                command=lambda p=path: self._safe("_open_path")(p))
        self._recent_menu.add_separator()
        self._recent_menu.add_command(label="Clear list",
                                      command=self._clear_recent)

    def _clear_recent(self):
        # uses the same JSON file as the backend if present
        try:
            from pathlib import Path
            for name in ("pdf_studio_recent.json", ".pdf_studio_recent.json"):
                p = Path.home() / name
                if p.exists():
                    p.unlink()
        except Exception:
            pass
        self.refresh_recent_menu([])

    # ───────────────────────── MAIN TOOLBAR ──────────────────────────────────

    def _build_toolbar(self):
        tb = tk.Frame(self.root, bg=C["toolbar"])
        tb.grid(row=1, column=0, sticky="ew")
        tb.columnconfigure(0, weight=1)
        self._toolbar = tb

        inner = tk.Frame(tb, bg=C["toolbar"])
        inner.grid(row=0, column=0, sticky="w", padx=10, pady=8)

        # Group: FILE
        self._tb_group_label(inner, "FILE")
        _HoverButton(inner, glyph="◱", label="Open",
                     command=self._safe("browse_file"),
                     tooltip="Open PDF  (Ctrl+O)").pack(side="left", padx=2)
        _HoverButton(inner, glyph="+", label="Merge",
                     command=self._safe("merge_pdf"),
                     tooltip="Append another PDF").pack(side="left", padx=2)
        _HoverButton(inner, glyph="⌸", label="Images",
                     command=self._safe("import_images"),
                     tooltip="Import images as pages"
                     ).pack(side="left", padx=2)
        _HoverButton(inner, glyph="▼", label="Save",
                     command=self._safe("save_pdf"),
                     style="accent",
                     tooltip="Save output PDF  (Ctrl+S)"
                     ).pack(side="left", padx=2)

        _divider(inner)

        # Group: HISTORY
        self._tb_group_label(inner, "HISTORY")
        self._undo_btn = _HoverButton(
            inner, glyph="↶", label="Undo",
            command=self._safe("do_undo"),
            tooltip="Undo  (Ctrl+Z)")
        self._undo_btn.pack(side="left", padx=2)
        self._undo_btn.set_enabled(False)
        self._redo_btn = _HoverButton(
            inner, glyph="↷", label="Redo",
            command=self._safe("do_redo"),
            tooltip="Redo  (Ctrl+Y)")
        self._redo_btn.pack(side="left", padx=2)
        self._redo_btn.set_enabled(False)

        _divider(inner)

        # Group: PAGES
        self._tb_group_label(inner, "PAGES")
        _HoverButton(inner, glyph="◻", label="Blank",
                     command=self._safe("insert_blank"),
                     tooltip="Insert blank page").pack(side="left", padx=2)
        _HoverButton(inner, glyph="⎘", label="Duplicate",
                     command=self._safe("duplicate_selected"),
                     tooltip="Duplicate selected").pack(side="left", padx=2)
        _HoverButton(inner, glyph="⌫", label="Delete",
                     command=self._safe("delete_selected"),
                     style="danger",
                     tooltip="Delete selected  (Del)"
                     ).pack(side="left", padx=2)
        _HoverButton(inner, glyph="⇅", label="Reverse",
                     command=self._safe("reverse_pages"),
                     tooltip="Reverse order").pack(side="left", padx=2)

        _divider(inner)

        # Group: ROTATE
        self._tb_group_label(inner, "ROTATE")
        _HoverButton(
            inner, glyph="↺",
            command=lambda: self._safe("rotate_all_pages")(-90),
            tooltip="Rotate all 90° CCW", compact=True
        ).pack(side="left", padx=2)
        _HoverButton(
            inner, glyph="↻",
            command=lambda: self._safe("rotate_all_pages")(90),
            tooltip="Rotate all 90° CW", compact=True
        ).pack(side="left", padx=2)
        _HoverButton(
            inner, glyph="⟲", label="Reset",
            command=self._safe("reset_all_orient"),
            tooltip="Reset all orientations", compact=True
        ).pack(side="left", padx=2)

        _divider(inner)

        # Group: TOOLS
        self._tb_group_label(inner, "TOOLS")
        _HoverButton(inner, glyph="✎", label="Annotate",
                     command=self._safe("add_text_annotation"),
                     tooltip="Add text annotation"
                     ).pack(side="left", padx=2)
        _HoverButton(inner, glyph="▧", label="Redact",
                     command=self._safe("redact_dialog"),
                     tooltip="Redact region").pack(side="left", padx=2)
        _HoverButton(inner, glyph="❖", label="Watermark",
                     command=self._safe("show_output_options"),
                     tooltip="Watermark / output options"
                     ).pack(side="left", padx=2)
        _HoverButton(inner, glyph="◉", label="OCR",
                     command=self._safe("ocr_dialog"),
                     tooltip="Run OCR").pack(side="left", padx=2)
        _HoverButton(inner, glyph="⚿", label="Encrypt",
                     command=self._safe("encryption_dialog"),
                     tooltip="Password protect").pack(side="left", padx=2)
        _HoverButton(inner, glyph="⇆", label="Compare",
                     command=self._safe("compare_pages_dialog"),
                     tooltip="Compare two pages side by side"
                     ).pack(side="left", padx=2)

        _divider(inner)

        # Group: BATCH / META
        self._tb_group_label(inner, "BATCH")
        _HoverButton(inner, glyph="⚙", label="Options",
                     command=self._safe("show_output_options"),
                     tooltip="Output options").pack(side="left", padx=2)
        _HoverButton(inner, glyph="🏷", label="Meta",
                     command=self._safe("show_metadata_dialog"),
                     tooltip="Edit metadata").pack(side="left", padx=2)
        _HoverButton(inner, glyph="▶", label="Batch",
                     command=self._safe("batch_process_dialog"),
                     tooltip="Batch process folder"
                     ).pack(side="left", padx=2)

        # bottom underline
        tk.Frame(tb, bg=C["border"], height=1).grid(
            row=1, column=0, sticky="ew")

    def _tb_group_label(self, parent, text):
        tk.Label(parent, text=text, bg=C["toolbar"], fg=C["fg_dim"],
                 font=(self._f_ui, 8, "bold")
                 ).pack(side="left", padx=(2, 6))

    # ───────────────────────── SUB-TOOLBAR (search / range) ──────────────────

    def _build_sub_toolbar_into(self, parent):
        # Use pack so this is compatible with hosts that pack other widgets
        # (e.g. the PanedWindow) into the same `parent` container.
        bar = tk.Frame(parent, bg=C["panel_alt"], height=52,
                       highlightthickness=0)
        bar.pack(side="top", fill="x")
        bar.pack_propagate(False)
        bar.columnconfigure(3, weight=1)
        self._subtoolbar = bar

        # Search -------------------------------------------------
        sf = tk.Frame(bar, bg=C["elevated"], bd=0,
                      highlightthickness=1,
                      highlightbackground=C["border"])
        sf.grid(row=0, column=0, padx=(14, 6), pady=10, sticky="w")
        tk.Label(sf, text="⌕", bg=C["elevated"], fg=C["fg_dim"],
                 font=(self._f_ui, 12), padx=8).pack(side="left")
        e = tk.Entry(sf, textvariable=self.search_var, bd=0,
                     bg=C["elevated"], fg=C["fg"],
                     insertbackground=C["accent"],
                     font=(self._f_ui, 10), width=22,
                     highlightthickness=0, relief="flat")
        e.pack(side="left", ipady=6, padx=(0, 10))
        _Tooltip(e, "Filter pages by filename or page number")

        # Range ops ----------------------------------------------
        range_frame = tk.Frame(bar, bg=C["panel_alt"])
        range_frame.grid(row=0, column=1, padx=(8, 6), pady=10, sticky="w")

        tk.Label(range_frame, text="RANGE",
                 bg=C["panel_alt"], fg=C["fg_dim"],
                 font=(self._f_ui, 8, "bold")).pack(side="left", padx=(0, 6))

        rf = tk.Frame(range_frame, bg=C["elevated"],
                      highlightthickness=1,
                      highlightbackground=C["border"])
        rf.pack(side="left")
        self.range_entry = tk.Entry(
            rf, textvariable=self.range_var, bd=0, bg=C["elevated"],
            fg=C["fg"], insertbackground=C["accent"],
            font=(self._f_mono, 10), width=14,
            highlightthickness=0, relief="flat")
        self.range_entry.pack(side="left", ipady=6, padx=8)
        _Tooltip(self.range_entry, "e.g.  1-5, 7, 10-12")

        _HoverButton(range_frame, glyph="✓",
                     command=lambda: self._safe("_apply_range")(True),
                     tooltip="Include range",
                     style="success", compact=True
                     ).pack(side="left", padx=2)
        _HoverButton(range_frame, glyph="✕",
                     command=lambda: self._safe("_apply_range")(False),
                     tooltip="Exclude range",
                     style="danger", compact=True
                     ).pack(side="left", padx=2)
        _HoverButton(range_frame, glyph="⎘",
                     command=self._safe("duplicate_range"),
                     tooltip="Duplicate range",
                     compact=True).pack(side="left", padx=2)
        _HoverButton(range_frame, glyph="⌫",
                     command=self._safe("delete_range"),
                     tooltip="Delete range",
                     compact=True).pack(side="left", padx=2)
        _HoverButton(range_frame, glyph="↻",
                     command=self._safe("orient_range_dialog"),
                     tooltip="Rotate range",
                     compact=True).pack(side="left", padx=2)

        # Odd / Even chips ---------------------------------------
        oe = tk.Frame(bar, bg=C["panel_alt"])
        oe.grid(row=0, column=2, padx=(6, 6), pady=10, sticky="w")
        _HoverButton(oe, label="Odd",
                     command=lambda: self._safe("select_odd_even")("odd"),
                     tooltip="Include odd pages only",
                     compact=True).pack(side="left", padx=2)
        _HoverButton(oe, label="Even",
                     command=lambda: self._safe("select_odd_even")("even"),
                     tooltip="Include even pages only",
                     compact=True).pack(side="left", padx=2)
        _HoverButton(oe, label="All",
                     command=lambda: self._safe("set_all_include")(True),
                     compact=True).pack(side="left", padx=2)
        _HoverButton(oe, label="None",
                     command=lambda: self._safe("set_all_include")(False),
                     compact=True).pack(side="left", padx=2)

        # Spacer -------------------------------------------------
        tk.Frame(bar, bg=C["panel_alt"]).grid(row=0, column=3, sticky="ew")

        # Go-to + thumb size (right)
        right = tk.Frame(bar, bg=C["panel_alt"])
        right.grid(row=0, column=4, padx=(6, 14), pady=10, sticky="e")

        tk.Label(right, text="GO TO",
                 bg=C["panel_alt"], fg=C["fg_dim"],
                 font=(self._f_ui, 8, "bold")).pack(side="left", padx=(0, 6))
        gf = tk.Frame(right, bg=C["elevated"],
                      highlightthickness=1,
                      highlightbackground=C["border"])
        gf.pack(side="left", padx=(0, 10))
        ge = tk.Entry(gf, textvariable=self.goto_var, bd=0,
                      bg=C["elevated"], fg=C["fg"],
                      insertbackground=C["accent"],
                      font=(self._f_mono, 10), width=5,
                      highlightthickness=0, relief="flat",
                      justify="center")
        ge.pack(side="left", ipady=6, padx=6)
        ge.bind("<Return>", lambda _e: self._safe("_goto_page")())
        _HoverButton(gf, glyph="→",
                     command=self._safe("_goto_page"),
                     tooltip="Jump to page", compact=True
                     ).pack(side="left", padx=(0, 2))

        tk.Label(right, text="SIZE",
                 bg=C["panel_alt"], fg=C["fg_dim"],
                 font=(self._f_ui, 8, "bold")).pack(side="left", padx=(6, 6))
        self._thumb_scale = tk.Scale(
            right, from_=60, to=180, orient="horizontal",
            variable=self.thumb_size_var, showvalue=False,
            length=90, bg=C["panel_alt"], troughcolor=C["elevated"],
            fg=C["fg"], activebackground=C["accent"],
            highlightthickness=0, bd=0, sliderlength=14, sliderrelief="flat",
            command=lambda v: self._safe("_on_thumb_size_change")(v))
        self._thumb_scale.pack(side="left")

        # underline
        tk.Frame(parent, bg=C["border"], height=1).pack(side="top", fill="x")

    # ───────────────────────── TTK STYLE ─────────────────────────────────────

    def _apply_ttk_style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "TCombobox",
            fieldbackground=C["elevated"], background=C["elevated"],
            foreground=C["fg"], borderwidth=0, arrowsize=12,
            selectbackground=C["accent"], selectforeground=C["fg_on_accent"])
        style.map("TCombobox",
                  fieldbackground=[("readonly", C["elevated"])],
                  background=[("readonly", C["elevated"])],
                  foreground=[("readonly", C["fg"])])

        style.configure("Studio.Horizontal.TProgressbar",
                        troughcolor=C["panel_alt"],
                        background=C["accent"],
                        bordercolor=C["panel_alt"],
                        lightcolor=C["accent"],
                        darkcolor=C["accent_hover"])

        style.configure("TSeparator", background=C["border"])
        style.configure("Vertical.TScrollbar",
                        background=C["scroll_thumb"],
                        troughcolor=C["scroll_trough"],
                        bordercolor=C["panel"],
                        arrowcolor=C["fg_muted"],
                        lightcolor=C["scroll_thumb"],
                        darkcolor=C["scroll_thumb"])
        style.map("Vertical.TScrollbar",
                  background=[("active", C["scroll_hover"])])

    # ───────────────────────── LIST PANEL (page rows) ────────────────────────

    def _build_list_panel(self):
        wrap = tk.Frame(self.pane, bg=C["panel"])
        wrap.columnconfigure(0, weight=1)
        wrap.rowconfigure(1, weight=1)
        self.pane.add(wrap, stretch="always", minsize=420, width=560)

        # Header strip
        head = tk.Frame(wrap, bg=C["panel"], height=36)
        head.grid(row=0, column=0, sticky="ew")
        head.grid_propagate(False)
        tk.Label(head, text="PAGES",
                 bg=C["panel"], fg=C["fg_dim"],
                 font=(self._f_display, 9, "bold")
                 ).pack(side="left", padx=16, pady=8)

        self._count_lbl = tk.Label(
            head, text="0 pages", bg=C["panel"], fg=C["fg_muted"],
            font=(self._f_mono, 9))
        self._count_lbl.pack(side="left", pady=8)

        # select-toggle icons
        right_hdr = tk.Frame(head, bg=C["panel"])
        right_hdr.pack(side="right", padx=10)
        _HoverButton(right_hdr, glyph="☑",
                     command=self._safe("select_all_pages"),
                     tooltip="Select all  (Ctrl+A)",
                     compact=True).pack(side="left", padx=2)
        _HoverButton(right_hdr, glyph="☐",
                     command=self._safe("deselect_all_pages"),
                     tooltip="Deselect all",
                     compact=True).pack(side="left", padx=2)

        tk.Frame(wrap, bg=C["border"], height=1).grid(
            row=0, column=0, sticky="sew")

        # Scrollable rows
        body = tk.Frame(wrap, bg=C["panel"])
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)

        self.list_canvas = tk.Canvas(
            body, bg=C["panel"], highlightthickness=0, bd=0)
        self.list_canvas.grid(row=0, column=0, sticky="nsew")

        sb = ttk.Scrollbar(body, orient="vertical",
                           command=self.list_canvas.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.list_canvas.configure(yscrollcommand=sb.set)

        self.rows_frame = tk.Frame(self.list_canvas, bg=C["panel"])
        self._rows_win = self.list_canvas.create_window(
            (0, 0), window=self.rows_frame, anchor="nw")

        def _resize_rows(event):
            self.list_canvas.itemconfigure(self._rows_win, width=event.width)
        self.list_canvas.bind("<Configure>", _resize_rows)

        # mouse wheel scroll
        def _wheel(e):
            delta = -1 if (getattr(e, "delta", 0) > 0 or
                           getattr(e, "num", 0) == 4) else 1
            self.list_canvas.yview_scroll(delta, "units")
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.list_canvas.bind_all(seq, _wheel, add="+")

        # Empty-state hint
        self._empty_hint = tk.Frame(self.rows_frame, bg=C["panel"])
        tk.Label(self._empty_hint, text="⎙",
                 bg=C["panel"], fg=C["fg_dim"],
                 font=(self._f_display, 42)
                 ).pack(pady=(60, 12))
        tk.Label(self._empty_hint,
                 text="Drop a PDF to begin",
                 bg=C["panel"], fg=C["fg"],
                 font=(self._f_display, 15, "bold")).pack()
        tk.Label(self._empty_hint,
                 text="or press  Ctrl+O  to open one",
                 bg=C["panel"], fg=C["fg_muted"],
                 font=(self._f_ui, 10)).pack(pady=(4, 2))
        _HoverButton(self._empty_hint, label="Open PDF", glyph="◱",
                     command=self._safe("browse_file"),
                     style="accent").pack(pady=18)
        self._empty_hint.pack(fill="x", pady=40)

    # ───────────────────────── PREVIEW PANEL ─────────────────────────────────

    def _build_preview_panel(self):
        wrap = tk.Frame(self.pane, bg=C["preview_bg"])
        wrap.columnconfigure(0, weight=1)
        wrap.rowconfigure(1, weight=1)
        self.pane.add(wrap, stretch="always", minsize=380, width=720)

        # Preview toolbar
        ptb = tk.Frame(wrap, bg=C["panel_alt"], height=40)
        ptb.grid(row=0, column=0, sticky="ew")
        ptb.grid_propagate(False)

        tk.Label(ptb, text="PREVIEW",
                 bg=C["panel_alt"], fg=C["fg_dim"],
                 font=(self._f_display, 9, "bold")
                 ).pack(side="left", padx=16, pady=10)

        info_lbl = tk.Label(
            ptb, textvariable=self.preview_info_var,
            bg=C["panel_alt"], fg=C["fg"], font=(self._f_ui, 10))
        info_lbl.pack(side="left", pady=10)

        right = tk.Frame(ptb, bg=C["panel_alt"])
        right.pack(side="right", padx=10)

        _HoverButton(right, glyph="◀", command=self._safe("_preview_prev"),
                     tooltip="Previous page  (←)",
                     compact=True).pack(side="left", padx=2)
        _HoverButton(right, glyph="▶", command=self._safe("_preview_next"),
                     tooltip="Next page  (→)",
                     compact=True).pack(side="left", padx=2)
        _divider(right, "vertical", 6)
        _HoverButton(right, glyph="−", command=self._safe("_zoom_out"),
                     tooltip="Zoom out  (Ctrl+-)",
                     compact=True).pack(side="left", padx=2)

        self.zoom_lbl = tk.Label(
            right, textvariable=self.zoom_var, bg=C["elevated"], fg=C["fg"],
            font=(self._f_mono, 9, "bold"), padx=10, pady=4,
            highlightthickness=1, highlightbackground=C["border"])
        self.zoom_lbl.pack(side="left", padx=2)

        _HoverButton(right, glyph="+", command=self._safe("_zoom_in"),
                     tooltip="Zoom in  (Ctrl+=)",
                     compact=True).pack(side="left", padx=2)
        _HoverButton(right, glyph="⊡", command=self._safe("_zoom_fit"),
                     tooltip="Fit preview  (Ctrl+0)",
                     compact=True).pack(side="left", padx=2)

        tk.Frame(wrap, bg=C["border"], height=1).grid(
            row=0, column=0, sticky="sew")

        # Canvas
        self.preview_canvas = tk.Canvas(
            wrap, bg=C["preview_bg"], highlightthickness=0, bd=0)
        self.preview_canvas.grid(row=1, column=0, sticky="nsew")

        # Bindings delegated to backend handlers
        self.preview_canvas.bind("<Configure>",
                                 self._safe("_on_preview_resize"))
        self.preview_canvas.bind("<Button-1>",
                                 self._safe("_on_preview_click"))
        self.preview_canvas.bind("<MouseWheel>",
                                 self._safe("_on_preview_scroll"))
        self.preview_canvas.bind("<Button-4>",
                                 lambda e: self._safe("_preview_prev")())
        self.preview_canvas.bind("<Button-5>",
                                 lambda e: self._safe("_preview_next")())
        self.preview_canvas.bind("<Control-MouseWheel>",
                                 self._safe("_on_preview_ctrl_scroll"))

        # Footer
        foot = tk.Frame(wrap, bg=C["panel_alt"], height=28)
        foot.grid(row=2, column=0, sticky="ew")
        foot.grid_propagate(False)
        self.prev_foot_lbl = tk.Label(
            foot, text="Click a thumbnail to preview",
            bg=C["panel_alt"], fg=C["fg_muted"],
            font=(self._f_ui, 9))
        self.prev_foot_lbl.pack(side="left", padx=16, pady=6)

    # ───────────────────────── STATUS BAR ────────────────────────────────────

    def _build_statusbar(self):
        bar = tk.Frame(self.root, bg=C["statusbar"], height=28)
        bar.grid(row=3, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.columnconfigure(1, weight=1)
        self._statusbar = bar

        # accent stripe on left
        tk.Frame(bar, bg=C["accent"], width=3).grid(
            row=0, column=0, sticky="ns")

        status = tk.Label(bar, textvariable=self.status_var,
                          bg=C["statusbar"], fg=C["fg"],
                          font=(self._f_ui, 9), anchor="w", padx=12)
        status.grid(row=0, column=1, sticky="ew")

        self.progress = ttk.Progressbar(
            bar, mode="indeterminate", length=130,
            style="Studio.Horizontal.TProgressbar")
        self.progress.grid(row=0, column=2, padx=6, pady=6)
        self.progress.grid_remove()

        autosave = tk.Label(bar, textvariable=self.autosave_var,
                            bg=C["statusbar"], fg=C["accent2"],
                            font=(self._f_mono, 9), padx=12)
        autosave.grid(row=0, column=3)

        tk.Label(bar, text="PDF STUDIO v4",
                 bg=C["statusbar"], fg=C["fg_dim"],
                 font=(self._f_mono, 8, "bold"), padx=14
                 ).grid(row=0, column=4)

    # ───────────────────────── KEY BINDINGS ──────────────────────────────────

    def _bind_global_keys(self):
        r = self.root
        r.bind("<Control-o>", lambda _e: self._safe("browse_file")())
        r.bind("<Control-s>", lambda _e: self._safe("save_pdf")())
        r.bind("<Control-z>", lambda _e: self._safe("do_undo")())
        r.bind("<Control-y>", lambda _e: self._safe("do_redo")())
        r.bind("<Control-a>", lambda _e: self._safe("select_all_pages")())
        r.bind("<Control-t>", lambda _e: self._invoke_toggle_theme())
        r.bind("<Delete>",    lambda _e: self._safe("delete_selected")())
        r.bind("<Control-equal>", lambda _e: self._safe("_zoom_in")())
        r.bind("<Control-plus>",  lambda _e: self._safe("_zoom_in")())
        r.bind("<Control-minus>", lambda _e: self._safe("_zoom_out")())
        r.bind("<Control-0>",     lambda _e: self._safe("_zoom_fit")())
        r.bind("<Left>",  lambda _e: self._safe("_preview_prev")())
        r.bind("<Right>", lambda _e: self._safe("_preview_next")())
        r.bind("<F1>",    lambda _e: self._safe("show_shortcuts")())

    # ───────────────────────── UNDO/REDO LABELS ──────────────────────────────

    def update_undo_redo(self, can_undo, can_redo, undo_desc, redo_desc):
        self._undo_btn.set_enabled(can_undo)
        self._redo_btn.set_enabled(can_redo)
        self._undo_btn.set_text("Undo" if not undo_desc else "Undo")
        self._redo_btn.set_text("Redo" if not redo_desc else "Redo")
        if hasattr(self, "_undo_btn") and undo_desc:
            try:
                # Tooltip refresh
                pass
            except Exception:
                pass

    # ───────────────────────── PAGE ROW RENDER ───────────────────────────────

    def clear_page_rows(self):
        for w in list(self.rows_frame.winfo_children()):
            if w is self._empty_hint:
                continue
            w.destroy()
        if hasattr(self, "_empty_hint"):
            self._empty_hint.pack_forget()
        # update header count
        if hasattr(self, "_count_lbl"):
            try:
                n_total = len(self.pages)
                n_in = sum(1 for r in self.pages if r.included.get())
                self._count_lbl.config(
                    text=f"{n_in}/{n_total} included")
            except Exception:
                pass

    def _show_empty_if_needed(self):
        if not getattr(self, "pages", None):
            self._empty_hint.pack(fill="x", pady=40)

    def add_page_row(self, *, index, page_num, is_included, orig_orient,
                     rotation_deg, is_previewed, is_selected, thumb_img,
                     on_thumb_click, on_rotate_cw, on_rotate_ccw,
                     on_duplicate, on_delete, on_move_up, on_move_down,
                     on_annotate, on_redact, on_include_toggle,
                     on_right_click, on_row_click, on_row_ctrl_click,
                     on_row_shift_click, on_drag_start, on_drag_motion,
                     on_drag_release):
        """Build a page row and return it. The backend attaches attributes
        `_thumb_label`, `_rb_frame`, `_rot_value_lbl` and uses `_row_widget`.
        """
        # Resolve row colors
        base_bg = C["row_even"] if index % 2 == 0 else C["row_odd"]
        if not is_included:
            base_bg = C["excluded"]
        hover_bg = C["elevated_hover"]
        sel_bg = C["elevated_sel"]

        current_bg = sel_bg if (is_selected or is_previewed) else base_bg

        # Outer row (to host left accent bar + body)
        row = tk.Frame(self.rows_frame, bg=current_bg,
                       highlightthickness=0, bd=0)
        row.pack(fill="x", padx=10, pady=4)

        # Left accent strip — shows previewed state
        strip_color = C["accent"] if is_previewed else (
            C["accent2"] if is_selected else current_bg)
        strip = tk.Frame(row, bg=strip_color, width=3)
        strip.pack(side="left", fill="y")

        # Main card
        card = tk.Frame(row, bg=current_bg, bd=0, highlightthickness=1,
                        highlightbackground=C["border"])
        card.pack(side="left", fill="both", expand=True)

        # Drag handle
        handle = tk.Label(card, text="⋮⋮", bg=current_bg, fg=C["fg_dim"],
                          font=(self._f_mono, 12), cursor="fleur", padx=6)
        handle.pack(side="left", padx=(6, 4), pady=6)
        handle.bind("<Button-1>", on_drag_start)
        handle.bind("<B1-Motion>", on_drag_motion)
        handle.bind("<ButtonRelease-1>", on_drag_release)

        # Include toggle (custom checkbox)
        cb_val = "●" if is_included else "○"
        cb_fg = C["accent"] if is_included else C["fg_dim"]
        cb = tk.Label(card, text=cb_val, bg=current_bg, fg=cb_fg,
                      font=(self._f_mono, 14), cursor="hand2", padx=4)
        cb.pack(side="left")
        cb.bind("<Button-1>", lambda _e: on_include_toggle())
        _Tooltip(cb, "Include / exclude in output")

        # Thumbnail wrapper
        thumb_wrap = tk.Frame(card, bg=C["shadow"],
                              highlightthickness=1,
                              highlightbackground=C["border_strong"])
        thumb_wrap.pack(side="left", padx=(8, 14), pady=8)

        thumb_lbl = tk.Label(thumb_wrap, bg="#FFFFFF", bd=0,
                             highlightthickness=0, cursor="hand2")
        if thumb_img is not None:
            thumb_lbl.configure(image=thumb_img)
        else:
            # loading placeholder
            thumb_lbl.configure(text="…", fg=C["fg_dim"], bg=C["elevated"],
                                font=(self._f_ui, 14),
                                width=8, height=6)
        thumb_lbl.pack(padx=0, pady=0)
        thumb_lbl.bind("<Button-1>", lambda _e: on_thumb_click())
        thumb_lbl.bind("<Double-Button-1>", lambda _e: on_thumb_click())

        # Info block (middle)
        info = tk.Frame(card, bg=current_bg)
        info.pack(side="left", fill="y", pady=8)

        # page number big
        page_row = tk.Frame(info, bg=current_bg)
        page_row.pack(anchor="w")
        tk.Label(page_row, text=f"{page_num:02d}",
                 bg=current_bg, fg=C["fg"],
                 font=(self._f_mono, 22, "bold")).pack(side="left")
        tk.Label(page_row, text="  /  page",
                 bg=current_bg, fg=C["fg_dim"],
                 font=(self._f_ui, 9)).pack(side="left", padx=(2, 0),
                                            pady=(10, 0))

        # badges row
        badge_row = tk.Frame(info, bg=current_bg)
        badge_row.pack(anchor="w", pady=(4, 0))

        self._badge(badge_row, orig_orient.upper(),
                    C["info"] if orig_orient == "Landscape" else C["accent2"])

        rb_frame = tk.Frame(badge_row, bg=current_bg)
        rb_frame.pack(side="left", padx=(6, 0))
        deg = int(rotation_deg) % 360
        rot_label = self._format_rotation(deg)
        rot_chip = tk.Frame(
            rb_frame, bg=C["elevated"],
            highlightthickness=1, highlightbackground=C["border_strong"])
        rot_chip.pack(side="left")
        tk.Label(rot_chip, text="↻", bg=C["elevated"], fg=C["accent"],
                 font=(self._f_ui, 9)
                 ).pack(side="left", padx=(8, 2))
        rot_value_lbl = tk.Label(
            rot_chip, text=rot_label, bg=C["elevated"], fg=C["fg"],
            font=(self._f_mono, 9, "bold"), pady=3)
        rot_value_lbl.pack(side="left", padx=(0, 10))

        if not is_included:
            tk.Label(badge_row, text="EXCLUDED",
                     bg=C["excluded_tint"], fg=C["danger"],
                     font=(self._f_ui, 8, "bold"), padx=8, pady=2
                     ).pack(side="left", padx=(6, 0))

        if is_previewed:
            tk.Label(badge_row, text="▶ PREVIEWING",
                     bg=C["accent"], fg=C["fg_on_accent"],
                     font=(self._f_ui, 8, "bold"), padx=8, pady=2
                     ).pack(side="left", padx=(6, 0))

        # Actions (right side)
        actions = tk.Frame(card, bg=current_bg)
        actions.pack(side="right", padx=10, pady=8)

        act_row1 = tk.Frame(actions, bg=current_bg)
        act_row1.pack(anchor="e")
        _HoverButton(act_row1, glyph="↺",
                     command=lambda: on_rotate_ccw(),
                     tooltip="Rotate 90° CCW",
                     compact=True).pack(side="left", padx=1)
        _HoverButton(act_row1, glyph="↻",
                     command=lambda: on_rotate_cw(),
                     tooltip="Rotate 90° CW",
                     compact=True).pack(side="left", padx=1)
        _HoverButton(act_row1, glyph="⎘",
                     command=lambda: on_duplicate(),
                     tooltip="Duplicate page",
                     compact=True).pack(side="left", padx=1)
        _HoverButton(act_row1, glyph="⌫",
                     command=lambda: on_delete(),
                     tooltip="Delete page",
                     style="danger",
                     compact=True).pack(side="left", padx=1)

        act_row2 = tk.Frame(actions, bg=current_bg)
        act_row2.pack(anchor="e", pady=(4, 0))
        _HoverButton(act_row2, glyph="▲",
                     command=lambda: on_move_up(),
                     tooltip="Move up",
                     compact=True).pack(side="left", padx=1)
        _HoverButton(act_row2, glyph="▼",
                     command=lambda: on_move_down(),
                     tooltip="Move down",
                     compact=True).pack(side="left", padx=1)
        _HoverButton(act_row2, glyph="✎",
                     command=lambda: on_annotate(),
                     tooltip="Add annotation",
                     compact=True).pack(side="left", padx=1)
        _HoverButton(act_row2, glyph="▧",
                     command=lambda: on_redact(),
                     tooltip="Redact region",
                     compact=True).pack(side="left", padx=1)

        # Row-level events
        for w in (row, card, info, badge_row, page_row):
            w.bind("<Button-1>", on_row_click)
            w.bind("<Control-Button-1>", on_row_ctrl_click)
            w.bind("<Shift-Button-1>", on_row_shift_click)
            w.bind("<Button-3>", on_right_click)
            w.bind("<Button-2>", on_right_click)

        # Hover highlight
        def _hover_in(_e=None):
            if not is_previewed and not is_selected:
                card.configure(bg=hover_bg)
                handle.configure(bg=hover_bg)
                cb.configure(bg=hover_bg)
                info.configure(bg=hover_bg)
                page_row.configure(bg=hover_bg)
                badge_row.configure(bg=hover_bg)
                actions.configure(bg=hover_bg)
                for child in info.winfo_children():
                    if isinstance(child, tk.Label):
                        child.configure(bg=hover_bg)

        def _hover_out(_e=None):
            if not is_previewed and not is_selected:
                card.configure(bg=base_bg)
                handle.configure(bg=base_bg)
                cb.configure(bg=base_bg)
                info.configure(bg=base_bg)
                page_row.configure(bg=base_bg)
                badge_row.configure(bg=base_bg)
                actions.configure(bg=base_bg)
                for child in info.winfo_children():
                    if isinstance(child, tk.Label):
                        child.configure(bg=base_bg)

        card.bind("<Enter>", _hover_in)
        card.bind("<Leave>", _hover_out)

        # Stash refs for backend
        row._thumb_label = thumb_lbl
        row._rb_frame = rb_frame
        row._rot_value_lbl = rot_value_lbl
        return row

    def _badge(self, parent, text, color):
        f = tk.Frame(parent, bg=parent.cget("bg"))
        f.pack(side="left")
        tk.Label(
            f, text=text, bg=parent.cget("bg"), fg=color,
            font=(self._f_ui, 8, "bold"),
            highlightthickness=1, highlightbackground=color,
            padx=6, pady=2
        ).pack()
        return f

    @staticmethod
    def _format_rotation(deg):
        deg = int(deg) % 360
        if deg == 0:
            return "  0°"
        if deg == 90:
            return " 90° CW"
        if deg == 180:
            return "180°"
        if deg == 270:
            return " 90° CCW"
        return f"{deg}°"

    # ───────────────────────── INTERNAL UTILITIES ────────────────────────────

    def _invoke_toggle_theme(self):
        # flip palette & delegate to backend rebuild
        new_dark = not self._dark_var.get()
        self._dark_var.set(new_dark)
        _set_palette(new_dark)
        if hasattr(self, "_toggle_theme"):
            try:
                self._toggle_theme()
            except Exception:
                pass
        self._restyle_static_chrome()

    def _restyle_static_chrome(self):
        """Re-apply palette to static chrome that doesn't rebuild itself."""
        try:
            self.root.configure(bg=C["bg"])
            if hasattr(self, "_titlebar"):
                self._titlebar.configure(bg=C["panel"])
            if hasattr(self, "_toolbar"):
                self._toolbar.configure(bg=C["toolbar"])
            if hasattr(self, "_statusbar"):
                self._statusbar.configure(bg=C["statusbar"])
            self._apply_ttk_style()
        except Exception:
            pass

    def _safe(self, name):
        """Return a callable that resolves the named method at call-time.

        Some method names start with '_' and must be callable via menus.
        If the backend defines the method, we call it; otherwise a no-op.
        """
        def caller(*args, **kwargs):
            fn = getattr(self, name, None)
            if callable(fn):
                return fn(*args, **kwargs)
        return caller


# ─────────────────────────────────────────────────────────────────────────────
#  SMOKE-TEST ENTRY (optional; lets you eyeball the shell with no backend)
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    class _Dummy(PDFStudioUI):
        def __init__(self, root):
            self.root = root
            root.title("PDF Studio v4 – UI preview")
            root.geometry("1280x760")
            # Required variables
            self.search_var = tk.StringVar()
            self.range_var = tk.StringVar()
            self.goto_var = tk.StringVar()
            self.autosave_var = tk.StringVar(value="")
            self.preview_info_var = tk.StringVar(value="No page selected")
            self.zoom_var = tk.StringVar(value="100%")
            self.thumb_size_var = tk.IntVar(value=90)
            self.status_var = tk.StringVar(value="UI preview — no backend.")
            self.pages = []

            root.configure(bg=C["bg"])
            root.columnconfigure(0, weight=1)
            root.rowconfigure(2, weight=1)

            self._build_titlebar()
            self._build_menubar()
            self._build_toolbar()
            self._apply_ttk_style()

            container = tk.Frame(root, bg=C["bg"])
            container.grid(row=2, column=0, sticky="nsew")
            self._build_sub_toolbar_into(container)

            self.pane = tk.PanedWindow(container, orient="horizontal",
                                       bg=C["border"], sashwidth=4,
                                       sashpad=0, relief="flat")
            self.pane.pack(fill="both", expand=True)
            self._build_list_panel()
            self._build_preview_panel()

            self._build_statusbar()
            self._bind_global_keys()

    root = tk.Tk()
    _Dummy(root)
    root.mainloop()

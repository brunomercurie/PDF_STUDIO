"""
preview_ui.py — stand-alone preview of the redesigned PDF Studio UI shell.

Run this from the project root:

    python preview_ui.py

It launches a dummy window that exercises the new UI only (no PDF backend).
Click the Open button / menus / toolbar — nothing will crash, you can
toggle themes (Ctrl+T), try hover states, tooltips, resize panes, etc.
To see fake page rows populated, scroll this file to `populate_demo_rows`.
"""

import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk, ImageDraw  # pip install Pillow

from UI.pdf_studio_ui import PDFStudioUI, C, _set_palette


# -----------------------------------------------------------------------------
# Fake PageRecord — just enough to satisfy add_page_row's callbacks.
# -----------------------------------------------------------------------------
class _FakeVar:
    def __init__(self, v):
        self._v = v

    def get(self):
        return self._v

    def set(self, v):
        self._v = v


class _FakeRec:
    def __init__(self, i):
        self.included = _FakeVar(True)
        self.orig_orient = "Landscape" if i % 3 == 0 else "Portrait"
        self.orientation = _FakeVar(0 if i % 2 == 0 else 90)
        self.is_blank = (i == 3)


# -----------------------------------------------------------------------------
class DemoApp(PDFStudioUI):
    def __init__(self, root):
        self.root = root
        root.title("PDF Studio v4 – UI Preview")
        root.geometry("1360x820")
        root.minsize(1100, 660)

        # All tk variables the shell expects
        self.search_var = tk.StringVar()
        self.range_var = tk.StringVar(value="1-3, 5")
        self.goto_var = tk.StringVar()
        self.autosave_var = tk.StringVar(value="💾 auto")
        self.preview_info_var = tk.StringVar(
            value="Page 2 of 8  •  90° CW  •  A4")
        self.zoom_var = tk.StringVar(value="125%")
        self.thumb_size_var = tk.IntVar(value=100)
        self.status_var = tk.StringVar(
            value="3/8 pages included  •  page 2 previewed")

        # dummy pages
        self.pages = [_FakeRec(i) for i in range(8)]

        root.configure(bg=C["bg"])
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)

        # Build chrome (same order PDFStudio uses)
        self._build_titlebar()
        self._build_menubar()
        self._build_toolbar()
        self._apply_ttk_style()

        container = tk.Frame(root, bg=C["bg"])
        container.grid(row=2, column=0, sticky="nsew")
        container.columnconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)
        self._build_sub_toolbar_into(container)

        self.pane = tk.PanedWindow(
            container, orient="horizontal", bg=C["border"],
            sashwidth=4, sashpad=0, relief="flat", opaqueresize=True)
        self.pane.pack(fill="both", expand=True)
        self._build_list_panel()
        self._build_preview_panel()

        self._build_statusbar()
        self._bind_global_keys()

        self.update_titlebar("/demo/annual-report-2025.pdf")
        self.refresh_recent_menu([
            "/demo/annual-report-2025.pdf",
            "/demo/contract_v2.pdf",
            "/demo/slide-deck.pdf",
        ])
        self.populate_demo_rows()

    # ── demo helpers ─────────────────────────────────────────────────────────
    def _make_thumb(self, page_num, orient):
        w, h = (140, 100) if orient == "Landscape" else (90, 120)
        img = Image.new("RGB", (w, h), "#FFFFFF")
        d = ImageDraw.Draw(img)
        d.rectangle([2, 2, w - 3, h - 3], outline="#C4BFAE", width=1)
        d.text((8, 8), f"Page", fill="#94909E")
        d.text((8, 20), f"{page_num:02d}", fill="#1F1F2E")
        for ln in range(4):
            d.line([(10, 48 + ln * 12), (w - 12, 48 + ln * 12)],
                   fill="#E6E0D4", width=1)
        return ImageTk.PhotoImage(img)

    def populate_demo_rows(self):
        self.clear_page_rows()
        self._thumbs = []  # keep refs alive
        for i, rec in enumerate(self.pages):
            thumb = self._make_thumb(i + 1, rec.orig_orient)
            self._thumbs.append(thumb)
            is_excluded_sample = (i == 4)
            if is_excluded_sample:
                rec.included.set(False)
            self.add_page_row(
                index=i, page_num=i + 1,
                is_included=rec.included.get(),
                orig_orient=rec.orig_orient,
                rotation_deg=rec.orientation.get(),
                is_previewed=(i == 1),
                is_selected=(i in (1, 2)),
                thumb_img=thumb,
                on_thumb_click=lambda i=i: self._demo(f"Preview page {i+1}"),
                on_rotate_cw=lambda i=i: self._demo(f"Rotate CW page {i+1}"),
                on_rotate_ccw=lambda i=i: self._demo(f"Rotate CCW page {i+1}"),
                on_duplicate=lambda i=i: self._demo(f"Duplicate page {i+1}"),
                on_delete=lambda i=i: self._demo(f"Delete page {i+1}"),
                on_move_up=lambda i=i: self._demo(f"Move up {i+1}"),
                on_move_down=lambda i=i: self._demo(f"Move down {i+1}"),
                on_annotate=lambda i=i: self._demo(f"Annotate {i+1}"),
                on_redact=lambda i=i: self._demo(f"Redact {i+1}"),
                on_include_toggle=lambda i=i: self._demo(
                    f"Toggle include {i+1}"),
                on_right_click=lambda e, i=i: self._demo(f"Ctx-menu {i+1}"),
                on_row_click=lambda e, i=i: self._demo(f"Row click {i+1}"),
                on_row_ctrl_click=lambda e, i=i: self._demo(
                    f"Ctrl-click {i+1}"),
                on_row_shift_click=lambda e, i=i: self._demo(
                    f"Shift-click {i+1}"),
                on_drag_start=lambda e, i=i: None,
                on_drag_motion=lambda e, i=i: None,
                on_drag_release=lambda e, i=i: None,
            )
        self.update_undo_redo(True, False, "rotate page", "")

    def _demo(self, msg):
        self.status_var.set("· " + msg)


if __name__ == "__main__":
    root = tk.Tk()
    DemoApp(root)
    root.mainloop()

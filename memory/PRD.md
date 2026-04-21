# PDF Studio v4 — UI Redesign (Tkinter desktop app)

## Problem statement
User has a working `PDFStudio` Tkinter/PyPDF/PyMuPDF desktop app
(Part 1 + Part 2 shared in problem statement). The backend imports
its UI shell via `from UI.pdf_studio_ui import PDFStudioUI, C as UI_C`.
The current shell (not shared) is considered "very bad". User wants a
complete UI redesign that keeps the backend unchanged and ships as an
`.exe` (PyInstaller). No web. No server.

## User choices (Feb 2026 session)
- Delivery: **Tkinter UI redesign only** — standalone `UI/pdf_studio_ui.py`
- Style: user accepted designer's call (modern, distinctive, IDE-inspired)
- Features: all of Part 1 + Part 2 (OCR, redaction, watermark, encryption,
  batch, compare) must be reachable from the UI
- No web. No backend changes.

## Implemented (Iteration 1 — Feb 2026)
- `/app/UI/__init__.py` — package marker
- `/app/UI/pdf_studio_ui.py` — redesigned UI shell (~900 lines, lint-clean)
  - Warm coral/amber accent (`#FF7B54`) on deep indigo-black dark theme
  - Cream/white light theme alternative (toggle: Ctrl+T)
  - Custom titlebar with logo + filename pill
  - Native menubar (File / Edit / Page / Tools / Output / View / Help)
  - Grouped pill-button toolbar with tooltips
  - Sub-toolbar: search · range ops · odd/even/all/none · go-to · thumb-size
  - Two-pane layout (pages list | preview) via `PanedWindow`
  - Redesigned page rows: accent strip, drag handle, custom include dot,
    shadow-framed thumbnail, monospace page number, orientation + rotation
    chips, EXCLUDED / PREVIEWING badges, 2-row hover action cluster
  - Preview toolbar: prev/next, zoom ±, zoom label, fit
  - Empty state with big Open button
  - Status bar: accent stripe + status text + autosave + version badge
  - Global key bindings: Ctrl+O/S/Z/Y/A/=/−/0/T, F1, Del, ←/→
- `/app/preview_ui.py` — stand-alone demo (uses Pillow to draw fake thumbs)
- `/app/README_UI.md` — integration + design notes

## Contract preserved for backend
Every method and attribute the PDFStudio class accesses is provided:
- `_build_titlebar`, `_build_menubar`, `_build_toolbar`, `_apply_ttk_style`,
  `_build_sub_toolbar_into`, `_build_list_panel`, `_build_preview_panel`,
  `_build_statusbar`, `_bind_global_keys`
- `add_page_row(**kw)` returns row with `_thumb_label`, `_rb_frame`,
  `_rot_value_lbl` attributes
- `clear_page_rows`, `update_titlebar`, `refresh_recent_menu`,
  `update_undo_redo`
- Widgets: `preview_canvas`, `rows_frame`, `list_canvas`, `progress`,
  `range_entry`, `zoom_lbl`, `prev_foot_lbl`, `_recent_menu`,
  `_undo_btn`, `_redo_btn`, `_dark_var`
- Vars: `search_var`, `range_var`, `goto_var`, `autosave_var`,
  `preview_info_var`, `zoom_var`, `thumb_size_var`

## Backlog / Next
- P1: Add a "command palette" (Ctrl+K) bound to all menu actions
- P1: Dark scrollbar polish on Windows (ttk clam scrollbars look OK but
  can be replaced with canvas-drawn custom scrollbars)
- P2: Animated side-panel for bookmarks / outline tree
- P2: Per-row inline annotation popover (instead of modal dialog)
- P2: Keyboard navigation between rows (↑/↓ with focus ring)

# PDF Studio v4 — Redesigned UI Shell

This deliverable is a **single drop-in file**: `UI/pdf_studio_ui.py`

## What changed

A complete Tkinter UI redesign that preserves **every hook** your existing
`PDFStudio` backend calls into. Your `pdf_studio.py` (Part 1 + Part 2)
works unchanged — no backend edits are needed.

### Design language

| Aspect       | Choice |
| ------------ | ------ |
| Accent       | Warm **coral / amber** (`#FF7B54`) — distinctive, not the generic purple/blue |
| Secondary    | Mint `#5EE6D0` for orientation chips |
| Dark surface | Deep indigo-black (`#0E0E17 → #141423 → #1F1F33`) |
| Light surface| Warm cream (`#F7F5F0`) rather than stark white |
| Typography   | Inter / Segoe UI / SF Pro (UI)  ·  JetBrains Mono (numerals)  ·  Space Grotesk (display) |
| Shape        | Sharp pill buttons, 1 px borders, no gradients |
| Motion       | Hover-reveal action rows, tooltips with 420 ms delay, pressed-state flash |

### Layout

```
┌──────────────────────── TITLEBAR (brand + filename pill + theme) ────────┐
├──────────────────────── MAIN TOOLBAR (File/History/Pages/Rotate/Tools) ──┤
├───── SUB-TOOLBAR: Search  · Range ops  · Odd/Even  · Go-to  · Size ─────┤
│┌─────────────────── PAGES ──────────────────┐┌──────── PREVIEW ────────┐│
││ [card] handle • check • thumb • #01 •      ││ Preview toolbar         ││
││         LANDSCAPE chip  90° CW chip        ││ Canvas (dark stage)     ││
││         hover-reveal action cluster →      ││ Footer hint             ││
│└────────────────────────────────────────────┘└─────────────────────────┘│
└─────────────────────── STATUS BAR (stripe + text + autosave) ───────────┘
```

### Page-row features

- Left accent strip: **coral** while previewed, **mint** while selected
- Drag handle  (⋮⋮) on the left to reorder via click-and-drag
- Custom include toggle (● / ○) — no native checkbox
- Thumbnail with subtle shadow frame
- Monospace page number (big)
- Orientation + rotation chips
- EXCLUDED / ▶ PREVIEWING badges
- Two-row action cluster on the right: `↺ ↻ ⎘ ⌫  /  ▲ ▼ ✎ ▧`
- Right-click / Ctrl-click / Shift-click all wired into the backend

### Quality-of-life

- Empty-state hint with a big Open button
- Tooltips on every icon button
- Native menu bar with accelerators
- Theme toggle (Ctrl+T) hot-swaps the global `C` palette in-place so the
  backend's module-level `UI_C` reference still works
- Mouse-wheel scrolls the pages list
- All keyboard shortcuts from your Help dialog are bound

## Preview it standalone

```bash
python UI/pdf_studio_ui.py
```

This launches a dummy shell (no real PDF backend) so you can eyeball the
chrome, click the theme toggle, hover buttons, etc.

## Integration

Drop the folder next to your main script:

```
your_project/
├── pdf_studio.py            # ← your Part-1 + Part-2 file
└── UI/
    ├── __init__.py
    └── pdf_studio_ui.py     # ← this file
```

Then run your usual entry point — `import UI.pdf_studio_ui` already works
because the package has `__init__.py`.

## What's NOT changed

- Business logic (PDF reading/writing, rotation, OCR, redaction, watermark,
  encryption, batch, session persistence) is untouched and lives in your
  `PDFStudio` class exactly as you wrote it.
- All method names, variable names, attribute contracts (`_row_widget`,
  `_thumb_label`, `_rb_frame`, `_rot_value_lbl`, `range_entry`, `preview_canvas`,
  `rows_frame`, `list_canvas`, `progress`, `zoom_lbl`, `prev_foot_lbl`,
  `_recent_menu`, `_dark_var`, `search_var`, etc.) are preserved.

## Notes for PyInstaller (.exe)

Your frozen build will bundle `UI/pdf_studio_ui.py` automatically if you
keep the import statement `from UI.pdf_studio_ui import PDFStudioUI, C as UI_C`.
No additional hidden-imports needed.

---
name: mcna-carousel-design
description: Design specification and engine rules for MCNA 3:4 (1080x1440) educational TikTok Photo Carousels using engines/carousel/layouts.py and icons.py.
---

# MCNA Carousel Design & Layout Guide

- **Engine path:** `engines/carousel/` (also mirrored from `C:\MediaMCNA\Carousel\engine\_engine`).
- **Canvas:** Rendered 2x supersampled at `2160 x 2880` (`SCALE = 2`, `MARGIN = 120 px`), then downsampled via `Image.LANCZOS` to **`1080 x 1440 px` (`3:4`)** on save. Do NOT revert to 9:16 for carousels because feed previews crop top/bottom margins.
- **Fonts:** Merged `Inter-{400,500,600,700,800,900}.ttf` (supports full Vietnamese diacritics) and `DejaVuSansMono*.ttf` for code blocks.

## 1. Mandatory 8-Slide Story Arc
1. **Slide 1 (`cover`):** Hook & Promise — `render_cover`:
   - `headline_lines`: **Exactly 3 lines** (<= 22 characters per line recommended):
     - Line 1 (`"navy"`): Topic keyword (`PROMPT CACHING:`)
     - Line 2 (`"navy"`): Core pain/action (`TIẾT KIỆM 90% CHI PHÍ`)
     - Line 3 (`"gradient"`): Impact payoff (`VÀ 80% ĐỘ TRỄ LLM`)
   - **Safe Margin Rule:** `layouts.py` enforces `max_safe_w = W - MARGIN*2 - 80*SCALE = 1840px` and auto-scales down font size (floor `38*SCALE`). Still keep headlines punchy so visual hierarchy remains large (`56*SCALE`).
2. **Slide 2 (`list`):** Pain Point / Legacy failure — `render_list` (2–3 cards).
3. **Slide 3 (`definition`):** Core Definition / Concept — `render_definition` (`icon_size=220`, `hl_size=38`, `body_size=27`).
4. **Slide 4 (`list` or `grid`):** Criteria / 3 Benefits / 2x2 Comparison — `render_list` (3 items) or `render_grid` (4 items).
5. **Slide 5 (`process`):** Execution Flow — `render_process` (**STRICT MAX 3 STEPS**; 4 steps overflows past the 3:4 footer).
6. **Slide 6 (`code_example`):** Concrete Code — `render_code_example` (**STRICT MAX 2 EXPLAINS ROWS**).
   - **Vietnamese Font Pitfall (`DejaVuSansMono`):** Keep strings/comments inside `code_tokens` **ASCII-only** (never put `ổ, ầ, ẳ, ử...` inside monospace code windows). Put rich Vietnamese explanations in `explains` below (rendered in Inter).
   - Valid `code_tokens` kinds in `week_manifest`: `"KEYWORD"`, `"STRING"`, `"NUMBER"`, `"COMMENT"`, `"PLAIN"`, `"FUNC"`.
7. **Slide 7 (`definition`):** System Design Philosophy / Caveat — `render_definition`.
8. **Slide 8 (`closing`):** 3 Key Takeaways + CTA — `render_closing` (`3` short points + headline + contact `mcna.vn   |   0939.866.825`).

## 2. Valid Glyph Names in `engines/carousel/icons.py`
ONLY use these exact 19 implemented glyphs (any other string renders an empty colored tile):
`code`, `layers`, `people`, `variable`, `loop`, `function`, `list`, `oop`, `file`, `api`, `git`, `spark`, `robot`, `mail`, `chat`, `chart`, `sheet`, `rocket`, `check`.

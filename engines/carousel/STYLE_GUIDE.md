# MCNA Carousel Engine — Style Guide

Reusable Python/Pillow engine for MCNA Technology School's daily educational carousel. Lives in
`D:\MediaBranding\_engine\`. Content rules (story structure, specificity bar, brand copy) are
defined in the `mcna-carousel-production` skill — read that first for *what* to write; this file
documents *how* to render it.

**2026-08-08 — canvas changed to 3:4, type/icons enlarged.** Per user request (feed platforms
other than TikTok crop the top/bottom of 9:16 posts, losing the logo header and footer), the
canvas is now **1080x1440 (3:4)**, not 1080x1920 (9:16). `helpers.W/H` reflect this. Headline,
body, and icon sizes were substantially enlarged (see per-layout defaults below) for legibility at
feed thumbnail size. Because the canvas is ~25% shorter *and* elements are much bigger, **content
density per slide must drop**:
- `render_list` / `render_grid`: 2-3 items, not 3-4 — the layout still auto-grows to fill space,
  but more than 3 items on a list will cramp back down to the old small size.
- `render_process`: **max 3 steps**, not 4 — 4 steps overflows past the footer even at reduced
  icon size (tested and confirmed during the format migration).
- `render_code_example`: **max 2 explain rows**, not 3 — 3 rows overflows into the footer.
- Keep descriptions to 1-2 short lines; this format rewards fewer, bigger, punchier statements
  over dense paragraphs.

**2026-08-08 (even later) — slide counter pill and progress dots removed.** `header()` no longer
draws the "N/TOTAL" gradient pill top-right, and `footer()` no longer draws the progress-dot row.
Footer is now just the single brand/contact row (brand left margin, contact right margin). Note:
`header()`/`footer()` still accept `(index, total)` params for call-site compatibility but ignore
them. **Reminder:** edits to `helpers.py`/`layouts.py` via the Edit tool can hit a stale-bytecode
issue where `grep`/`inspect.getsource` show the new code but rendering still uses the old
behavior — always rewrite the full file via a bash heredoc (`cat > file.py << 'EOF' ...`) after
any engine change and verify with a throwaway render before trusting it, per the pitfall below.

**2026-08-08 (later still) — icons pulled back down, type scale rebalanced.** The first 3:4
migration overcorrected on icon/headline size. Current defaults: `render_list` icon caps at
~140px, `render_grid` ~105px, `render_definition` hero icon 220px, `render_process` 105px,
`render_code_example` explain icons 78px, `render_cover` hero icon 190px / journey icons 125px.
Headlines harmonized to hl_size 46-50 across list/grid/definition/process/code_example (cover
keeps its own larger 76px hero headline as the intentional exception). Don't scale these back up
without a specific reason — this is the current "balanced" baseline.

**2026-08-08 (later same day) — footer text enlarged and spread edge-to-edge.** `footer()` in
`helpers.py` now draws the brand line ("MCNA · Nurturing a Digital Vietnam") at the left margin
and the contact line ("mcna.vn | 0939.866.825") at the right margin, both on one row above the
progress dots, in a bigger font (was small and stacked/right-aligned in the corner). Don't revert
to the stacked right-aligned version.

## Files

- `helpers.py` — canvas/palette constants, font loaders (Inter for UI text, DejaVu Sans Mono for
  code), gradient/shadow/rounded-rect primitives, `header()` (logo + "MCNA Technology School"
  wordmark + slide counter pill), `footer()` (progress dots + brand/contact line), arrow drawing,
  code-window drawing.
- `icons.py` — `icon_tile(img, cx, cy, size, glyph, variant)` draws a gradient rounded-square icon
  tile with a hand-drawn white glyph. `variant` is `"grad"` (blue→violet) or `"cyan"`
  (cyan→blue). Available glyphs: `code, layers, people, variable, loop, function, list, oop, file,
  api, git, spark, robot, mail, chat, chart, sheet, rocket, check`.
- `layouts.py` — high-level slide renderers. **Use these instead of hand-building slides.** Each
  function saves `{index}.png` into an output directory and returns the path.
- `assets/` — `logo-mcna.png`, `fonts/Inter-{400,500,600,700,800,900}.ttf` (merged
  latin+latin-ext+vietnamese subsets — do not swap in a plain Google-Fonts Inter, it lacks
  Vietnamese glyphs), `fonts/mono/DejaVuSansMono*.ttf`.

## Quick start

```python
import sys
sys.path.insert(0, "<bash-mount-path-to>/_engine")   # e.g. /sessions/<id>/mnt/MediaBranding/_engine
from layouts import render_cover, render_list, render_grid, render_definition, render_process, render_code_example, render_closing
from layouts import TOK_KEYWORD, TOK_STRING, TOK_NUMBER, TOK_COMMENT, TOK_PLAIN, TOK_FUNC

out_dir = "<bash-mount-path-to-target-date-folder>"   # e.g. .../mnt/MediaBranding/0809
render_cover(1, 8, out_dir, "PYTHON NHẬP MÔN", [[("Headline dòng 1", "navy")], [("Headline ", "navy"), ("từ khoá", "gradient")]],
             "Câu mô tả phụ ngắn gọn dưới headline.", hero_glyph="rocket",
             journey_steps=[("variable","Biến"), ("loop","Vòng lặp"), ("function","Hàm")])
# ... slides 2-7 via render_list / render_grid / render_definition / render_process / render_code_example ...
render_closing(8, 8, out_dir, "3 ĐIỀU CẦN NHỚ", ["Điểm 1.", "Điểm 2.", "Điểm 3."],
               [[("Sẵn sàng", "white")], [("bắt đầu?", "white")]], "Câu mô tả CTA.")
```

Then resize/copy final files to plain `1.png … 8.png` if `render_*` didn't already (it does, when
`index` is passed 1-8 and `out_dir` is the target folder — files land as `1.png ... 8.png`
directly, matching the existing `D:\MediaBranding\0807`, `0808` convention).

## Layout picker — which `render_*` for which story beat

| Story beat (see skill §5)        | Layout function        | Notes |
|---|---|---|
| 1. Hook / cover                  | `render_cover`         | Hero icon + big headline + optional 3-step "journey strip" teaser |
| 2. Situation / 3. Pain           | `render_list`          | 3 icon+title+desc cards, or `render_definition` for a single-paragraph pain statement |
| 4. Turn (concept)                | `render_list`          | Typically 4 items |
| 5. Mechanism (how it works)      | `render_process`       | 3-4 vertical steps with down-arrows |
| 6. Example                       | `render_code_example`  | Dark code-editor card + annotation rows below |
| 7. Caveat                        | `render_definition`    | Center icon + one explanatory paragraph |
| 8. Takeaway / CTA                | `render_closing`       | Full-bleed gradient card, numbered points, button, contact |
| Comparison / list of options     | `render_grid`          | 2×2 card grid |

All layouts auto-distribute vertical whitespace (grow-then-space, per skill §11) — do not add manual
`y +=` padding hacks on top of them; if a slide still looks empty, the fix is shorter copy is wrong
— write MORE specific content (skill §6), or pass fewer/larger items, not extra blank space.

## `render_*` function signatures (reference)

- `render_cover(index, total, out_dir, eyebrow, headline_lines, subtext, hero_glyph="code", journey_steps=None, swipe_hint="Vuốt để bắt đầu")` — hero icon 260px, headline 92px.
- `render_list(index, total, out_dir, eyebrow, headline_lines, items, icon_variant="grad", hl_size=58)` — `items = [(glyph, title, desc), ...]`, **2-3 items** ideal (was 3-4 pre-migration). Icon auto-scales up to ~190px as cards grow.
- `render_grid(index, total, out_dir, eyebrow, headline_lines, items, hl_size=54)` — `items = [(glyph, title, desc), ...]`, typically 4 (2×2).
- `render_definition(index, total, out_dir, eyebrow, headline_lines, body_text, glyph, icon_variant="grad", hl_size=54, icon_size=320, body_size=34)`
- `render_process(index, total, out_dir, eyebrow, headline_lines, steps, hl_size=50, icon_size=130)` — `steps = [(glyph, title, desc), ...]`, **max 3 steps** (4 overflows past the footer on the 3:4 canvas).
- `render_code_example(index, total, out_dir, eyebrow, headline_lines, code_tokens, explains, hl_size=54, code_font_size=28)` — `code_tokens` = list of lines, each a list of `(text, TOK_*)` tuples; `explains` = list of `(glyph, text)`, **max 2 rows** (3 overflows past the footer).
- `render_closing(index, total, out_dir, eyebrow, points, headline_lines, subtext, btn_text=..., contact=...)` — `points` = list of 3 short strings.

`headline_lines` everywhere = list of lines, each line a list of `(text, mode)` runs, `mode` in
`{"navy","grey","white","cyan","gradient"}`. Use `"gradient"` on the one key phrase per slide that
should pop (per skill: "highlight only key terms").

## Known pitfalls (read before debugging from scratch)

- **No headless browser here.** Don't attempt Playwright/Chromium — the binary download is
  blocked by the sandbox's network allowlist. This engine is pure Pillow by design.
- **Vietnamese in code blocks:** `DejaVu Sans Mono` (used inside `render_code_example`) is missing
  ~46 Vietnamese precomposed letters (`ổ, ầ, ẳ, ử, ...`). Keep any string shown *inside* the code
  window ASCII-only (e.g. `"Tong don hang lon"` not `"Tổng đơn hàng lớn"`) — put the Vietnamese
  explanation in the `explains` rows underneath instead, which use Inter and have full coverage.
- **Bash-mount sync quirk:** if you `Edit`/`Write` a `.py` file and then immediately run it via
  `mcp__workspace__bash` and hit a mysterious `SyntaxError`/`NameError` that doesn't match the file
  you just wrote, rewrite the whole file via a bash heredoc (`cat > file.py << 'PYEOF' ... PYEOF`)
  instead — this reliably resyncs it.
- **Path portability:** `helpers.py` resolves `assets/` relative to its own file location
  (`BASE_DIR = os.path.dirname(os.path.abspath(__file__))`), so it works from any bash mount path
  as long as the `_engine/` folder structure stays intact. Never hardcode an absolute
  `/sessions/<id>/mnt/...` path inside `_engine/*.py` — that ID changes between sessions.
- **File deletion:** files already written into a connected folder can't be `rm`'d directly
  ("Operation not permitted"); overwriting the same filename with a fresh render works fine.

## Brand constants (also see the `mcna-carousel-production` skill)

- Website: `mcna.vn` · Hotline: `0939.866.825`
- CTA: `MCNA Technology School - Nurturing a Digital Vietnam`
- Logo lockup (mark + "MCNA Technology School" wordmark) is drawn automatically by
  `header()` — never omit or reposition it.

"""Scene: Columnar — row store vs Parquet."""
import numpy as np
from mcna_chrome import *

TITLE   = "Columnar"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "READ THE COLUMN  ·  NOT THE ROW"
PILL    = "select avg(price) from sales"
DUR     = 25.667

SFX = [(3.0 + i * (5.0 / 14), 660, 0.075, 0.035, 0.35) for i in range(14)] + \
      [(8.02, 180, 0.14, 0.35, 0.0), (8.02, 270, 0.07, 0.28, 0.0),
       (9.25, 140, 0.10, 0.45, 0.0), (10.25, 320, 0.09, 0.5, 0.0),
       (11.0, 420, 0.06, 0.4, 0.0), (12.3, 880, 0.08, 0.25, 0.0)] + \
      [(13.6 + i * (4.6 / 14), 1180, 0.055, 0.030, 0.2) for i in range(14)] + \
      [(18.25, 520, 0.10, 0.45, 0.0), (20.1, 300, 0.09, 0.5, 0.0),
       (21.5, 660, 0.08, 0.5, 0.0), (21.5, 990, 0.05, 0.45, 0.0)]

TL = dict(grid=(1.1, 2.6), lab1=(2.4, 3.0), rowscan=(3.0, 8.0), reset=(9.2, 10.2),
          split=(10.2, 12.2), pick=(12.2, 13.6), colscan=(13.6, 18.2), bars=(20.0, 23.4))

COLS = ["id", "date", "region", "product", "qty", "price", "cost", "note"]
TARGET, NROWS = 5, 14
MX, GW, HEAD_H, ROW_H = 70, 940, 44, 47
COL_W = GW / len(COLS)

_rng = np.random.default_rng(7)
REGIONS = ["APAC", "EMEA", "AMER"]
ROWS = [[f"{1001+i}", f"{3+(i%2)}-{2*i+1:02d}", REGIONS[i % 3], f"SKU-{11+i}",
         f"{int(_rng.integers(2, 40))}", f"{_rng.integers(120, 990)/10:.1f}",
         f"{_rng.integers(60, 500)/10:.1f}", "ok" if i % 4 else "—"] for i in range(NROWS)]

def col_geo(gap):
    cw = (GW - gap * (len(COLS) - 1)) / len(COLS)
    return [(MX + i * (cw + gap), cw) for i in range(len(COLS))]


def body(d, fi, fade_out):
    ag = ease(seg(fi, *TL["grid"])) * fade_out
    geo = col_geo(9.0 * ease(seg(fi, *TL["split"])))
    fh, fc = font("m", 15, "Medium"), font("m", 16, "Regular")

    p_row = seg(fi, *TL["rowscan"]); rows_done = p_row * NROWS; cur_row = int(rows_done)
    p_col = seg(fi, *TL["colscan"]); cells_done = p_col * NROWS; cur_cell = int(cells_done)
    resetting = ease(seg(fi, *TL["reset"])); picked = ease(seg(fi, *TL["pick"]))

    for ci, (cx, cwi) in enumerate(geo):
        gh = 1.0 - 0.55 * picked if (picked > 0 and ci != TARGET) else 1.0
        hy0, hy1 = GRID_TOP, GRID_TOP + HEAD_H
        hcol, htxt = LINE_IDLE, TXT_DIM
        if ci == TARGET and picked > 0:
            hcol = mix(LINE_IDLE, VIOLET, picked); htxt = mix(TXT_DIM, TXT_BRIGHT, picked)
        rrect(d, (cx, hy0, cx + cwi, hy1), 6, outline=hcol, wdt=1.4, a=ag * gh)
        text(d, (cx + cwi / 2, (hy0 + hy1) / 2), COLS[ci], fh, htxt, ag * gh, "mm")

        for ri in range(NROWS):
            y0 = GRID_TOP + HEAD_H + 6 + ri * ROW_H
            y1 = y0 + ROW_H - 7
            off = (ri * 8 + ci) * 0.008
            aa = ease(seg(fi, TL["grid"][0] + off, TL["grid"][0] + 0.55 + off)) * fade_out * gh
            stroke, txtc, fillc, wdt = LINE_IDLE, TXT_GHOST, CELL_BG, 1.2

            if p_row > 0 and resetting < 1:
                k = 1.0 - resetting
                if ri < cur_row:
                    stroke = mix(stroke, ROSE_DIM, 0.9 * k)
                    txtc = mix(txtc, mix(TXT_GHOST, ROSE, 0.45), k)
                elif ri == cur_row and p_row < 1:
                    stroke = mix(stroke, ROSE, k); txtc = mix(txtc, TXT_BRIGHT, k)
                    fillc = mix(CELL_BG, ROSE, 0.15 * k); wdt = 1.9
            if p_col > 0 and ci == TARGET:
                if ri < cur_cell:
                    stroke = mix(LINE_IDLE, CYAN, 0.85); txtc = mix(TXT_GHOST, CYAN, 0.9)
                elif ri == cur_cell and p_col < 1:
                    stroke = CYAN; txtc = TXT_BRIGHT
                    fillc = mix(CELL_BG, CYAN_HI, 0.26); wdt = 2.0

            rrect(d, (cx, y0, cx + cwi, y1), 5, outline=stroke, fill=fillc, wdt=wdt, a=aa)
            text(d, (cx + cwi / 2, (y0 + y1) / 2), ROWS[ri][ci], fc, txtc, aa, "mm")

    grid_bot = GRID_TOP + HEAD_H + 6 + NROWS * ROW_H

    if 0 < p_row < 1 and resetting < 1:
        y = GRID_TOP + HEAD_H + 6 + (cur_row + 0.5) * ROW_H - 3
        line(d, (MX - 22, y), (MX - 8, y), ROSE, 2, 1 - resetting)
        line(d, (MX + GW + 8, y), (MX + GW + 22, y), ROSE, 2, 1 - resetting)
    if 0 < p_col < 1:
        cx, cwi = geo[TARGET]
        yb = GRID_TOP + HEAD_H + 6 + (cur_cell + 0.5) * ROW_H - 3
        line(d, (cx + cwi / 2, GRID_TOP - 26), (cx + cwi / 2, yb), CYAN, 1.4, 0.55)
        line(d, (cx - 6, yb), (cx + cwi + 6, yb), CYAN, 1.6, 0.9)

    draw_label(d, fi, "ROW STORE  ·  CSV", TL["lab1"][0], TL["split"][0], a_extra=fade_out)
    draw_label(d, fi, "COLUMNAR  ·  PARQUET", TL["split"][0] + 0.7, None,
               col=mix(TXT_DIM, VIOLET, 0.55), a_extra=fade_out)

    fn = font("m", 22, "Medium")
    n1 = ease(seg(fi, 8.15, 8.75)) * (1 - ease(seg(fi, 9.2, 9.7))) * fade_out
    text(d, (W / 2, grid_bot + 34), "8 of 8 columns loaded  ·  you asked for 1",
         fn, mix(TXT_DIM, ROSE, 0.6), n1, "mm")
    n2 = ease(seg(fi, 18.35, 19.0)) * (1 - ease(seg(fi, 22.9, 23.4))) * fade_out
    text(d, (W / 2, grid_bot + 34), "1 of 8 columns touched  ·  same answer",
         fn, mix(TXT_DIM, CYAN, 0.75), n2, "mm")

    if p_col > 0:
        val, col = int(round(cells_done)), CYAN
        c1, c2 = "CELLS READ", "ONE COLUMN  ·  ONE PASS"
    elif resetting > 0:
        val, col = int(round(NROWS * 8 * (1 - resetting))), mix(ROSE, TXT_GHOST, resetting)
        c1, c2 = "CELLS READ", "EVERY COLUMN LOADED"
    else:
        val, col = int(round(rows_done)) * 8, ROSE
        c1, c2 = "CELLS READ", "EVERY COLUMN LOADED"
    draw_counter(d, fi, val, col, c1, c2, pulse_win=(8.0, 9.2), fade_out=fade_out)

    draw_bars(d, fi, [("ROW STORE", 112, ROSE), ("COLUMNAR", 14, CYAN)],
              TL["bars"][0], 112, fade_out)
    draw_payoff(d, fi, "8×  LESS  I/O", TL["bars"][0], fade_out)

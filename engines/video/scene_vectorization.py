"""Scene: Vectorization vs Loop -- 1,000,000 rows calculation in Pandas.
Naive: Python for / iterrows loops 1,000,000 times (1,000,000 loop steps).
Correct: NumPy SIMD C-array executes in 1 unified batch (1 step).
Counter = PYTHON LOOP STEPS, 1000000 -> 1.
"""
from mcna_chrome import *

TITLE   = "Vectorization"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "STOP LOOPING · START VECTORIZING"
PILL    = "python loop 1M rows   ->   NumPy SIMD C-array"
DUR     = 36.0

MX, GW = 84, 912
N_ROWS = 12
ROW_H = 46

SFX = (
    [(3.0 + i * 0.45, 660, 0.05, 0.05, 0.30) for i in range(14)]
    + [(10.05, 520, 0.09, 0.4, 0.05)]
    + [(13.62, 180, 0.14, 0.35, 0.0), (13.62, 270, 0.07, 0.28, 0.0),
       (14.75, 140, 0.10, 0.45, 0.0), (15.8, 320, 0.09, 0.5, 0.0),
       (16.6, 420, 0.06, 0.4, 0.0), (17.7, 880, 0.08, 0.25, 0.0)]
    + [(18.0, 1180, 0.10, 0.3, 0.1)]
    + [(19.0 + i * 0.35, 900, 0.05, 0.08, 0.15) for i in range(14)]
    + [(25.05, 520, 0.10, 0.45, 0.0)]
    + [(28.65, 620, 0.08, 0.4, 0.1)]
    + [(31.0, 300, 0.09, 0.5, 0.0), (32.5, 660, 0.08, 0.5, 0.0), (32.5, 990, 0.05, 0.45, 0.0)]
)

TL = dict(grid=(1.1, 2.6), lab1=(2.4, 3.0), naive=(3.0, 10.0), scale1=(10.3, 13.3),
          reset=(13.6, 14.6), transition=(14.6, 18.0), correct=(18.0, 25.0),
          scale2=(25.3, 28.3), bonus=(28.6, 30.6), bars=(31.0, 34.0))

def callout(d, fi, window, line1, line2, col, fade_out):
    a = (ease(seg(fi, window[0], window[0] + 0.5))
         * (1 - ease(seg(fi, window[1] - 0.5, window[1]))) * fade_out)
    if a <= 0.003: return
    fcap = font("m", 24, "Medium")
    text(d, (W / 2, 1190), line1, fcap, TXT_DIM, a, "mm", track=1)
    text(d, (W / 2, 1230), line2, fcap, col, a, "mm", track=1)

def body(d, fi, fade_out):
    p_naive = seg(fi, *TL["naive"])
    resetting = ease(seg(fi, *TL["reset"]))
    p_correct = seg(fi, *TL["correct"])
    naive_active = p_naive > 0 and resetting < 1
    correct_active = p_correct > 0

    ag = ease(seg(fi, *TL["grid"])) * fade_out
    ft = font("m", 16, "Medium")
    fc = font("m", 14, "Medium")

    cur_row = int(p_naive * N_ROWS)
    for r in range(N_ROWS):
        y0 = 530 + r * ROW_H
        y1 = y0 + ROW_H - 6
        
        if correct_active:
            rcol = CYAN
            rfill = mix(CELL_BG, CYAN, 0.16)
        elif naive_active:
            if r == cur_row:
                rcol = ROSE
                rfill = mix(CELL_BG, ROSE, 0.25)
            elif r < cur_row:
                rcol = mix(LINE_IDLE, ROSE, 0.4)
                rfill = CELL_BG
            else:
                rcol = LINE_IDLE
                rfill = CELL_BG
        else:
            rcol = LINE_IDLE
            rfill = CELL_BG

        rrect(d, (MX, y0, MX + GW, y1), 6, outline=rcol, fill=rfill, wdt=1.4, a=ag)
        text(d, (MX + 80, (y0 + y1) / 2), f"ROW {r+1:02d}", fc, TXT_BRIGHT, ag, "lm")
        text(d, (W / 2, (y0 + y1) / 2), f"price * qty = {(r+1)*15.5:.1f}", fc, mix(TXT_DIM, rcol, 0.7), ag, "mm")
        status_txt = "SIMD VECTORIZED" if correct_active else ("INTERPRETING..." if (naive_active and r == cur_row) else "WAITING")
        text(d, (MX + GW - 80, (y0 + y1) / 2), status_txt, font("m", 12, "Medium"), rcol, ag, "rm")

    draw_label(d, fi, "ITERROWS() / FOR LOOP: 1,000,000 SLOW PYTHON STEPS", TL["lab1"][0], TL["transition"][0], a_extra=fade_out)
    draw_label(d, fi, "NUMPY VECTORIZATION: 1 INSTANT BATCH IN C", TL["transition"][0] + 0.7, None,
               col=mix(TXT_DIM, CYAN, 0.55), a_extra=fade_out)

    callout(d, fi, TL["scale1"], "SAME 1,000,000 ROWS, PYTHON LOOP:",
            "1,000,000 OBJECT WRAPPERS -> 180 SECONDS WAITING", mix(TXT_DIM, ROSE, 0.7), fade_out)
    callout(d, fi, TL["scale2"], "VECTORIZED NUMPY ARRAYS:",
            "1 INSTRUCTION MULTIPLE DATA -> 0.05 SECONDS FINISHED", mix(TXT_DIM, CYAN, 0.75), fade_out)
    callout(d, fi, TL["bonus"], "THE CORE OF DATA PERFORMANCE:",
            "PANDAS  ·  NUMPY  ·  POLARS  ·  NUMBA JIT", mix(VIOLET, CYAN, 0.4), fade_out)

    if correct_active:
        val, col = 1, CYAN
        c1, c2 = "PYTHON LOOP STEPS", "1 VECTORIZED C OPERATION"
    elif resetting > 0:
        val, col = 1000000, mix(ROSE, TXT_GHOST, resetting)
        c1, c2 = "PYTHON LOOP STEPS", "1,000,000 ROW ITERATIONS"
    else:
        val = int(round(p_naive * 1000000)) if p_naive > 0 else 0
        col = ROSE
        c1, c2 = "PYTHON LOOP STEPS", "1,000,000 ROW ITERATIONS"
    draw_counter(d, fi, val, col, c1, c2, pulse_win=(9.3, 10.0), fade_out=fade_out)

    draw_bars(d, fi, [("ITERROWS()", 180, ROSE), ("VECTORIZED", 0.05, CYAN)], TL["bars"][0], 180, fade_out)
    draw_payoff(d, fi, "3,600× FASTER EXECUTION", TL["bars"][0], fade_out)

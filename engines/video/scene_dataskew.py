"""Scene: Data Skew -- 14 records across 7 workers.
Naive: 1 key has 9 records dồn into Worker 1 (busiest = 9).
Correct: Salting splits the hot key across all workers (busiest = 2).
Counter = BUSIEST WORKER, 9 -> 2.
"""
from mcna_chrome import *

TITLE   = "Data Skew"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "ONE HOT KEY SLOWS EVERYONE"
PILL    = "1 worker carries 9 of 14   ->   salted across all 7"
DUR     = 36.0

NWORKERS = 7
NRECS = 14
HOT_COUNT = 9
MX, GW = 84, 912
W_Y0, W_Y1 = 880, 1020
R_Y0, R_Y1 = 520, 580

SFX = (
    [(3.0 + i * (7.0 / NRECS), 660, 0.05, 0.05, 0.30) for i in range(NRECS)]
    + [(10.05, 520, 0.09, 0.4, 0.05)]
    + [(13.62, 180, 0.14, 0.35, 0.0), (13.62, 270, 0.07, 0.28, 0.0),
       (14.75, 140, 0.10, 0.45, 0.0), (15.8, 320, 0.09, 0.5, 0.0),
       (16.6, 420, 0.06, 0.4, 0.0), (17.7, 880, 0.08, 0.25, 0.0)]
    + [(18.0, 1180, 0.10, 0.3, 0.1)]
    + [(19.0 + i * 0.35, 900, 0.05, 0.08, 0.15) for i in range(NRECS)]
    + [(25.05, 520, 0.10, 0.45, 0.0)]
    + [(28.65, 620, 0.08, 0.4, 0.1)]
    + [(31.0, 300, 0.09, 0.5, 0.0), (32.5, 660, 0.08, 0.5, 0.0), (32.5, 990, 0.05, 0.45, 0.0)]
)

TL = dict(grid=(1.1, 2.6), lab1=(2.4, 3.0), naive=(3.0, 10.0), scale1=(10.3, 13.3),
          reset=(13.6, 14.6), transition=(14.6, 18.0), correct=(18.0, 25.0),
          scale2=(25.3, 28.3), bonus=(28.6, 30.6), bars=(31.0, 34.0))

def wx(i):
    return MX + 60 + i * ((GW - 120) / (NWORKERS - 1))

def rx(i):
    return MX + 30 + i * ((GW - 60) / (NRECS - 1))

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
    k = 1.0 - resetting

    ag = ease(seg(fi, *TL["grid"])) * fade_out
    ft = font("m", 16, "Medium")
    fc = font("m", 14, "Medium")

    # 1. Top row: 14 incoming records
    for i in range(NRECS):
        is_hot = i < HOT_COUNT
        x = rx(i)
        rcol = ROSE if is_hot else CYAN
        rrect(d, (x - 24, R_Y0, x + 24, R_Y1), 6, outline=LINE_IDLE, fill=mix(CELL_BG, rcol, 0.15), wdt=1.2, a=ag)
        text(d, (x, (R_Y0 + R_Y1) / 2 - 6), f"R{i+1:02d}", fc, mix(TXT_BRIGHT, rcol, 0.8), ag, "mm")
        text(d, (x, (R_Y0 + R_Y1) / 2 + 12), "HOT" if is_hot else "ID", font("m", 10, "Medium"), TXT_GHOST, ag, "mm")

    # 2. Bottom row: 7 Worker nodes
    for w in range(NWORKERS):
        x = wx(w)
        # Compute how many records assigned to worker w
        if correct_active:
            # Salting divides 14 records evenly (2 per worker)
            f_w = min(1.0, max(0.0, (seg(fi, 18.5 + w * 0.8, 19.5 + w * 0.8))))
            cnt = int(round(f_w * 2))
            wcol = CYAN
        elif naive_active:
            # All 9 hot records go to W0
            if w == 0:
                cnt = min(9, int(round(p_naive * 9)))
                wcol = ROSE
            else:
                cnt = 1 if (w < 6 and p_naive > (w/7.0)) else 0
                wcol = LINE_IDLE
        else:
            cnt = 0
            wcol = LINE_IDLE

        box_fill = mix(CELL_BG, wcol, 0.12 * (cnt / 9.0))
        rrect(d, (x - 52, W_Y0, x + 52, W_Y1), 10, outline=mix(LINE_IDLE, wcol, 0.7), fill=box_fill, wdt=1.6, a=ag)
        text(d, (x, W_Y0 + 26), f"WORKER {w+1}", ft, TXT_BRIGHT, ag, "mm")
        
        # Draw stack items inside worker
        for s in range(cnt):
            sy = W_Y1 - 16 - s * 14
            rrect(d, (x - 42, sy - 10, x + 42, sy), 3, fill=wcol, outline=None, a=ag * 0.85)

    draw_label(d, fi, "DEFAULT HASH: ALL HOT KEYS PILE ONTO WORKER 1", TL["lab1"][0], TL["transition"][0], a_extra=fade_out)
    draw_label(d, fi, "KEY SALTING: EVENLY DISTRIBUTED ACROSS 7 WORKERS", TL["transition"][0] + 0.7, None,
               col=mix(TXT_DIM, CYAN, 0.55), a_extra=fade_out)

    callout(d, fi, TL["scale1"], "SAME DATASET, SKEWED KEY:",
            "WORKER 1 OVERLOADED -> OOM & STRAGGLER TASK", mix(TXT_DIM, ROSE, 0.7), fade_out)
    callout(d, fi, TL["scale2"], "TWO-PHASE SALTING APPLIED:",
            "LOAD BALANCED -> 100% PARALLEL SPEEDUP", mix(TXT_DIM, CYAN, 0.75), fade_out)
    callout(d, fi, TL["bonus"], "ESSENTIAL FOR BIG DATA ENGINES:",
            "APACHE SPARK  ·  HADOOP  ·  FLINK  ·  TRINO", mix(VIOLET, CYAN, 0.4), fade_out)

    if correct_active:
        val, col = 2, CYAN
        c1, c2 = "BUSIEST WORKER", "BALANCED TO 2 RECORDS"
    elif resetting > 0:
        val, col = 9, mix(ROSE, TXT_GHOST, resetting)
        c1, c2 = "BUSIEST WORKER", "SKEWED TO 9 RECORDS"
    else:
        val = min(9, int(round(p_naive * 9))) if p_naive > 0 else 0
        col = ROSE
        c1, c2 = "BUSIEST WORKER", "SKEWED TO 9 RECORDS"
    draw_counter(d, fi, val, col, c1, c2, pulse_win=(9.3, 10.0), fade_out=fade_out)

    draw_bars(d, fi, [("DEFAULT HASH", 9, ROSE), ("SALTED", 2, CYAN)], TL["bars"][0], 9, fade_out)
    draw_payoff(d, fi, "4.5× FASTER EXECUTION", TL["bars"][0], fade_out)

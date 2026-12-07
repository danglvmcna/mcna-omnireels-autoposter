"""Scene: Covering Index -- SQL Query with INCLUDE clause.
Naive: Index locates row, then Table Lookup fetches columns from disk (10,000 lookups).
Correct: Index-Only Scan holds columns in memory (0 disk lookups).
Counter = TABLE LOOKUPS, 10000 -> 0.
"""
from mcna_chrome import *

TITLE   = "Covering Index"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "INDEX THE ANSWER · NOT JUST THE KEY"
PILL    = "index + table fetch   ->   index-only scan (INCLUDE)"
DUR     = 36.0

MX, GW = 84, 912
I_Y0, I_Y1 = 530, 640
T_Y0, T_Y1 = 860, 990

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
    ft = font("m", 18, "Medium")
    fc = font("m", 15, "Medium")

    # 1. B-Tree Index on RAM
    icol = CYAN if correct_active else LINE_IDLE
    rrect(d, (MX, I_Y0, MX + GW, I_Y1), 10, outline=icol, fill=mix(CELL_BG, icol, 0.12), wdt=1.8, a=ag)
    text(d, (W / 2, I_Y0 + 30), "B-TREE INDEX (RAM)", ft, TXT_BRIGHT, ag, "mm", track=2)
    itxt = "KEY: user_id  +  INCLUDE: amount, status (100% COVERED)" if correct_active else "KEY: user_id  +  POINTER: row_id"
    text(d, (W / 2, I_Y0 + 70), itxt, fc, mix(TXT_DIM, icol, 0.8), ag, "mm")

    # 2. Table Data on Disk
    tcol = ROSE if naive_active else LINE_IDLE
    rrect(d, (MX, T_Y0, MX + GW, T_Y1), 10, outline=tcol, fill=mix(CELL_BG, tcol, 0.10 if naive_active else 0.0), wdt=1.6, a=ag)
    text(d, (W / 2, T_Y0 + 35), "TABLE DATA HEAP (DISK I/O)", ft, mix(TXT_DIM, tcol, 0.8), ag, "mm", track=3)
    text(d, (W / 2, T_Y0 + 80), "50,000,000 ROWS ON DISK" if not naive_active else "10,000 RANDOM DISK LOOKUPS EXECUTING...", fc, mix(TXT_GHOST, tcol, 0.8), ag, "mm")

    if naive_active:
        # Draw bouncing disk lookup arrows
        for k in range(5):
            lx = MX + 150 + k * 150
            line(d, (lx, I_Y1), (lx, T_Y0), ROSE, 1.8, ag * (1 - resetting))

    draw_label(d, fi, "STANDARD INDEX: RANDOM DISK I/O FOR EVERY ROW", TL["lab1"][0], TL["transition"][0], a_extra=fade_out)
    draw_label(d, fi, "COVERING INDEX: 100% INDEX-ONLY SCAN ON RAM", TL["transition"][0] + 0.7, None,
               col=mix(TXT_DIM, CYAN, 0.55), a_extra=fade_out)

    callout(d, fi, TL["scale1"], "SAME QUERY, LARGE TABLE:",
            "10,000 ROWS FOUND -> 10,000 RANDOM DISK FETCHES", mix(TXT_DIM, ROSE, 0.7), fade_out)
    callout(d, fi, TL["scale2"], "INCLUDE CLAUSE ADDED:",
            "0 DISK FETCHES -> DATA RETURNED STRAIGHT FROM RAM", mix(TXT_DIM, CYAN, 0.75), fade_out)
    callout(d, fi, TL["bonus"], "SUPPORTED IN MODERN RELATIONAL DATABASES:",
            "POSTGRESQL  ·  SQL SERVER  ·  MYSQL (COMPOSITE)", mix(VIOLET, CYAN, 0.4), fade_out)

    if correct_active:
        val, col = 0, CYAN
        c1, c2 = "TABLE LOOKUPS", "100% IN-MEMORY SCAN"
    elif resetting > 0:
        val, col = 10000, mix(ROSE, TXT_GHOST, resetting)
        c1, c2 = "TABLE LOOKUPS", "10,000 DISK SEEKS"
    else:
        val = int(round(p_naive * 10000)) if p_naive > 0 else 0
        col = ROSE
        c1, c2 = "TABLE LOOKUPS", "10,000 DISK SEEKS"
    draw_counter(d, fi, val, col, c1, c2, pulse_win=(9.3, 10.0), fade_out=fade_out)

    draw_bars(d, fi, [("TABLE LOOKUP", 10000, ROSE), ("COVERING", 0, CYAN)], TL["bars"][0], 10000, fade_out)
    draw_payoff(d, fi, "100% DISK I/O SAVED", TL["bars"][0], fade_out)

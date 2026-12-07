"""Scene: N+1 Query -- 10 orders on screen, each needing its customer name.

Naive: 1 query lists the 10 orders, then 10 more queries (one per order)
fetch each customer -> 11 queries. Correct: 1 JOIN query returns orders +
customers together -> 1 query. Counter = QUERIES SENT, 11 -> 1.
Mechanism: a query bar on top, a row of 10 order tiles with a customer
slot, and a row of 10 lookup pips (Q2..Q11) underneath.
"""
from mcna_chrome import *

TITLE   = "N+1 Query"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "ONE TRIP, NOT ELEVEN"
PILL    = "one query per order   ->   one JOIN for all"
DUR     = 40.0

NROW = 10
NSTEP = NROW + 1          # Q1 (list orders) + 10 lookups
MX, GW = 84, 912
BAR_Y0, BAR_Y1 = 540, 600
T_Y0, T_Y1 = 730, 850
P_Y0, P_Y1 = 960, 1016
CUST = [4, 1, 7, 4, 2, 9, 1, 3, 7, 5]

SFX = (
    [(3.0 + i * (7.0 / NSTEP), 660, 0.05, 0.05, 0.30) for i in range(NSTEP)]
    + [(10.05, 520, 0.09, 0.4, 0.05)]
    + [(13.62, 180, 0.14, 0.35, 0.0), (13.62, 270, 0.07, 0.28, 0.0),
       (14.75, 140, 0.10, 0.45, 0.0), (15.8, 320, 0.09, 0.5, 0.0),
       (16.6, 420, 0.06, 0.4, 0.0), (17.7, 880, 0.08, 0.25, 0.0)]
    + [(18.0, 1180, 0.10, 0.3, 0.1)]
    + [(19.0 + i * 0.22, 900, 0.05, 0.08, 0.15) for i in range(NROW)]
    + [(25.05, 520, 0.10, 0.45, 0.0)]
    + [(28.65, 620, 0.08, 0.4, 0.1)]
    + [(32.9, 300, 0.09, 0.5, 0.0), (34.3, 660, 0.08, 0.5, 0.0), (34.3, 990, 0.05, 0.45, 0.0)]
)

TL = dict(grid=(1.1, 2.6), lab1=(2.4, 3.0), naive=(3.0, 10.0), scale1=(10.3, 13.3),
          reset=(13.6, 14.6), transition=(14.6, 18.0), correct=(18.0, 25.0),
          scale2=(25.3, 28.3), bonus=(28.6, 31.6), bars=(32.8, 36.2))


def px(i):
    return MX + 46 + i * ((GW - 92) / (NROW - 1))


def callout(d, fi, window, line1, line2, col, fade_out):
    a = (ease(seg(fi, window[0], window[0] + 0.5))
         * (1 - ease(seg(fi, window[1] - 0.5, window[1]))) * fade_out)
    if a <= 0.003:
        return
    fcap = font("m", 24, "Medium")
    text(d, (W / 2, 1190), line1, fcap, TXT_DIM, a, "mm", track=1)
    text(d, (W / 2, 1230), line2, fcap, col, a, "mm", track=1)


def body(d, fi, fade_out):
    p_naive = seg(fi, *TL["naive"])
    resetting = ease(seg(fi, *TL["reset"]))
    p_correct = seg(fi, *TL["correct"])
    naive_active = p_naive > 0 and resetting < 1
    correct_active = p_correct > 0

    # naive step progress: step 0 = Q1, steps 1..10 = lookups
    prog = p_naive * NSTEP if naive_active else 0.0
    sidx = min(int(prog), NSTEP - 1)
    sfrac = prog - sidx
    k = 1.0 - resetting

    def lvl(j):                      # lit level of naive step j
        if not naive_active: return 0.0
        if j < sidx: return k
        if j == sidx: return ease(min(1.0, sfrac * 3.0)) * k
        return 0.0

    # correct phase levels
    bar_c = ease(seg(fi, 18.0, 18.9)) if correct_active else 0.0
    def fill_c(i):
        return ease(seg(fi, 19.0 + i * 0.22, 19.0 + i * 0.22 + 0.5)) if correct_active else 0.0

    ag = ease(seg(fi, *TL["grid"])) * fade_out
    fm = font("m", 20, "Medium")

    # ---- query bar (Q1)
    q1 = lvl(0)
    bs, bf, bt = LINE_IDLE, PILL_BG, TXT_DIM
    if correct_active:
        bs, bf, bt = mix(LINE_IDLE, CYAN, bar_c), mix(PILL_BG, CYAN, 0.14 * bar_c), mix(TXT_DIM, CYAN, bar_c)
    elif q1 > 0.003:
        bs, bf, bt = mix(LINE_IDLE, ROSE, q1), mix(PILL_BG, ROSE, 0.10 * q1), mix(TXT_DIM, ROSE, q1)
    rrect(d, (MX, BAR_Y0, MX + GW, BAR_Y1), 10, outline=bs, fill=bf, wdt=1.6, a=ag)
    swap = ease(seg(fi, 16.0, 16.8))
    t1 = "Q1   SELECT * FROM orders"
    t2 = "Q1   SELECT ... FROM orders JOIN customers"
    text(d, (W / 2, (BAR_Y0 + BAR_Y1) / 2), t1, fm, bt, ag * (1 - swap), "mm", track=1)
    text(d, (W / 2, (BAR_Y0 + BAR_Y1) / 2), t2, fm, bt, ag * swap, "mm", track=1)

    ft = font("m", 17, "Medium")
    fc = font("m", 15, "Medium")
    for i in range(NROW):
        off = i * 0.05
        aa = ease(seg(fi, TL["grid"][0] + off, TL["grid"][0] + 0.5 + off)) * fade_out
        x0, x1 = px(i) - 44, px(i) + 44
        # tile state
        if correct_active:
            f = fill_c(i)
            sc_, fl, tc = mix(LINE_IDLE, CYAN, f), mix(CELL_BG, CYAN, 0.16 * f), mix(TXT_GHOST, CYAN, f)
            filled = f > 0.5
        else:
            f = lvl(i + 1)
            sc_, fl, tc = mix(LINE_IDLE, VIOLET, f), mix(CELL_BG, VIOLET, 0.12 * f), mix(TXT_GHOST, VIOLET, f)
            filled = f > 0.5
        # feeder line from bar to tile
        la = q1 if not correct_active else bar_c
        line(d, (px(i), BAR_Y1), (px(i), T_Y0), mix(LINE_IDLE, CYAN if correct_active else ROSE, la), 1.4, aa)
        rrect(d, (x0, T_Y0, x1, T_Y1), 6, outline=sc_, fill=fl, wdt=1.4, a=aa)
        text(d, (px(i), T_Y0 + 32), f"ORD {i + 1:02d}", ft, TXT_DIM, aa, "mm")
        line(d, (x0 + 10, T_Y0 + 62), (x1 - 10, T_Y0 + 62), LINE_IDLE, 1.0, aa)
        text(d, (px(i), T_Y0 + 92), f"CUST {CUST[i]:02d}" if filled else "CUST ??", fc, tc, aa, "mm")

        # lookup pip (Q2..Q11)
        pl = lvl(i + 1)
        if correct_active:
            ps, pf, pt, lab = LINE_IDLE, mix(CELL_BG, TXT_GHOST, 0.05), TXT_GHOST, "-"
            pa = aa * 0.55
        else:
            ps, pf, pt, lab = mix(LINE_IDLE, ROSE, pl), mix(CELL_BG, ROSE, 0.14 * pl), mix(TXT_GHOST, ROSE, pl), f"Q{i + 2}"
            pa = aa
            if pl > 0.003:
                line(d, (px(i), T_Y1), (px(i), P_Y0), mix(LINE_IDLE, ROSE, pl), 1.4, aa)
        rrect(d, (px(i) - 36, P_Y0, px(i) + 36, P_Y1), 8, outline=ps, fill=pf, wdt=1.4, a=pa)
        text(d, (px(i), (P_Y0 + P_Y1) / 2), lab, fc, pt, pa, "mm")

    text(d, (W / 2, P_Y1 + 34), "ONE LOOKUP QUERY PER ORDER" if not correct_active else "NO EXTRA LOOKUPS NEEDED",
         font("m", 16, "Medium"), TXT_GHOST, ag * 0.9, "mm", track=4)

    draw_label(d, fi, "ONE EXTRA QUERY FOR EVERY ORDER", TL["lab1"][0], TL["transition"][0], a_extra=fade_out)
    draw_label(d, fi, "FETCH ORDERS AND CUSTOMERS TOGETHER", TL["transition"][0] + 0.7, None,
               col=mix(TXT_DIM, CYAN, 0.55), a_extra=fade_out)

    callout(d, fi, TL["scale1"], "SAME LOOP, MORE ORDERS:",
            "1,000,000 ORDERS -> 1,000,001 QUERIES", mix(TXT_DIM, ROSE, 0.7), fade_out)
    callout(d, fi, TL["scale2"], "SAME JOIN, MORE ORDERS:",
            "1,000,000 ORDERS -> STILL 1 QUERY", mix(TXT_DIM, CYAN, 0.75), fade_out)
    callout(d, fi, TL["bonus"], "SAME QUERY-COUNT IDEA, MORE CONCEPTS:",
            "EAGER LOADING  ·  DATALOADER  ·  ORM SELECT_RELATED", mix(VIOLET, CYAN, 0.4), fade_out)

    if p_correct > 0:
        val, col = 1, CYAN
        c1, c2 = "QUERIES SENT", "ONE JOIN FOR ALL ORDERS"
    elif resetting > 0:
        val, col = NSTEP, mix(ROSE, TXT_GHOST, resetting)
        c1, c2 = "QUERIES SENT", "ONE LOOKUP PER ORDER"
    else:
        val = min(NSTEP, sidx + 1) if p_naive > 0 else 0
        col = ROSE
        c1, c2 = "QUERIES SENT", "ONE LOOKUP PER ORDER"
    draw_counter(d, fi, val, col, c1, c2, pulse_win=(9.3, 10.0), fade_out=fade_out)

    draw_bars(d, fi, [("N+1 LOOP", 11, ROSE), ("ONE JOIN", 1, CYAN)], TL["bars"][0], 11, fade_out)
    draw_payoff(d, fi, "11×  FEWER QUERIES", TL["bars"][0], fade_out)

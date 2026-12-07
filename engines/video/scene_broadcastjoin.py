"""Scene: Broadcast Join -- 12 partitions of a 100GB fact table join a 50KB dim table.

Naive: SortMergeJoin shuffles all 12 partitions across the network (12 partitions shuffled).
Correct: Broadcast Join sends the 50KB table to all worker RAMs once (0 partitions shuffled).
Counter = PARTITIONS SHUFFLED, 12 -> 0.
"""
from mcna_chrome import *

TITLE   = "Broadcast Join"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "MOVE THE SMALL TABLE · NOT THE BIG ONE"
PILL    = "shuffle 12 partitions   ->   broadcast small table"
DUR     = 40.0

NPART = 12
MX, GW = 84, 912
S_Y0, S_Y1 = 530, 600        # Small table box at top
NET_Y0, NET_Y1 = 730, 780    # Network interconnect bus
P_Y0, P_Y1 = 920, 990        # 12 large table partitions

SFX = (
    [(3.0 + i * (7.0 / NPART), 660, 0.05, 0.05, 0.30) for i in range(NPART)]
    + [(10.05, 520, 0.09, 0.4, 0.05)]
    + [(13.62, 180, 0.14, 0.35, 0.0), (13.62, 270, 0.07, 0.28, 0.0),
       (14.75, 140, 0.10, 0.45, 0.0), (15.8, 320, 0.09, 0.5, 0.0),
       (16.6, 420, 0.06, 0.4, 0.0), (17.7, 880, 0.08, 0.25, 0.0)]
    + [(18.0, 1180, 0.10, 0.3, 0.1)]
    + [(19.0 + i * 0.25, 900, 0.05, 0.08, 0.15) for i in range(NPART)]
    + [(25.05, 520, 0.10, 0.45, 0.0)]
    + [(28.65, 620, 0.08, 0.4, 0.1)]
    + [(32.9, 300, 0.09, 0.5, 0.0), (34.3, 660, 0.08, 0.5, 0.0), (34.3, 990, 0.05, 0.45, 0.0)]
)

TL = dict(grid=(1.1, 2.6), lab1=(2.4, 3.0), naive=(3.0, 10.0), scale1=(10.3, 13.3),
          reset=(13.6, 14.6), transition=(14.6, 18.0), correct=(18.0, 25.0),
          scale2=(25.3, 28.3), bonus=(28.6, 31.6), bars=(32.8, 36.2))


def px(i):
    return MX + 40 + i * ((GW - 80) / (NPART - 1))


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
    k = 1.0 - resetting

    prog = p_naive * NPART if naive_active else 0.0
    sidx = min(int(prog), NPART - 1)
    sfrac = prog - sidx

    def lvl(j):
        if not naive_active: return 0.0
        if j < sidx: return k
        if j == sidx: return ease(min(1.0, sfrac * 3.0)) * k
        return 0.0

    CSTEP = 0.25
    def fill_c(i):
        return ease(seg(fi, 19.0 + i * CSTEP, 19.0 + i * CSTEP + 0.4)) if correct_active else 0.0

    ag = ease(seg(fi, *TL["grid"])) * fade_out
    ft = font("m", 18, "Medium")
    fc = font("m", 15, "Medium")

    # 1. Top box: Small Dim Table (50KB)
    sm_glow = max([fill_c(i) for i in range(NPART)] + [0.0]) if correct_active else 0.0
    sm_col = mix(LINE_IDLE, CYAN, 0.4 + 0.6 * sm_glow) if correct_active else LINE_IDLE
    sm_fill = mix(CELL_BG, CYAN, 0.12 * sm_glow) if correct_active else CELL_BG
    rrect(d, (W / 2 - 220, S_Y0, W / 2 + 220, S_Y1), 10, outline=sm_col, fill=sm_fill, wdt=1.8, a=ag)
    text(d, (W / 2, (S_Y0 + S_Y1) / 2 - 10), "SMALL TABLE: dim_products", ft,
         mix(TXT_BRIGHT, CYAN, sm_glow) if correct_active else TXT_BRIGHT, ag, "mm", track=1)
    text(d, (W / 2, (S_Y0 + S_Y1) / 2 + 16), "1,000 ROWS · 50 KB", font("m", 14, "Medium"),
         mix(TXT_DIM, CYAN, sm_glow) if correct_active else TXT_DIM, ag, "mm", track=3)

    # 2. Middle bar: Network Shuffle Bus
    net_col = ROSE if naive_active else (CYAN if correct_active else LINE_IDLE)
    net_txt = "NETWORK SHUFFLE (ALL PARTITIONS RE-HASHED)" if naive_active else ("DIRECT BROADCAST (SENT ONCE TO ALL WORKERS)" if correct_active else "CLUSTER NETWORK INTERCONNECT")
    rrect(d, (MX, NET_Y0, MX + GW, NET_Y1), 8,
          outline=mix(LINE_IDLE, net_col, 0.8 if (naive_active or correct_active) else 0.2),
          fill=mix(PILL_BG, net_col, 0.10 if naive_active else (0.06 if correct_active else 0.0)),
          wdt=1.6, a=ag)
    text(d, (W / 2, (NET_Y0 + NET_Y1) / 2), net_txt, font("m", 16, "Medium"),
         mix(TXT_DIM, net_col, 0.9 if (naive_active or correct_active) else 0.4), ag, "mm", track=3)

    # 3. Partitions & connections
    pip_out = 1 - ease(seg(fi, 14.0, 15.5))
    for i in range(NPART):
        x = px(i)
        x0, x1 = x - 28, x + 28
        y0, y1 = P_Y0, P_Y1
        off = i * 0.04
        aa = ease(seg(fi, TL["grid"][0] + off, TL["grid"][0] + 0.5 + off)) * fade_out

        if correct_active:
            f = fill_c(i)
            sc_ = mix(LINE_IDLE, CYAN, f)
            fl = mix(CELL_BG, CYAN, 0.18 * f)
            tc = mix(TXT_GHOST, CYAN, f)
            # Clean vertical line from Small table down to partition
            if f > 0.003:
                line(d, (W / 2, S_Y1), (x, NET_Y0), mix(LINE_IDLE, CYAN, f), 1.5, aa * f)
                line(d, (x, NET_Y1), (x, P_Y0), mix(LINE_IDLE, CYAN, f), 1.8, aa * f)
        else:
            pl = lvl(i)
            sc_ = mix(LINE_IDLE, ROSE, pl)
            fl = mix(CELL_BG, ROSE, 0.14 * pl)
            tc = mix(TXT_GHOST, ROSE, pl)
            pa = aa * pip_out
            if pl > 0.003:
                # Criss-cross network shuffle lines
                target_i = (i * 5 + 3) % NPART
                line(d, (x, P_Y0), (px(target_i), NET_Y1), mix(LINE_IDLE, ROSE, pl), 1.5, pa)
                line(d, (px(target_i), NET_Y0), (px(target_i), P_Y0), mix(LINE_IDLE, ROSE, pl * 0.5), 1.0, pa)

        rrect(d, (x0, y0, x1, y1), 8, outline=sc_, fill=fl, wdt=1.5, a=aa)
        text(d, (x, (y0 + y1) / 2 - 8), f"P{i + 1:02d}", fc, tc if (correct_active or naive_active) else TXT_DIM, aa, "mm")
        text(d, (x, (y0 + y1) / 2 + 12), "8.3GB", font("m", 11, "Medium"), TXT_GHOST, aa, "mm")

    text(d, (W / 2, 1040), "LARGE FACT TABLE (500M ROWS · 100GB)", font("m", 16, "Medium"), TXT_DIM, ag * 0.9, "mm", track=4)

    draw_label(d, fi, "SORT MERGE JOIN: SHUFFLE 100GB ACROSS NETWORK", TL["lab1"][0], TL["transition"][0], a_extra=fade_out)
    draw_label(d, fi, "BROADCAST JOIN: 0 BYTES SHUFFLED · IN-MEMORY", TL["transition"][0] + 0.7, None,
               col=mix(TXT_DIM, CYAN, 0.55), a_extra=fade_out)

    callout(d, fi, TL["scale1"], "SAME JOIN, MORE TRAFFIC:",
            "100GB TABLE -> 100GB SHUFFLED OVER NETWORK", mix(TXT_DIM, ROSE, 0.7), fade_out)
    callout(d, fi, TL["scale2"], "SAME JOIN, BROADCAST APPLIED:",
            "0 BYTES SHUFFLED -> ALL 12 PARTITIONS JOIN LOCAL", mix(TXT_DIM, CYAN, 0.75), fade_out)
    callout(d, fi, TL["bonus"], "APPLIES TO MODERN BIG DATA ENGINES:",
            "PYSPARK  ·  DELTA LAKE  ·  TRINO  ·  BIGQUERY", mix(VIOLET, CYAN, 0.4), fade_out)

    if p_correct > 0:
        val, col = 0, CYAN
        c1, c2 = "PARTITIONS SHUFFLED", "ZERO NETWORK TRAFFIC"
    elif resetting > 0:
        val, col = NPART, mix(ROSE, TXT_GHOST, resetting)
        c1, c2 = "PARTITIONS SHUFFLED", "ALL 12 SHUFFLED OVER WIRE"
    else:
        val = min(NPART, sidx + 1) if p_naive > 0 else 0
        col = ROSE
        c1, c2 = "PARTITIONS SHUFFLED", "ALL 12 SHUFFLED OVER WIRE"
    draw_counter(d, fi, val, col, c1, c2, pulse_win=(9.3, 10.0), fade_out=fade_out)

    draw_bars(d, fi, [("SORT MERGE JOIN", 12, ROSE), ("BROADCAST JOIN", 0, CYAN)], TL["bars"][0], 12, fade_out)
    draw_payoff(d, fi, "100% SHUFFLE ELIMINATED", TL["bars"][0], fade_out)

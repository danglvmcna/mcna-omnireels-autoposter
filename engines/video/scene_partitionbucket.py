"""Scene: Partitioning vs Bucketing -- Lakehouse parquet organization.
Naive: High-cardinality partition creates 50,000 tiny files (50,000 metadata entries).
Correct: Partition by Date + Bucket by ID yields 200 consolidated files.
Counter = FILE METADATA OVERHEAD, 50,000 -> 200.
"""
from mcna_chrome import *

TITLE   = "Partition vs Bucket"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "PARTITION LOW CARDINALITY · BUCKET HIGH"
PILL    = "50,000 scattered tiny files   ->   clean partitioned buckets"
DUR     = 36.0

MX, GW = 84, 912
N_ROWS = 6
ROW_H = 74

SFX = (
    [(3.0 + i * 0.45, 660, 0.05, 0.05, 0.30) for i in range(12)]
    + [(10.05, 520, 0.09, 0.4, 0.05)]
    + [(13.62, 180, 0.14, 0.35, 0.0), (13.62, 270, 0.07, 0.28, 0.0),
       (14.75, 140, 0.10, 0.45, 0.0), (15.8, 320, 0.09, 0.5, 0.0),
       (16.6, 420, 0.06, 0.4, 0.0), (17.7, 880, 0.08, 0.25, 0.0)]
    + [(18.0, 1180, 0.10, 0.3, 0.1)]
    + [(19.0 + i * 0.4, 900, 0.05, 0.08, 0.15) for i in range(12)]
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
    fc = font("m", 14, "Medium")

    LAYOUTS = [
        ("DATE=2026-10-12 / REGION=VN", "user_id=1..10000 -> 10,000 files (10KB)", "bucket=1..16 -> 16 solid files (128MB)"),
        ("DATE=2026-10-13 / REGION=VN", "user_id=1..10000 -> 10,000 files (10KB)", "bucket=1..16 -> 16 solid files (128MB)"),
        ("DATE=2026-10-14 / REGION=VN", "user_id=1..10000 -> 10,000 files (10KB)", "bucket=1..16 -> 16 solid files (128MB)"),
        ("DATE=2026-10-15 / REGION=VN", "user_id=1..10000 -> 10,000 files (10KB)", "bucket=1..16 -> 16 solid files (128MB)"),
        ("DATE=2026-10-16 / REGION=VN", "user_id=1..10000 -> 10,000 files (10KB)", "bucket=1..16 -> 16 solid files (128MB)"),
    ]

    for r in range(5):
        y0 = 530 + r * 95
        y1 = y0 + 82
        dir_name, n_txt, c_txt = LAYOUTS[r]
        
        if correct_active:
            rcol = CYAN
            rfill = mix(CELL_BG, CYAN, 0.15)
            f_txt = c_txt
            tag = "BUCKETED"
        elif naive_active:
            rcol = ROSE
            rfill = mix(CELL_BG, ROSE, 0.18)
            f_txt = n_txt
            tag = "TINY FILES"
        else:
            rcol = LINE_IDLE
            rfill = CELL_BG
            f_txt = "SCANNING DIRECTORY..."
            tag = "IDLE"

        rrect(d, (MX, y0, MX + GW, y1), 8, outline=rcol, fill=rfill, wdt=1.4, a=ag)
        text(d, (MX + 30, y0 + 26), dir_name, fc, TXT_BRIGHT, ag, "lm")
        text(d, (MX + 30, y0 + 58), f_txt, font("m", 12, "Medium"), mix(TXT_MID, rcol, 0.8), ag, "lm")
        text(d, (MX + GW - 30, y0 + 26), tag, font("m", 11, "Medium"), rcol, ag, "rm")

    draw_label(d, fi, "HIGH-CARDINALITY PARTITION: 50,000 TINY SCATTERED FILES", TL["lab1"][0], TL["transition"][0], a_extra=fade_out)
    draw_label(d, fi, "PARTITION BY DATE + BUCKET BY ID: 200 OPTIMAL FILES", TL["transition"][0] + 0.7, None,
               col=mix(TXT_DIM, CYAN, 0.55), a_extra=fade_out)

    callout(d, fi, TL["scale1"], "SMALL FILE METADATA EXPLOSION:",
            "NAMENODE SPENDS 90% TIME SCANNING DIRECTORY TREES", mix(TXT_DIM, ROSE, 0.7), fade_out)
    callout(d, fi, TL["scale2"], "OPTIMIZED DATA LAKE ARCHITECTURE:",
            "PRUNE PARTITIONS FIRST, BUCKET JOINS WITHOUT SHUFFLE", mix(TXT_DIM, CYAN, 0.75), fade_out)
    callout(d, fi, TL["bonus"], "GOLDEN STORAGE RULE:",
            "PARTITION LOW CARDINALITY  ·  BUCKET HIGH CARDINALITY", mix(VIOLET, CYAN, 0.4), fade_out)

    if correct_active:
        val, col = 200, CYAN
        c1, c2 = "FILE METADATA OVERHEAD", "200 CLEAN 128MB PARQUET FILES"
    elif resetting > 0:
        val, col = 50000, mix(ROSE, TXT_GHOST, resetting)
        c1, c2 = "FILE METADATA OVERHEAD", "50,000 SCATTERED 10KB FILES"
    else:
        val = int(round(p_naive * 50000)) if p_naive > 0 else 0
        col = ROSE
        c1, c2 = "FILE METADATA OVERHEAD", f"{val:,} SCATTERED 10KB FILES"
    draw_counter(d, fi, val, col, c1, c2, pulse_win=(9.3, 10.0), fade_out=fade_out)

    draw_bars(d, fi, [("OVER-PARTITION", 50000, ROSE), ("PART + BUCKET", 200, CYAN)], TL["bars"][0], 50000, fade_out)
    draw_payoff(d, fi, "250× METADATA REDUCTION", TL["bars"][0], fade_out)

"""Scene: Materialized View.
Naive: Standard View runs full aggregate scans across 1,000,000 rows on every single dashboard open (1M rows scanned).
Correct: Materialized View persists computed totals to disk; dashboard reads precomputed summary in 1 row (1 row scanned).
Counter = ROWS SCANNED / QUERY, 1000000 -> 1.
"""
from mcna_chrome import *

TITLE   = "Materialized View"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "COMPUTE ONCE · READ MANY"
PILL    = "1,000,000 rows scanned per query   ->   1-row precomputed summary read"
DUR     = 36.0

MX, GW = 84, 912

SFX = (
    [(3.0 + i * 0.5, 660, 0.05, 0.05, 0.30) for i in range(10)]
    + [(10.05, 520, 0.09, 0.4, 0.05)]
    + [(13.62, 180, 0.14, 0.35, 0.0), (13.62, 270, 0.07, 0.28, 0.0),
       (14.75, 140, 0.10, 0.45, 0.0), (15.8, 320, 0.09, 0.5, 0.0),
       (16.6, 420, 0.06, 0.4, 0.0), (17.7, 880, 0.08, 0.25, 0.0)]
    + [(18.0, 1180, 0.10, 0.3, 0.1)]
    + [(19.0 + i * 0.4, 900, 0.05, 0.08, 0.15) for i in range(10)]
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

    QUERY_LAYERS = [
        ("DASHBOARD CEO QUERY (REALTIME)", "TRIGGER 5 HEAVY JOINS + 4 GROUP BY", "READS PRE-BUILT AGGREGATE SUMMARY"),
        ("1,000,000 TRANSACTIONS TABLE", "FULL TABLE SCAN FROM DISK (1M ROWS)", "BYPASS RAW STORAGE COMPLETELY"),
        ("DATABASE CPU LOAD & MEMORY", "SPIKES TO 98% FOR 3.2 SECONDS", "CPU IDLE AT 1.2% (SERVED IN 2ms)"),
        ("REFRESH CADENCE STRATEGY", "RECALCULATES IDENTICAL HISTORIC DATA", "CRON REFRESH CONCURRENTLY HOURLY"),
    ]

    for r in range(4):
        y0 = 530 + r * 115
        y1 = y0 + 98
        title, n_desc, c_desc = QUERY_LAYERS[r]
        
        if correct_active:
            rcol = CYAN
            rfill = mix(CELL_BG, CYAN, 0.15)
            desc = c_desc
            tag = "INSTANT 2ms"
        elif naive_active:
            rcol = ROSE
            rfill = mix(CELL_BG, ROSE, 0.18)
            desc = n_desc
            tag = "FULL SCAN"
        else:
            rcol = LINE_IDLE
            rfill = CELL_BG
            desc = "SQL PIPELINE"
            tag = "READY"

        rrect(d, (MX, y0, MX + GW, y1), 8, outline=rcol, fill=rfill, wdt=1.4, a=ag)
        text(d, (MX + 30, y0 + 32), title, fc, TXT_BRIGHT, ag, "lm")
        text(d, (MX + 30, y0 + 68), desc, font("m", 12, "Medium"), mix(TXT_MID, rcol, 0.8), ag, "lm")
        text(d, (MX + GW - 30, y0 + 32), tag, font("m", 11, "Medium"), rcol, ag, "rm")

    draw_label(d, fi, "VIRTUAL VIEW: FULL RE-AGGREGATION ON EVERY SINGLE QUERY", TL["lab1"][0], TL["transition"][0], a_extra=fade_out)
    draw_label(d, fi, "MATERIALIZED VIEW: PERSIST SUMMARY ON DISK, 1-ROW LOOKUP", TL["transition"][0] + 0.7, None,
               col=mix(TXT_DIM, CYAN, 0.55), a_extra=fade_out)

    callout(d, fi, TL["scale1"], "WASTEFUL RE-COMPUTATION BURDEN:",
            "EVERY DASHBOARD CLICK PARSES MILLIONS OF UNCHANGED HISTORIC ROWS", mix(TXT_DIM, ROSE, 0.7), fade_out)
    callout(d, fi, TL["scale2"], "PRECOMPUTED READ CACHE:",
            "CALCULATE ONCE DURING INGEST  ·  SERVE INFINITE READS INSTANTLY", mix(TXT_DIM, CYAN, 0.75), fade_out)
    callout(d, fi, TL["bonus"], "ANALYTICS LAW:",
            "IF DATA CHANGES DAILY  ·  DON'T COMPUTE IT BY THE SECOND", mix(VIOLET, CYAN, 0.4), fade_out)

    if correct_active:
        val, col = 1, CYAN
        c1, c2 = "ROWS SCANNED / QUERY", "1 ROW SCANNED (0.0001% IO)"
    elif resetting > 0:
        val, col = 1000000, mix(ROSE, TXT_GHOST, resetting)
        c1, c2 = "ROWS SCANNED / QUERY", "1,000,000 ROWS SCANNED"
    else:
        val = int(round(p_naive * 1000000)) if p_naive > 0 else 0
        col = ROSE
        c1, c2 = "ROWS SCANNED / QUERY", f"{val:,} ROWS SCANNED"
    draw_counter(d, fi, val, col, c1, c2, pulse_win=(9.3, 10.0), fade_out=fade_out)

    draw_bars(d, fi, [("STANDARD VIEW", 1000000, ROSE), ("MATERIALIZED", 1, CYAN)], TL["bars"][0], 1000000, fade_out)
    draw_payoff(d, fi, "1,000x FASTER DASHBOARD READS", TL["bars"][0], fade_out)

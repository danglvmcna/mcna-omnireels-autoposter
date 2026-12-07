"""Scene: CDC vs Polling -- Database replication to Lakehouse.
Naive: Polling cron runs SELECT * every minute (1,440 queries/day).
Correct: Debezium streams WAL/Binlog events in real-time (0 query load).
Counter = DB QUERIES PER DAY, 1440 -> 0.
"""
from mcna_chrome import *

TITLE   = "Change Data Capture"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "LISTEN TO THE LOG · DON'T POLL THE TABLE"
PILL    = "SELECT * poll every minute   ->   stream transaction log"
DUR     = 36.0

MX, GW = 84, 912
DB_Y0, DB_Y1 = 530, 630
PIPE_Y0, PIPE_Y1 = 740, 830
LAKE_Y0, LAKE_Y1 = 940, 1040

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

    # 1. Production Database
    dcol = ROSE if naive_active else LINE_IDLE
    rrect(d, (MX, DB_Y0, MX + GW, DB_Y1), 10, outline=dcol, fill=mix(CELL_BG, dcol, 0.12 if naive_active else 0.0), wdt=1.8, a=ag)
    text(d, (W / 2, DB_Y0 + 30), "PRODUCTION DATABASE (10,000,000 ROWS)", ft, TXT_BRIGHT, ag, "mm", track=2)
    text(d, (W / 2, DB_Y0 + 70), "HEAVY FULL TABLE SCANNING..." if naive_active else "RUNNING NORMALLY · 0% QUERY OVERHEAD", fc, mix(TXT_DIM, dcol, 0.8), ag, "mm")

    # 2. Pipeline stream / Log reader
    ccol = CYAN if correct_active else LINE_IDLE
    rrect(d, (MX, PIPE_Y0, MX + GW, PIPE_Y1), 10, outline=ccol, fill=mix(CELL_BG, ccol, 0.12 if correct_active else 0.0), wdt=1.8, a=ag)
    text(d, (W / 2, PIPE_Y0 + 30), "CDC STREAM (DEBEZIUM + KAFKA)", ft, TXT_BRIGHT, ag, "mm", track=2)
    text(d, (W / 2, PIPE_Y0 + 65), "READING POSTGRES WAL / MYSQL BINLOG DIRECTLY" if correct_active else "IDLE", fc, mix(TXT_DIM, ccol, 0.8), ag, "mm")

    # 3. Data Lakehouse
    rrect(d, (MX, LAKE_Y0, MX + GW, LAKE_Y1), 10, outline=LINE_IDLE, fill=CELL_BG, wdt=1.6, a=ag)
    text(d, (W / 2, (LAKE_Y0 + LAKE_Y1) / 2), "DATA LAKEHOUSE / WAREHOUSE (REAL-TIME MIRROR)", ft, TXT_BRIGHT, ag, "mm", track=2)

    draw_label(d, fi, "PERIODIC POLLING: 1,440 HEAVY SCAN QUERIES / DAY", TL["lab1"][0], TL["transition"][0], a_extra=fade_out)
    draw_label(d, fi, "CHANGE DATA CAPTURE: 0 QUERIES · SUB-SECOND LATENCY", TL["transition"][0] + 0.7, None,
               col=mix(TXT_DIM, CYAN, 0.55), a_extra=fade_out)

    callout(d, fi, TL["scale1"], "SAME 10M TABLE, POLLING FREQUENCY:",
            "1,440 FULL TABLE QUERIES -> OVERLOADS PROD DB", mix(TXT_DIM, ROSE, 0.7), fade_out)
    callout(d, fi, TL["scale2"], "CDC VIA TRANSACTION LOG:",
            "0 QUERIES SENT -> CAPTURES INSERTS, UPDATES & DELETES", mix(TXT_DIM, CYAN, 0.75), fade_out)
    callout(d, fi, TL["bonus"], "INDUSTRY STANDARD CDC STACK:",
            "DEBEZIUM  ·  APACHE KAFKA  ·  APACHE ICEBERG  ·  FLINK", mix(VIOLET, CYAN, 0.4), fade_out)

    if correct_active:
        val, col = 0, CYAN
        c1, c2 = "DB QUERIES PER DAY", "0 QUERIES · PURE LOG STREAM"
    elif resetting > 0:
        val, col = 1440, mix(ROSE, TXT_GHOST, resetting)
        c1, c2 = "DB QUERIES PER DAY", "POLLING EVERY MINUTE"
    else:
        val = int(round(p_naive * 1440)) if p_naive > 0 else 0
        col = ROSE
        c1, c2 = "DB QUERIES PER DAY", "POLLING EVERY MINUTE"
    draw_counter(d, fi, val, col, c1, c2, pulse_win=(9.3, 10.0), fade_out=fade_out)

    draw_bars(d, fi, [("POLLING", 1440, ROSE), ("CDC STREAM", 0, CYAN)], TL["bars"][0], 1440, fade_out)
    draw_payoff(d, fi, "100% QUERY LOAD REMOVED", TL["bars"][0], fade_out)

"""Scene: Exponential Backoff with Jitter.
Naive: 6 failed clients all retry simultaneously at exactly 1.0s, creating thundering bursts (6 req/burst).
Correct: Exponential backoff (2^t) with random jitter spreads retries evenly across time (1 req/burst).
Counter = BURST CONCURRENCY, 6 -> 1.
"""
from mcna_chrome import *

TITLE   = "Retry with Jitter"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "WAIT LONGER EACH TIME · ADD JITTER"
PILL    = "synchronized 1s retry waves   ->   exponential backoff + jitter"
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

    RETRY_CLIENTS = [
        ("CLIENT A & CLIENT B", "RETRY AT t=1.0s (STAMPEDE COLLISION)", "BACKOFF t=1.2s + JITTER 0.1s -> SMOOTH"),
        ("CLIENT C & CLIENT D", "RETRY AT t=1.0s (SYNCHRONIZED SPIKE)", "BACKOFF t=2.4s + JITTER 0.4s -> SMOOTH"),
        ("CLIENT E & CLIENT F", "RETRY AT t=1.0s (503 OVERLOAD CONTINUES)", "BACKOFF t=4.8s + JITTER 0.8s -> SMOOTH"),
        ("DOWNSTREAM SERVER HEALTH", "CRASHES REPEATEDLY UNDER BURSTS (6 req/s)", "HEALTHY STEADY-STATE INGEST (1 req/s)"),
    ]

    for r in range(4):
        y0 = 530 + r * 115
        y1 = y0 + 98
        title, n_desc, c_desc = RETRY_CLIENTS[r]
        
        if correct_active:
            rcol = CYAN
            rfill = mix(CELL_BG, CYAN, 0.15)
            desc = c_desc
            tag = "DECORRELATED"
        elif naive_active:
            rcol = ROSE
            rfill = mix(CELL_BG, ROSE, 0.18)
            desc = n_desc
            tag = "BURST COLLISION"
        else:
            rcol = LINE_IDLE
            rfill = CELL_BG
            desc = "AWAITING RETRY"
            tag = "IDLE"

        rrect(d, (MX, y0, MX + GW, y1), 8, outline=rcol, fill=rfill, wdt=1.4, a=ag)
        text(d, (MX + 30, y0 + 32), title, fc, TXT_BRIGHT, ag, "lm")
        text(d, (MX + 30, y0 + 68), desc, font("m", 12, "Medium"), mix(TXT_MID, rcol, 0.8), ag, "lm")
        text(d, (MX + GW - 30, y0 + 32), tag, font("m", 11, "Medium"), rcol, ag, "rm")

    draw_label(d, fi, "FIXED RETRIES: ALL CLIENTS RETRY TOGETHER, DESTROYING RECOVERY", TL["lab1"][0], TL["transition"][0], a_extra=fade_out)
    draw_label(d, fi, "EXPONENTIAL JITTER: RETRIES SCATTERED OVER TIME, ZERO BURSTS", TL["transition"][0] + 0.7, None,
               col=mix(TXT_DIM, CYAN, 0.55), a_extra=fade_out)

    callout(d, fi, TL["scale1"], "THUNDERING HERD COLLISION:",
            "CONSTANT RETRY INTERVALS LOCK CLIENTS INTO SYNCHRONIZED WAVE STRIKES", mix(TXT_DIM, ROSE, 0.7), fade_out)
    callout(d, fi, TL["scale2"], "FULL JITTER DECORRELATION:",
            "SLEEP = RANDOM(0, MIN(CAP, BASE * 2^ATTEMPT))  ·  SPREADS TRAFFIC", mix(TXT_DIM, CYAN, 0.75), fade_out)
    callout(d, fi, TL["bonus"], "DISTRIBUTED LAW:",
            "IF EVERYONE RETRIES AT ONCE  ·  NO ONE GETS THROUGH", mix(VIOLET, CYAN, 0.4), fade_out)

    if correct_active:
        val, col = 1, CYAN
        c1, c2 = "BURST REQUESTS / SEC", "1 REQ/SEC (STEADY STREAM)"
    elif resetting > 0:
        val, col = 6, mix(ROSE, TXT_GHOST, resetting)
        c1, c2 = "BURST REQUESTS / SEC", "6 REQ/SEC (DESTRUCTIVE SPIKE)"
    else:
        val = int(round(p_naive * 6)) if p_naive > 0 else 0
        col = ROSE
        c1, c2 = "BURST REQUESTS / SEC", f"{val} REQ/SEC (DESTRUCTIVE SPIKE)"
    draw_counter(d, fi, val, col, c1, c2, pulse_win=(9.3, 10.0), fade_out=fade_out)

    draw_bars(d, fi, [("CONSTANT RETRY", 6, ROSE), ("JITTER BACKOFF", 1, CYAN)], TL["bars"][0], 6, fade_out)
    draw_payoff(d, fi, "100% COLLISION FREE RETRIES", TL["bars"][0], fade_out)

"""Scene: KV Cache -- Autoregressive LLM token generation.
Naive: token 500 recomputes all past 499 tokens (500 tokens computed).
Correct: Key & Value vectors cached in VRAM (1 token computed).
Counter = TOKENS RECOMPUTED, 500 -> 1.
"""
from mcna_chrome import *

TITLE   = "KV Cache"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "REMEMBER PAST TOKENS · DON'T RECALCULATE"
PILL    = "recompute all past tokens   ->   cache Keys & Values"
DUR     = 36.0

MX, GW = 84, 912
T_Y0, T_Y1 = 530, 600
C_Y0, C_Y1 = 740, 830
O_Y0, O_Y1 = 960, 1020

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

    # 1. Past Tokens bar
    rrect(d, (MX, T_Y0, MX + GW, T_Y1), 8, outline=LINE_IDLE, fill=CELL_BG, wdt=1.4, a=ag)
    text(d, (W / 2, (T_Y0 + T_Y1) / 2), "PROMPT CONTEXT (TOKENS 1 TO 499)", ft, TXT_DIM, ag, "mm", track=2)

    # 2. Middle: KV Cache in GPU VRAM
    mcol = CYAN if correct_active else (ROSE if naive_active else LINE_IDLE)
    mtxt = "GPU VRAM: KEY & VALUE VECTORS CACHED" if correct_active else ("RECALCULATING FULL ATTENTION MATRIX" if naive_active else "GPU ATTENTION ENGINE")
    rrect(d, (MX, C_Y0, MX + GW, C_Y1), 10, outline=mcol, fill=mix(PILL_BG, mcol, 0.12 if (correct_active or naive_active) else 0.0), wdt=1.8, a=ag)
    text(d, (W / 2, (C_Y0 + C_Y1) / 2), mtxt, ft, mix(TXT_BRIGHT, mcol, 0.8), ag, "mm", track=2)

    # 3. Bottom: Output Token 500
    rrect(d, (W / 2 - 180, O_Y0, W / 2 + 180, O_Y1), 8, outline=mcol, fill=mix(CELL_BG, mcol, 0.15), wdt=1.6, a=ag)
    text(d, (W / 2, (O_Y0 + O_Y1) / 2), "NEW TOKEN 500", ft, TXT_BRIGHT, ag, "mm")

    draw_label(d, fi, "WITHOUT CACHE: O(N²) ATTENTION RECOMPUTED", TL["lab1"][0], TL["transition"][0], a_extra=fade_out)
    draw_label(d, fi, "WITH KV CACHE: O(N) LINEAR GENERATION SPEED", TL["transition"][0] + 0.7, None,
               col=mix(TXT_DIM, CYAN, 0.55), a_extra=fade_out)

    callout(d, fi, TL["scale1"], "SAME PROMPT, GROWING CONTEXT:",
            "TOKEN 500 RE-EVALUATES ALL 499 PAST TOKENS", mix(TXT_DIM, ROSE, 0.7), fade_out)
    callout(d, fi, TL["scale2"], "KV CACHE IN GPU VRAM:",
            "TOKEN 500 ONLY COMPUTES 1 NEW QUERY VECTOR", mix(TXT_DIM, CYAN, 0.75), fade_out)
    callout(d, fi, TL["bonus"], "USED IN MODERN INFERENCE ENGINES:",
            "VLLM  ·  HUGGINGFACE  ·  TENSORRT-LLM  ·  OLLAMA", mix(VIOLET, CYAN, 0.4), fade_out)

    if correct_active:
        val, col = 1, CYAN
        c1, c2 = "TOKENS RECOMPUTED", "1 TOKEN COMPUTED PER STEP"
    elif resetting > 0:
        val, col = 500, mix(ROSE, TXT_GHOST, resetting)
        c1, c2 = "TOKENS RECOMPUTED", "ALL 500 TOKENS RE-EVALUATED"
    else:
        val = int(round(p_naive * 500)) if p_naive > 0 else 0
        col = ROSE
        c1, c2 = "TOKENS RECOMPUTED", "ALL 500 TOKENS RE-EVALUATED"
    draw_counter(d, fi, val, col, c1, c2, pulse_win=(9.3, 10.0), fade_out=fade_out)

    draw_bars(d, fi, [("WITHOUT CACHE", 500, ROSE), ("KV CACHE", 1, CYAN)], TL["bars"][0], 500, fade_out)
    draw_payoff(d, fi, "10× FASTER GENERATION", TL["bars"][0], fade_out)

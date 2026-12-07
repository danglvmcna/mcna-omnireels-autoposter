"""Scene: Reranking in RAG Systems.
Naive: Bi-Encoder vector search passes 20 noisy chunks, golden chunk at #15 (80% irrelevant).
Correct: Cross-Encoder scores (query, chunk) pairs, promoting golden chunk to #1 (10% noise).
Counter = IRRELEVANT CONTEXT, 80% -> 10%.
"""
from mcna_chrome import *

TITLE   = "Reranking RAG"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "RETRIEVE WIDE · RERANK NARROW"
PILL    = "noisy top-20 chunks   ->   Cross-Encoder top-3 precision"
DUR     = 36.0

MX, GW = 84, 912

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

    CHUNKS = [
        ("RANK #1: CHUNK-104 (REVENUE CLAUSE)", "Cosine Sim: 0.81 (Keyword match only)", "Reranker Score: 0.98 [TRUE ANSWER PROMOTED]"),
        ("RANK #2: CHUNK-022 (AUDIT POLICY)", "Cosine Sim: 0.79 (Superficial similarity)", "Reranker Score: 0.94 [SUPPORTING DETAIL]"),
        ("RANK #3: CHUNK-089 (TAX FOOTNOTE)", "Cosine Sim: 0.77 (Irrelevant context)", "Reranker Score: 0.91 [KEY DEFINITION]"),
        ("RANK #4..20: CHUNKS-01..19 (NOISE)", "17 irrelevant chunks flooding prompt (80% noise)", "Pruned completely from LLM context (10% noise)"),
    ]

    for r in range(4):
        y0 = 530 + r * 115
        y1 = y0 + 98
        title, n_desc, c_desc = CHUNKS[r]
        
        if correct_active:
            rcol = CYAN
            rfill = mix(CELL_BG, CYAN, 0.15)
            desc = c_desc
            tag = "CROSS-ENCODER"
        elif naive_active:
            rcol = ROSE
            rfill = mix(CELL_BG, ROSE, 0.18)
            desc = n_desc
            tag = "BI-ENCODER NOISE"
        else:
            rcol = LINE_IDLE
            rfill = CELL_BG
            desc = "STANDBY"
            tag = "WAITING"

        rrect(d, (MX, y0, MX + GW, y1), 8, outline=rcol, fill=rfill, wdt=1.4, a=ag)
        text(d, (MX + 30, y0 + 32), title, fc, TXT_BRIGHT, ag, "lm")
        text(d, (MX + 30, y0 + 68), desc, font("m", 12, "Medium"), mix(TXT_MID, rcol, 0.8), ag, "lm")
        text(d, (MX + GW - 30, y0 + 32), tag, font("m", 11, "Medium"), rcol, ag, "rm")

    draw_label(d, fi, "RAW VECTOR SEARCH: 80% IRRELEVANT CHUNKS IN PROMPT", TL["lab1"][0], TL["transition"][0], a_extra=fade_out)
    draw_label(d, fi, "TWO-STAGE RAG: RETRIEVE 25 WIDE -> RERANK 3 NARROW", TL["transition"][0] + 0.7, None,
               col=mix(TXT_DIM, CYAN, 0.55), a_extra=fade_out)

    callout(d, fi, TL["scale1"], "BLIND COSINE SIMILARITY:",
            "GOLDEN CHUNK BURIED AT POSITION 15 IN LLM CONTEXT", mix(TXT_DIM, ROSE, 0.7), fade_out)
    callout(d, fi, TL["scale2"], "CROSS-ENCODER RE-SCORING:",
            "DEEP ATTENTION PINPOINTS TRUE SEMANTIC RELEVANCE", mix(TXT_DIM, CYAN, 0.75), fade_out)
    callout(d, fi, TL["bonus"], "PRODUCTION RAG PATTERN:",
            "RETRIEVE WIDE  ·  RERANK NARROW  ·  FEED CLEAN PROMPTS", mix(VIOLET, CYAN, 0.4), fade_out)

    if correct_active:
        val, col = 10, CYAN
        c1, c2 = "IRRELEVANT CONTEXT", "10% PURE TARGETED CHUNKS"
    elif resetting > 0:
        val, col = 80, mix(ROSE, TXT_GHOST, resetting)
        c1, c2 = "IRRELEVANT CONTEXT", "80% NOISY CONTEXT DISTRACTION"
    else:
        val = int(round(p_naive * 80)) if p_naive > 0 else 0
        col = ROSE
        c1, c2 = "IRRELEVANT CONTEXT", f"{val}% NOISY CONTEXT DISTRACTION"
    draw_counter(d, fi, f"{val}%", col, c1, c2, pulse_win=(9.3, 10.0), fade_out=fade_out)

    draw_bars(d, fi, [("BI-ENCODER", 80, ROSE), ("RERANKER", 10, CYAN)], TL["bars"][0], 80, fade_out)
    draw_payoff(d, fi, "8× LESS PROMPT NOISE & HIGHER ACCURACY", TL["bars"][0], fade_out)

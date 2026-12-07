"""Scene: ReAct Loop -- AI reasoning + acting vs hallucinating.
Naive: Direct prompt generation guesses answers (hallucination 60%).
Correct: ReAct Loop runs Thought -> Action -> Observation (hallucination 0%).
Counter = HALLUCINATION RATE, 60% -> 0%.
"""
from mcna_chrome import *

TITLE   = "ReAct Loop"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "THINK BEFORE TOOL · OBSERVE BEFORE ANSWER"
PILL    = "direct LLM hallucination 60%   ->   Thought-Action-Obs loop"
DUR     = 36.0

MX, GW = 84, 912
N_ROWS = 10
ROW_H = 54

SFX = (
    [(3.0 + i * 0.5, 660, 0.05, 0.05, 0.30) for i in range(12)]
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

    ITEMS = [
        ("CALCULATE Q3 REVENUE", "Direct guess (no SQL)", "Thought -> SQL -> Obs: $14.2M"),
        ("USER PURCHASE HISTORY", "Fabricated order list", "Thought -> DB Query -> Obs: 3 items"),
        ("SEARCH PRODUCT SPECS", "Outdated hallucination", "Thought -> Search API -> Verified"),
        ("COMPARE 2 DOCUMENTS", "Missed section 4", "Thought -> Doc Parser -> Full diff"),
        ("CUSTOMER SUPPORT INTENT", "Assumed refund rule", "Thought -> Policy DB -> Accurate FAQ"),
    ]

    for r in range(5):
        y0 = 530 + r * (ROW_H * 2)
        y1 = y0 + (ROW_H * 2) - 10
        q, n_ans, c_ans = ITEMS[r]
        
        if correct_active:
            rcol = CYAN
            rfill = mix(CELL_BG, CYAN, 0.15)
            ans_txt = c_ans
            tag_txt = "REACT VERIFIED"
        elif naive_active:
            rcol = ROSE
            rfill = mix(CELL_BG, ROSE, 0.18)
            ans_txt = n_ans
            tag_txt = "HALLUCINATION"
        else:
            rcol = LINE_IDLE
            rfill = CELL_BG
            ans_txt = "PENDING EXECUTION"
            tag_txt = "WAITING"

        rrect(d, (MX, y0, MX + GW, y1), 8, outline=rcol, fill=rfill, wdt=1.4, a=ag)
        text(d, (MX + 30, y0 + 26), f"QUERY #{r+1}: {q}", fc, TXT_BRIGHT, ag, "lm")
        text(d, (MX + 30, y0 + 64), ans_txt, font("m", 13, "Medium"), mix(TXT_MID, rcol, 0.8), ag, "lm")
        text(d, (MX + GW - 30, y0 + 26), tag_txt, font("m", 11, "Medium"), rcol, ag, "rm")

    draw_label(d, fi, "DIRECT LLM GENERATION: 60% HALLUCINATION RATE", TL["lab1"][0], TL["transition"][0], a_extra=fade_out)
    draw_label(d, fi, "REACT LOOP (THOUGHT -> ACTION -> OBS): 0% ERROR", TL["transition"][0] + 0.7, None,
               col=mix(TXT_DIM, CYAN, 0.55), a_extra=fade_out)

    callout(d, fi, TL["scale1"], "WITHOUT VERIFICATION TOOLS:",
            "60% OF DATA ANSWERS CONTAIN FABRICATED FIGURES", mix(TXT_DIM, ROSE, 0.7), fade_out)
    callout(d, fi, TL["scale2"], "REACT AGENT REASONING CYCLE:",
            "FETCH REAL OBSERVATION DATA BEFORE ANSWERING", mix(TXT_DIM, CYAN, 0.75), fade_out)
    callout(d, fi, TL["bonus"], "THE AI AGENT GOLD STANDARD:",
            "THOUGHT  ·  ACTION  ·  OBSERVATION  ·  FINAL ANSWER", mix(VIOLET, CYAN, 0.4), fade_out)

    if correct_active:
        val, col = 0, CYAN
        c1, c2 = "HALLUCINATION RATE", "0% VERIFIED WITH TOOL DATA"
    elif resetting > 0:
        val, col = 60, mix(ROSE, TXT_GHOST, resetting)
        c1, c2 = "HALLUCINATION RATE", "60% FABRICATED GUESSES"
    else:
        val = int(round(p_naive * 60)) if p_naive > 0 else 0
        col = ROSE
        c1, c2 = "HALLUCINATION RATE", f"{val}% FABRICATED GUESSES"
    draw_counter(d, fi, f"{val}%", col, c1, c2, pulse_win=(9.3, 10.0), fade_out=fade_out)

    draw_bars(d, fi, [("DIRECT LLM", 60, ROSE), ("REACT LOOP", 0, CYAN)], TL["bars"][0], 60, fade_out)
    draw_payoff(d, fi, "100% RELIABLE AGENT RESPONSES", TL["bars"][0], fade_out)

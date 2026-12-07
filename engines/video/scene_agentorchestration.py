"""Scene: AI Agent Orchestration -- 1 monolithic Agent with 10 tools vs Orchestrator delegating to 3 specialized workers.

Naive: 1 Agent with 3000-word system prompt calls wrong tools and crashes (8 tool conflicts).
Correct: Orchestrator routes intent to 3 specialized worker agents (0 tool conflicts).
Counter = TOOL CONFLICTS, 8 -> 0.
"""
from mcna_chrome import *

TITLE   = "AI Agent Orchestration"
HANDLE  = "#LeVietDang    ·    #DA"
TAGLINE = "SPECIALIZE THE AGENTS · DON'T OVERLOAD ONE"
PILL    = "1 agent om 10 tools   ->   orchestrator + 3 worker"
DUR     = 40.0

NTOOLS = 8
MX, GW = 84, 912
O_Y0, O_Y1 = 530, 600        # Orchestrator / User query box
BUS_Y0, BUS_Y1 = 730, 780    # Dispatcher bus
W_Y0, W_Y1 = 920, 990        # Worker agents / tools

SFX = (
    [(3.0 + i * (7.0 / NTOOLS), 660, 0.05, 0.05, 0.30) for i in range(NTOOLS)]
    + [(10.05, 520, 0.09, 0.4, 0.05)]
    + [(13.62, 180, 0.14, 0.35, 0.0), (13.62, 270, 0.07, 0.28, 0.0),
       (14.75, 140, 0.10, 0.45, 0.0), (15.8, 320, 0.09, 0.5, 0.0),
       (16.6, 420, 0.06, 0.4, 0.0), (17.7, 880, 0.08, 0.25, 0.0)]
    + [(18.0, 1180, 0.10, 0.3, 0.1)]
    + [(19.0 + i * 0.4, 900, 0.05, 0.08, 0.15) for i in range(3)]
    + [(25.05, 520, 0.10, 0.45, 0.0)]
    + [(28.65, 620, 0.08, 0.4, 0.1)]
    + [(32.9, 300, 0.09, 0.5, 0.0), (34.3, 660, 0.08, 0.5, 0.0), (34.3, 990, 0.05, 0.45, 0.0)]
)

TL = dict(grid=(1.1, 2.6), lab1=(2.4, 3.0), naive=(3.0, 10.0), scale1=(10.3, 13.3),
          reset=(13.6, 14.6), transition=(14.6, 18.0), correct=(18.0, 25.0),
          scale2=(25.3, 28.3), bonus=(28.6, 31.6), bars=(32.8, 36.2))

WORKERS = [
    ("RESEARCH AGENT", "DocSearch · WebSearch · Reader"),
    ("DATA SQL AGENT", "QueryDB · Aggregation · SchemaCheck"),
    ("WRITER AGENT",   "DraftEmail · FormatReport · Notify")
]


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

    ag = ease(seg(fi, *TL["grid"])) * fade_out
    ft = font("m", 18, "Medium")

    # 1. Top box: User Request / Orchestrator
    box_col = CYAN if correct_active else (ROSE if naive_active else LINE_IDLE)
    rrect(d, (W / 2 - 240, O_Y0, W / 2 + 240, O_Y1), 10, outline=box_col, fill=CELL_BG, wdt=1.8, a=ag)
    top_label = "ROUTER / ORCHESTRATOR AGENT" if correct_active else "MONOLITHIC AI AGENT (1 PROMPT)"
    sub_label = "Classifies intent -> delegates 3 clean roles" if correct_active else "Prompt > 3,000 words + 10 tool definitions"
    text(d, (W / 2, (O_Y0 + O_Y1) / 2 - 10), top_label, ft, TXT_BRIGHT, ag, "mm", track=1)
    text(d, (W / 2, (O_Y0 + O_Y1) / 2 + 16), sub_label, font("m", 14, "Medium"), TXT_DIM, ag, "mm", track=2)

    # 2. Middle bus: Dispatcher vs Overloaded Tool Context
    bus_col = ROSE if naive_active else (CYAN if correct_active else LINE_IDLE)
    bus_txt = "TOOL HALLUCINATION (WRONG ARGS & COLLISION)" if naive_active else ("ROUTER DISPATCH (INTENT ROUTED ACCURATELY)" if correct_active else "AGENT TOOL BUS")
    rrect(d, (MX, BUS_Y0, MX + GW, BUS_Y1), 8,
          outline=mix(LINE_IDLE, bus_col, 0.8 if (naive_active or correct_active) else 0.2),
          fill=mix(PILL_BG, bus_col, 0.10 if naive_active else (0.06 if correct_active else 0.0)),
          wdt=1.6, a=ag)
    text(d, (W / 2, (BUS_Y0 + BUS_Y1) / 2), bus_txt, font("m", 16, "Medium"),
         mix(TXT_DIM, bus_col, 0.9 if (naive_active or correct_active) else 0.4), ag, "mm", track=3)

    # 3. Bottom Layer:
    if naive_active:
        # Show 8 cluttered conflicting tool calls in red
        bw = (GW - 7 * 12) / 8
        for i in range(8):
            x0 = MX + i * (bw + 12)
            x1 = x0 + bw
            prog = p_naive * 8
            active = i <= int(prog)
            col = ROSE if active else LINE_IDLE
            rrect(d, (x0, W_Y0, x1, W_Y1), 6, outline=col, fill=mix(CELL_BG, ROSE, 0.15 if active else 0.0), wdt=1.4, a=ag*k)
            text(d, ((x0 + x1) / 2, (W_Y0 + W_Y1) / 2 - 8), f"TOOL {i+1}", font("m", 13, "Bold"), col, ag*k, "mm")
            text(d, ((x0 + x1) / 2, (W_Y0 + W_Y1) / 2 + 12), "CONFLICT" if active else "idle", font("m", 10, "Medium"), col, ag*k, "mm")
            # Downward connection lines
            d.line([( (x0+x1)/2, BUS_Y1 ), ( (x0+x1)/2, W_Y0 )], fill=rgba(ROSE, 0.5 * k * (1.0 if active else 0.2)), width=2)
    elif correct_active:
        # Show 3 specialized worker agents in cyan
        bw = (GW - 2 * 24) / 3
        for i, (name, tools) in enumerate(WORKERS):
            x0 = MX + i * (bw + 24)
            x1 = x0 + bw
            col = CYAN
            rrect(d, (x0, W_Y0 - 10, x1, W_Y1 + 10), 8, outline=col, fill=mix(CELL_BG, CYAN, 0.10), wdt=1.6, a=ag)
            text(d, ((x0 + x1) / 2, (W_Y0 + W_Y1) / 2 - 12), name, font("m", 16, "Bold"), TXT_BRIGHT, ag, "mm", track=1)
            text(d, ((x0 + x1) / 2, (W_Y0 + W_Y1) / 2 + 14), tools, font("m", 11, "Medium"), CYAN, ag, "mm", track=2)
            # Dispatch connection lines
            d.line([( W / 2, BUS_Y1 ), ( (x0+x1)/2, W_Y0 - 10 )], fill=rgba(CYAN, 0.6), width=2)


def render_frame(fi):
    im = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(im)

    p_naive = seg(fi, *TL["naive"])
    resetting = ease(seg(fi, *TL["reset"]))
    p_correct = seg(fi, *TL["correct"])
    naive_active = p_naive > 0 and resetting < 1
    correct_active = p_correct > 0

    if correct_active:
        ctr = 0.0
    elif naive_active:
        ctr = min(8.0, 1.0 + p_naive * 7.0) * (1.0 - resetting)
    else:
        ctr = 8.0 if resetting < 1 else 0.0

    fade_out = 1 - ease(seg(fi, DUR - 1.2, DUR))
    header(d, fi, TITLE, HANDLE, TAGLINE, PILL, fade_out=fade_out)
    metric_counter(d, fi, "TOOL CONFLICTS", ctr, 8, ROSE, CYAN, fade_out=fade_out)
    body(d, fi, fade_out)

    callout(d, fi, TL["naive"], "1 AGENT ÔM HẾT 10 TOOLS", "PROMPT DÀI LÀM GỌI NHẦM LỆNH", ROSE, fade_out)
    callout(d, fi, TL["correct"], "ORCHESTRATOR + 3 WORKERS", "MỖI AGENT LO ĐÚNG 1 NHÓM VIỆC", CYAN, fade_out)

    return im

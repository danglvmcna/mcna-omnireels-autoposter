import os, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

# Canvas Setup: 9:16 (1080x1920) rendered at 2x scale for crisp anti-aliasing
SCALE = 2
W, H = 1080 * SCALE, 1920 * SCALE  # 2160 x 3840
MARGIN = 70 * SCALE

# Dark Mode Cyber Palette
BG_COLOR       = (11, 15, 25)       # Deep Obsidian
CARD_BG        = (19, 24, 38)       # Slate Card
CARD_BORDER    = (38, 47, 71)       # Subtle border
CODE_BG        = (15, 20, 32)       # Editor surface
TEXT_WHITE     = (243, 244, 246)
TEXT_MUTED     = (148, 163, 184)
TEXT_DIM       = (100, 116, 139)
RED_ACCENT     = (239, 68, 68)      # Danger / Junior
RED_BG         = (38, 20, 26)
GREEN_ACCENT   = (34, 197, 94)      # Fix / Senior
GREEN_BG       = (18, 36, 28)
YELLOW_ACCENT  = (245, 158, 11)     # Warning / Highlight
CYAN_ACCENT    = (56, 189, 248)     # Accent / Links
PURPLE_ACCENT  = (168, 85, 247)    # Keyword

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(BASE_DIR, "assets", "fonts")
LOGO_PATH = os.path.join(BASE_DIR, "assets", "logo-mcna.png")

_font_cache = {}
def get_font(weight, size):
    key = (weight, size)
    if key not in _font_cache:
        path = os.path.join(FONT_DIR, f"Inter-{weight}.ttf")
        if not os.path.exists(path):
            path = r"C:\MediaMCNA\Video\_engine\PJS.ttf"
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]

def get_mono_font(size):
    key = ("mono", size)
    if key not in _font_cache:
        path = r"C:\MediaMCNA\Video\_engine\JBM.ttf"
        if not os.path.exists(path):
            path = os.path.join(FONT_DIR, "mono", "RobotoMono-Medium.ttf")
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]

# Pre-render base background
def make_base_bg():
    img = Image.new("RGBA", (W, H), BG_COLOR)
    d = ImageDraw.Draw(img)
    # Subtle dot grid
    for x in range(60*SCALE, W, 80*SCALE):
        for y in range(60*SCALE, H, 80*SCALE):
            d.ellipse([x-2, y-2, x+2, y+2], fill=(30, 41, 59, 120))
    # Top / Bottom vignette
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W//2 - 600*SCALE, -200*SCALE, W//2 + 600*SCALE, 600*SCALE], fill=(56, 189, 248, 25))
    gd.ellipse([W//2 - 500*SCALE, H - 600*SCALE, W//2 + 500*SCALE, H + 200*SCALE], fill=(168, 85, 247, 20))
    return Image.alpha_composite(img, glow)

BASE_BG = make_base_bg()

# Pre-load logo
logo_img = None
if os.path.exists(LOGO_PATH):
    try:
        logo_raw = Image.open(LOGO_PATH).convert("RGBA")
        logo_w = 90 * SCALE
        logo_h = int(logo_raw.height * (logo_w / logo_raw.width))
        logo_img = logo_raw.resize((logo_w, logo_h), Image.Resampling.LANCZOS)
    except: pass

def draw_rounded_rect(draw, box, radius, fill=None, outline=None, width=1):
    box = [int(round(x)) for x in box]
    draw.rounded_rectangle(box, radius=int(round(radius)), fill=fill, outline=outline, width=int(round(width)))

def base_slide(index, total, category_name="PYTHON SENIOR ARCHITECTURE"):
    img = BASE_BG.copy()
    d = ImageDraw.Draw(img, "RGBA")

    # Header
    top_y = 65 * SCALE
    if logo_img:
        img.paste(logo_img, (MARGIN, top_y), logo_img)
        title_x = MARGIN + 110 * SCALE
    else:
        title_x = MARGIN

    d.text((title_x, top_y + 10*SCALE), "MCNA TECHNOLOGY SCHOOL", font=get_font(800, 24*SCALE), fill=TEXT_WHITE)
    d.text((title_x, top_y + 44*SCALE), category_name.upper(), font=get_font(600, 18*SCALE), fill=CYAN_ACCENT)

    # Page indicator badge (e.g. 02 / 07)
    pill_w = 110 * SCALE
    pill_x = W - MARGIN - pill_w
    d.rounded_rectangle([pill_x, top_y + 8*SCALE, pill_x + pill_w, top_y + 54*SCALE], radius=12*SCALE, fill=(30, 41, 59), outline=CARD_BORDER, width=2)
    page_str = f"{index:02d} / {total:02d}"
    d.text((pill_x + 18*SCALE, top_y + 17*SCALE), page_str, font=get_mono_font(18*SCALE), fill=TEXT_WHITE)

    # Footer
    bot_y = H - 90 * SCALE
    d.line([MARGIN, bot_y - 20*SCALE, W - MARGIN, bot_y - 20*SCALE], fill=CARD_BORDER, width=2)
    d.text((MARGIN, bot_y), "mcna.vn  •  Nurturing a Digital Vietnam", font=get_font(500, 18*SCALE), fill=TEXT_MUTED)
    d.text((W - MARGIN - 260*SCALE, bot_y), "Hotline: 0939.866.825", font=get_font(600, 18*SCALE), fill=TEXT_MUTED)

    return img, d

def save_slide(img, index, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{index}.png")
    # Resize down from 2x (2160x3840) to 1x (1080x1920) for supreme sharpness
    final = img.convert("RGB").resize((1080, 1920), Image.Resampling.LANCZOS)
    final.save(out_path, quality=95)
    return out_path

# ==============================================================================
# SLIDE 1: WARNING CHEAT-SHEET COVER
# ==============================================================================
def render_dark_cover(index, total, out_dir, category, badge_text, title_lines, subtitle, steps):
    img, d = base_slide(index, total, category)
    
    # Hero Tag Pill
    y = 200 * SCALE
    draw_rounded_rect(d, [MARGIN, y, MARGIN + 380*SCALE, y + 54*SCALE], radius=14*SCALE, fill=(45, 20, 25), outline=RED_ACCENT, width=2)
    d.text((MARGIN + 24*SCALE, y + 12*SCALE), badge_text.upper(), font=get_font(800, 20*SCALE), fill=(255, 120, 120))

    # Main Headline Lines
    y += 90 * SCALE
    for text_part, col in title_lines:
        c = TEXT_WHITE if col == "white" else (RED_ACCENT if col == "red" else (GREEN_ACCENT if col == "green" else (YELLOW_ACCENT if col == "yellow" else CYAN_ACCENT)))
        d.text((MARGIN, y), text_part, font=get_font(900, 56*SCALE), fill=c)
        y += 76 * SCALE

    # Subtitle / Hook description
    y += 24 * SCALE
    draw_rounded_rect(d, [MARGIN, y, W - MARGIN, y + 190*SCALE], radius=20*SCALE, fill=CARD_BG, outline=CARD_BORDER, width=2)
    words = subtitle.split()
    line1 = " ".join(words[:11])
    line2 = " ".join(words[11:22])
    line3 = " ".join(words[22:])
    d.text((MARGIN + 36*SCALE, y + 30*SCALE), line1, font=get_font(500, 24*SCALE), fill=TEXT_MUTED)
    if line2: d.text((MARGIN + 36*SCALE, y + 74*SCALE), line2, font=get_font(500, 24*SCALE), fill=TEXT_MUTED)
    if line3: d.text((MARGIN + 36*SCALE, y + 118*SCALE), line3, font=get_font(500, 24*SCALE), fill=TEXT_MUTED)

    # 3 Steps Flow Journey Cards
    y += 250 * SCALE
    card_w = (W - MARGIN*2 - 40*SCALE) // 3
    for i, (tag_no, tag_title, tag_sub) in enumerate(steps):
        cx = MARGIN + i * (card_w + 20*SCALE)
        draw_rounded_rect(d, [cx, y, cx + card_w, y + 240*SCALE], radius=20*SCALE, fill=(24, 30, 48), outline=CARD_BORDER, width=2)
        d.text((cx + 24*SCALE, y + 28*SCALE), tag_no, font=get_mono_font(20*SCALE), fill=CYAN_ACCENT)
        d.text((cx + 24*SCALE, y + 78*SCALE), tag_title, font=get_font(800, 24*SCALE), fill=TEXT_WHITE)
        d.text((cx + 24*SCALE, y + 130*SCALE), tag_sub, font=get_font(500, 18*SCALE), fill=TEXT_MUTED)

    # Swipe Prompt Box
    y = H - 240 * SCALE
    draw_rounded_rect(d, [MARGIN, y, W - MARGIN, y + 90*SCALE], radius=20*SCALE, fill=(30, 41, 59), outline=CYAN_ACCENT, width=2)
    d.text((MARGIN + 40*SCALE, y + 26*SCALE), ">>  VUỐT SANG ĐỂ XEM BẢN CHẤT & CÁCH SỬA", font=get_font(800, 24*SCALE), fill=CYAN_ACCENT)
    d.text((W - MARGIN - 180*SCALE, y + 28*SCALE), "1 / 7", font=get_mono_font(22*SCALE), fill=TEXT_WHITE)

    return save_slide(img, index, out_dir)

# ==============================================================================
# SLIDE 3: BEFORE VS AFTER SPLIT SLIDE (SAVE MAGNET)
# ==============================================================================
def render_dark_before_after(index, total, out_dir, category, eyebrow, title, junior_info, senior_info):
    img, d = base_slide(index, total, category)

    y = 190 * SCALE
    # Eyebrow & Headline
    draw_rounded_rect(d, [MARGIN, y, MARGIN + 280*SCALE, y + 46*SCALE], radius=10*SCALE, fill=(30, 41, 59), outline=CYAN_ACCENT, width=1)
    d.text((MARGIN + 20*SCALE, y + 10*SCALE), eyebrow.upper(), font=get_font(700, 18*SCALE), fill=CYAN_ACCENT)
    
    y += 70 * SCALE
    d.text((MARGIN, y), title, font=get_font(900, 44*SCALE), fill=TEXT_WHITE)

    # JUNIOR CARD (RED)
    y += 80 * SCALE
    j_h = 370 * SCALE
    draw_rounded_rect(d, [MARGIN, y, W - MARGIN, y + j_h], radius=24*SCALE, fill=RED_BG, outline=RED_ACCENT, width=3)
    # Badge
    d.rounded_rectangle([MARGIN + 30*SCALE, y + 24*SCALE, MARGIN + 320*SCALE, y + 68*SCALE], radius=10*SCALE, fill=(60, 20, 25), outline=RED_ACCENT, width=1)
    d.text((MARGIN + 48*SCALE, y + 33*SCALE), "[X]  JUNIOR ANTI-PATTERN", font=get_font(800, 18*SCALE), fill=(255, 120, 120))
    d.text((MARGIN + 30*SCALE, y + 90*SCALE), junior_info["label"], font=get_font(800, 28*SCALE), fill=TEXT_WHITE)
    
    # Code box inside
    draw_rounded_rect(d, [MARGIN + 30*SCALE, y + 140*SCALE, W - MARGIN - 30*SCALE, y + 260*SCALE], radius=14*SCALE, fill=CODE_BG, outline=CARD_BORDER, width=2)
    d.text((MARGIN + 50*SCALE, y + 165*SCALE), junior_info["code"], font=get_mono_font(22*SCALE), fill=(254, 202, 202))
    d.text((MARGIN + 30*SCALE, y + 290*SCALE), junior_info["desc"], font=get_font(600, 20*SCALE), fill=(255, 120, 120))

    # SENIOR CARD (GREEN)
    y += j_h + 40 * SCALE
    s_h = 420 * SCALE
    draw_rounded_rect(d, [MARGIN, y, W - MARGIN, y + s_h], radius=24*SCALE, fill=GREEN_BG, outline=GREEN_ACCENT, width=3)
    # Badge
    d.rounded_rectangle([MARGIN + 30*SCALE, y + 24*SCALE, MARGIN + 320*SCALE, y + 68*SCALE], radius=10*SCALE, fill=(20, 50, 32), outline=GREEN_ACCENT, width=1)
    d.text((MARGIN + 48*SCALE, y + 33*SCALE), "[OK]  SENIOR BEST PRACTICE", font=get_font(800, 18*SCALE), fill=(167, 243, 208))
    d.text((MARGIN + 30*SCALE, y + 90*SCALE), senior_info["label"], font=get_font(800, 28*SCALE), fill=TEXT_WHITE)
    
    # Code box inside
    draw_rounded_rect(d, [MARGIN + 30*SCALE, y + 140*SCALE, W - MARGIN - 30*SCALE, y + 300*SCALE], radius=14*SCALE, fill=CODE_BG, outline=CARD_BORDER, width=2)
    for idx_c, line_c in enumerate(senior_info["code_lines"]):
        d.text((MARGIN + 50*SCALE, y + 165*SCALE + idx_c*40*SCALE), line_c, font=get_mono_font(22*SCALE), fill=(187, 247, 208))
    d.text((MARGIN + 30*SCALE, y + 340*SCALE), senior_info["desc"], font=get_font(600, 20*SCALE), fill=(187, 247, 208))

    return save_slide(img, index, out_dir)

# ==============================================================================
# SLIDE 7: BOOKMARK & CTA CLOSING SLIDE
# ==============================================================================
def render_dark_closing(index, total, out_dir, category, takeaways, discussion_question):
    img, d = base_slide(index, total, category)

    y = 200 * SCALE
    d.text((MARGIN, y), "3 ĐIỀU CỐT LÕI CẦN NHỚ", font=get_font(900, 44*SCALE), fill=TEXT_WHITE)

    # 3 Takeaway Cards
    y += 80 * SCALE
    for idx, (t_title, t_desc) in enumerate(takeaways):
        card_h = 160 * SCALE
        draw_rounded_rect(d, [MARGIN, y, W - MARGIN, y + card_h], radius=20*SCALE, fill=CARD_BG, outline=CARD_BORDER, width=2)
        # Number badge
        d.ellipse([MARGIN + 24*SCALE, y + 24*SCALE, MARGIN + 74*SCALE, y + 74*SCALE], fill=CYAN_ACCENT)
        d.text((MARGIN + 42*SCALE, y + 28*SCALE), str(idx+1), font=get_font(900, 24*SCALE), fill=(11, 15, 25))
        d.text((MARGIN + 96*SCALE, y + 24*SCALE), t_title, font=get_font(800, 24*SCALE), fill=TEXT_WHITE)
        d.text((MARGIN + 96*SCALE, y + 74*SCALE), t_desc, font=get_font(500, 20*SCALE), fill=TEXT_MUTED)
        y += card_h + 24 * SCALE

    # BIG SAVE BOOKMARK MAGNET BANNER
    y += 40 * SCALE
    draw_rounded_rect(d, [MARGIN, y, W - MARGIN, y + 220*SCALE], radius=24*SCALE, fill=(30, 24, 46), outline=PURPLE_ACCENT, width=3)
    d.text((MARGIN + 36*SCALE, y + 36*SCALE), "[*]  BẤM LƯU BÀI VIẾT NÀY NGAY!", font=get_font(900, 32*SCALE), fill=(245, 158, 11))
    d.text((MARGIN + 36*SCALE, y + 96*SCALE), "Để khi dự án hoặc lúc phỏng vấn gặp bug, bạn mở ra fix trong 30 giây.", font=get_font(500, 22*SCALE), fill=TEXT_WHITE)
    d.text((MARGIN + 36*SCALE, y + 144*SCALE), ">>  " + discussion_question, font=get_font(600, 22*SCALE), fill=CYAN_ACCENT)

    # Follow Box
    y += 260 * SCALE
    draw_rounded_rect(d, [MARGIN, y, W - MARGIN, y + 130*SCALE], radius=20*SCALE, fill=(24, 32, 50), outline=CARD_BORDER, width=2)
    d.text((MARGIN + 36*SCALE, y + 30*SCALE), "FOLLOW @MCNA TECHNOLOGY SCHOOL", font=get_font(800, 26*SCALE), fill=TEXT_WHITE)
    d.text((MARGIN + 36*SCALE, y + 76*SCALE), "Nâng tầm kiến trúc phần mềm chuẩn Doanh nghiệp mỗi ngày.", font=get_font(500, 20*SCALE), fill=TEXT_MUTED)

    return save_slide(img, index, out_dir)

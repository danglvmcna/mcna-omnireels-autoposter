import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

SCALE = 2
W, H = 1080*SCALE, 1440*SCALE   # 3:4 (was 1080x1920 / 9:16) — changed 2026-08-08 per user request
MARGIN = 60*SCALE

# ---- palette ----
NAVY      = (13, 22, 64)
NAVY_SOFT = (46, 58, 110)
BLUE      = (47, 78, 225)
VIOLET    = (139, 63, 240)
CYAN      = (110, 227, 252)
OFFWHITE  = (250, 250, 252)
WHITE     = (255, 255, 255)
GREY_TXT  = (108, 114, 140)
GREY_LINE = (228, 229, 238)
GREY_DOT  = (214, 216, 230)

import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(BASE_DIR, "assets", "fonts")
LOGO_PATH = os.path.join(BASE_DIR, "assets", "logo-mcna.png")
_font_cache = {}
def font(weight, size):
    key = (weight, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(f"{FONT_DIR}/Inter-{weight}.ttf", size)
    return _font_cache[key]

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i]-a[i])*t) for i in range(3))

def gradient_image(size, c1, c2, angle=135):
    w, h = size
    angle_rad = math.radians(angle)
    dx, dy = math.cos(angle_rad), math.sin(angle_rad)
    xs, ys = np.meshgrid(np.arange(w), np.arange(h))
    proj = xs*dx + ys*dy
    proj -= proj.min()
    if proj.max() > 0:
        proj = proj / proj.max()
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    for i in range(3):
        arr[..., i] = (c1[i] + (c2[i]-c1[i])*proj).astype(np.uint8)
    return Image.fromarray(arr, "RGB")

def rounded_mask(size, radius):
    w, h = size
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, w-1, h-1], radius=radius, fill=255)
    return m

def paste_gradient_rounded(base, box, radius, c1, c2, angle=135):
    x0, y0, x1, y1 = box
    w, h = x1-x0, y1-y0
    grad = gradient_image((w, h), c1, c2, angle)
    mask = rounded_mask((w, h), radius)
    base.paste(grad, (x0, y0), mask)

def drop_shadow(base, box, radius, blur=30, color=(20, 30, 90), alpha=70, offset=(0, 18)):
    x0, y0, x1, y1 = box
    w, h = x1-x0, y1-y0
    pad = blur*3
    layer = Image.new("RGBA", (w+pad*2, h+pad*2), (0,0,0,0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([pad, pad, pad+w, pad+h], radius=radius, fill=color+(alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer, (x0-pad+offset[0], y0-pad+offset[1]))

def text_size(draw, text, f):
    b = draw.textbbox((0,0), text, font=f)
    return b[2]-b[0], b[3]-b[1]

def draw_text_line(base_rgba, draw, xy, runs, f, align="left", box_width=None, letter_spacing=0):
    """runs: list of (text, mode) where mode is 'navy'/'grey'/'white'/'gradient'/'cyan'"""
    x, y = xy
    widths = []
    for text, mode in runs:
        w_, h_ = text_size(draw, text, f)
        widths.append(w_)
    total_w = sum(widths)
    if align == "center" and box_width is not None:
        x = xy[0] + (box_width - total_w)/2
    elif align == "right" and box_width is not None:
        x = xy[0] + box_width - total_w
    cx = x
    for (text, mode), w_ in zip(runs, widths):
        if mode == "gradient":
            # PAD_TOP guards against Vietnamese combining marks (e.g. the hook on "Ể")
            # that extend above the nominal glyph-origin y=0 and would otherwise clip.
            PAD_TOP = 40
            tmp_h = f.size+40+PAD_TOP
            tmp = Image.new("L", (w_+8, tmp_h), 0)
            td = ImageDraw.Draw(tmp)
            td.text((0, PAD_TOP), text, font=f, fill=255)
            grad = gradient_image((w_+8, tmp_h), BLUE, VIOLET, angle=100)
            colored = Image.new("RGBA", tmp.size, (0,0,0,0))
            colored.paste(grad, (0,0), tmp)
            base_rgba.alpha_composite(colored, (int(cx), int(y-PAD_TOP)))
        else:
            color = {"navy": NAVY, "grey": GREY_TXT, "white": WHITE, "cyan": CYAN, "navysoft": NAVY_SOFT}[mode]
            draw.text((cx, y), text, font=f, fill=color)
        cx += w_
    return total_w

def new_canvas():
    img = Image.new("RGBA", (W, H), OFFWHITE + (255,))
    return img

def add_bg_decoration(img):
    # subtle blurred gradient orbs, very low opacity, top-right and bottom-left
    layer = Image.new("RGBA", (W, H), (0,0,0,0))
    d = ImageDraw.Draw(layer)
    r1 = 520
    d.ellipse([W-r1*0.9, -r1*0.6, W-r1*0.9+r1*2, -r1*0.6+r1*2], fill=VIOLET+(26,))
    r2 = 460
    d.ellipse([-r2*0.8, H-r2*0.9, -r2*0.8+r2*2, H-r2*0.9+r2*2], fill=CYAN+(22,))
    layer = layer.filter(ImageFilter.GaussianBlur(120))
    img.alpha_composite(layer)

def header(img, draw, index, total):
    # logo top-left. Slide counter pill removed 2026-08-08 per user request.
    logo = Image.open(LOGO_PATH).convert("RGBA")
    target_h = 78*SCALE
    ratio = target_h/logo.height
    logo = logo.resize((int(logo.width*ratio), target_h), Image.LANCZOS)
    img.alpha_composite(logo, (MARGIN, MARGIN-6))

    # wordmark under the logo mark
    wm = "MCNA TECHNOLOGY SCHOOL"
    f_wm = font(700, 16*SCALE)
    draw.text((MARGIN+2*SCALE, MARGIN-6+target_h+8*SCALE), wm, font=f_wm, fill=NAVY_SOFT)

def footer(img, draw, index, total):
    # Progress dots removed 2026-08-08 per user request. Single footer row:
    # brand at the left margin, contact at the right margin, bigger type.
    base_y = H - MARGIN
    f_brand = font(700, 30*SCALE)
    f_contact = font(600, 27*SCALE)
    brand = "MCNA  ·  Nurturing a Digital Vietnam"
    contact = "mcna.vn   |   0939.866.825"
    bw, bh = text_size(draw, brand, f_brand)
    cw, ch = text_size(draw, contact, f_contact)
    draw.text((MARGIN, base_y-bh), brand, font=f_brand, fill=NAVY_SOFT)
    draw.text((W-MARGIN-cw, base_y-ch), contact, font=f_contact, fill=GREY_TXT)

def wrap_and_draw_multiline(img, draw, x, y, line_runs_list, f, line_height, align="left", box_width=None):
    cy = y
    for runs in line_runs_list:
        draw_text_line(img, draw, (x, cy), runs, f, align=align, box_width=box_width)
        cy += line_height
    return cy

def eyebrow_label(img, draw, x, y, text):
    x = int(x); y = int(y)
    f = font(700, 22*SCALE)
    tw, th = text_size(draw, text, f)
    pad_x, pad_y = int(22*SCALE), int(12*SCALE)
    box = (x, y, int(x+tw+pad_x*2), int(y+th+pad_y*2))
    mask = rounded_mask((box[2]-box[0], box[3]-box[1]), radius=(box[3]-box[1])//2)
    tint = Image.new("RGBA", (box[2]-box[0], box[3]-box[1]), VIOLET+(28,))
    img.alpha_composite(tint, (box[0], box[1]))
    draw.text((x+pad_x, y+pad_y-3*SCALE), text, font=f, fill=VIOLET)
    return box[3]  # bottom y


def draw_arrow(draw, x, y, size, color, width=None):
    """Draws a small right-pointing arrow centered at (x,y)."""
    w = width or max(2, int(size*0.14))
    half = size/2
    draw.line([x-half, y, x+half*0.5, y], fill=color, width=w)
    draw.line([x+half*0.5-size*0.28, y-size*0.28, x+half*0.5, y], fill=color, width=w)
    draw.line([x+half*0.5-size*0.28, y+size*0.28, x+half*0.5, y], fill=color, width=w)


# ---- monospace font for code blocks ----
_mono_cache = {}
MONO_DIR_LOCAL = os.path.join(BASE_DIR, "assets", "fonts", "mono")
MONO_DIR_SYSTEM = "/usr/share/fonts/truetype/dejavu"
def mono_font(weight, size):
    key=(weight,size)
    if key not in _mono_cache:
        fname = "DejaVuSansMono-Bold.ttf" if weight=="bold" else "DejaVuSansMono.ttf"
        local_path = os.path.join(MONO_DIR_LOCAL, fname)
        path = local_path if os.path.exists(local_path) else os.path.join(MONO_DIR_SYSTEM, fname)
        _mono_cache[key] = ImageFont.truetype(path, size)
    return _mono_cache[key]

CODE_BG = (16, 24, 56)
CODE_BG2 = (30, 20, 70)
TOK_KEYWORD = (139, 195, 255)
TOK_STRING = (170, 240, 210)
TOK_NUMBER = (255, 200, 140)
TOK_COMMENT = (120, 128, 168)
TOK_PLAIN = (225, 228, 245)
TOK_FUNC = (200, 170, 255)

def draw_code_window(img, draw, box, code_tokens, font_size=27):
    x0,y0,x1,y1 = box
    radius = 28*SCALE
    drop_shadow(img, box, radius, blur=26, color=(20,30,90), alpha=50, offset=(0,14*SCALE))
    paste_gradient_rounded(img, box, radius, CODE_BG, CODE_BG2, angle=120)
    dot_r = 9*SCALE
    dot_y = y0+34*SCALE
    for i, col in enumerate([(255,95,86),(255,189,46),(39,201,63)]):
        cx = x0+40*SCALE+i*32*SCALE
        draw.ellipse([cx-dot_r,dot_y-dot_r,cx+dot_r,dot_y+dot_r], fill=col)
    f = mono_font("regular", font_size*SCALE)
    line_h = int(font_size*SCALE*1.7)
    ty = y0+80*SCALE
    tx = x0+40*SCALE
    for line in code_tokens:
        cx = tx
        for text, color in line:
            draw.text((cx, ty), text, font=f, fill=color)
            tw,_ = text_size(draw, text, f)
            cx += tw
        ty += line_h
    return ty


def draw_arrow_down(draw, x, y, size, color, width=None):
    w = width or max(2, int(size*0.14))
    half = size/2
    draw.line([x, y-half, x, y+half*0.5], fill=color, width=w)
    draw.line([x-size*0.28, y+half*0.5-size*0.28, x, y+half*0.5], fill=color, width=w)
    draw.line([x+size*0.28, y+half*0.5-size*0.28, x, y+half*0.5], fill=color, width=w)

import math
from PIL import Image, ImageDraw
from helpers import SCALE, paste_gradient_rounded, drop_shadow, BLUE, VIOLET, CYAN, WHITE, NAVY

def icon_tile(img, cx, cy, size=132, glyph="code", variant="grad"):
    s = size*SCALE
    x0, y0 = int(cx*SCALE - s/2), int(cy*SCALE - s/2)
    x1, y1 = x0+s, y0+s
    radius = int(s*0.28)
    drop_shadow(img, (x0,y0,x1,y1), radius, blur=22, color=(20,30,90), alpha=55, offset=(0, 12*SCALE))
    if variant == "grad":
        paste_gradient_rounded(img, (x0,y0,x1,y1), radius, BLUE, VIOLET, angle=115)
    elif variant == "cyan":
        paste_gradient_rounded(img, (x0,y0,x1,y1), radius, CYAN, BLUE, angle=115)
    glyph_layer = Image.new("RGBA", (s, s), (0,0,0,0))
    gd = ImageDraw.Draw(glyph_layer)
    draw_glyph(gd, glyph, s)
    img.alpha_composite(glyph_layer, (x0, y0))

def _lw(s, f=0.075):
    return max(2, int(s*f))

def draw_glyph(d, glyph, s):
    c = WHITE
    lw = _lw(s)
    m = s*0.5
    if glyph == "code":
        # </>
        cw, ch = s*0.15, s*0.19
        lcx, rcx = m-s*0.19, m+s*0.19
        d.line([(lcx+cw, m-ch), (lcx-cw, m), (lcx+cw, m+ch)], fill=c, width=lw, joint="curve")
        d.line([(rcx-cw, m-ch), (rcx+cw, m), (rcx-cw, m+ch)], fill=c, width=lw, joint="curve")
        d.line([(m-s*0.035, m+ch*0.95), (m+s*0.06, m-ch*0.95)], fill=c, width=lw)
    elif glyph == "layers":
        w_, h_ = s*0.34, s*0.14
        for i, dy in enumerate([-0.14, 0, 0.14]):
            cy = m + s*dy
            pts = [(m-w_/2, cy), (m, cy-h_/2), (m+w_/2, cy), (m, cy+h_/2)]
            d.polygon(pts, outline=c, width=lw)
    elif glyph == "people":
        d.ellipse([m-s*0.20-s*0.09, m-s*0.16-s*0.09, m-s*0.20+s*0.09, m-s*0.16+s*0.09], outline=c, width=lw)
        d.arc([m-s*0.20-s*0.16, m-s*0.02, m-s*0.20+s*0.16, m+s*0.28], 180, 360, fill=c, width=lw)
        d.ellipse([m+s*0.14-s*0.09, m-s*0.16-s*0.09, m+s*0.14+s*0.09, m-s*0.16+s*0.09], outline=c, width=lw)
        d.arc([m+s*0.14-s*0.16, m-s*0.02, m+s*0.14+s*0.16, m+s*0.28], 180, 360, fill=c, width=lw)
    elif glyph == "variable":
        f = s*0.28
        d.line([m-f, m-f*0.5, m-f*0.3, m+f*0.6], fill=c, width=lw)
        d.line([m-f, m+f*0.6, m-f*0.3, m-f*0.5], fill=c, width=lw)
        d.line([m+f*0.05, m, m+f*0.55, m], fill=c, width=lw)
        d.line([m+f*0.05, m+f*0.32, m+f*0.55, m+f*0.32], fill=c, width=lw)
    elif glyph == "loop":
        r = s*0.22
        d.arc([m-r, m-r, m+r, m+r], 40, 320, fill=c, width=lw)
        ax, ay = m + r*math.cos(math.radians(40)), m + r*math.sin(math.radians(40))
        d.polygon([(ax, ay-lw*1.6), (ax+lw*2.2, ay), (ax, ay+lw*1.6)], fill=c)
    elif glyph == "function":
        r = s*0.22
        d.arc([m-r*1.4-r*0.6, m-r, m-r*0.6, m+r], 100, 260, fill=c, width=lw)
        d.arc([m+r*0.6, m-r, m+r*1.4+r*0.6, m+r], -80, 80, fill=c, width=lw)
        d.text((m-s*0.07, m-s*0.14), "x", fill=c)
    elif glyph == "list":
        w_ = s*0.34
        for i, dy in enumerate([-0.16, 0, 0.16]):
            cy = m + s*dy
            d.ellipse([m-w_-lw, cy-lw, m-w_+lw, cy+lw], fill=c)
            d.line([m-w_+lw*3, cy, m+w_, cy], fill=c, width=lw)
    elif glyph == "oop":
        r = s*0.13
        d.rounded_rectangle([m-s*0.26-r, m-s*0.10-r, m-s*0.26+r, m-s*0.10+r], radius=r*0.4, outline=c, width=lw)
        d.rounded_rectangle([m+s*0.04, m+s*0.02-r, m+s*0.04+r*2.2, m+s*0.02+r], radius=r*0.4, outline=c, width=lw)
        d.line([m-s*0.26, m-s*0.10+r, m+s*0.10, m+s*0.02-r*0.3], fill=c, width=lw)
    elif glyph == "file":
        w_, h_ = s*0.30, s*0.38
        x0, y0 = m-w_/2, m-h_/2
        fold = s*0.10
        d.line([x0,y0, x0+w_-fold,y0], fill=c, width=lw)
        d.line([x0,y0, x0,y0+h_], fill=c, width=lw)
        d.line([x0,y0+h_, x0+w_,y0+h_], fill=c, width=lw)
        d.line([x0+w_,y0+h_, x0+w_,y0+fold], fill=c, width=lw)
        d.line([x0+w_,y0+fold, x0+w_-fold,y0], fill=c, width=lw)
        d.line([x0+w_-fold,y0, x0+w_-fold,y0+fold], fill=c, width=lw)
        d.line([x0+w_-fold,y0+fold, x0+w_,y0+fold], fill=c, width=lw)
        d.ellipse([m-lw, m+h_*0.06, m+lw, m+h_*0.06+lw*2], fill=c)
        d.line([m, m-h_*0.12, m, m-h_*0.02], fill=c, width=lw)
    elif glyph == "api":
        d.rounded_rectangle([m-s*0.30, m-s*0.10, m-s*0.12, m+s*0.10], radius=s*0.04, outline=c, width=lw)
        d.rounded_rectangle([m+s*0.12, m-s*0.10, m+s*0.30, m+s*0.10], radius=s*0.04, outline=c, width=lw)
        d.line([m-s*0.12, m, m+s*0.02, m], fill=c, width=lw)
        ax = m+s*0.12
        d.polygon([(ax-lw*1.6, m-lw*2.2), (ax+lw*1.4, m), (ax-lw*1.6, m+lw*2.2)], fill=c)
    elif glyph == "git":
        r = s*0.05
        pts = [(m-s*0.20, m-s*0.20), (m-s*0.20, m+s*0.20), (m+s*0.20, m-s*0.05)]
        for (px,py) in pts:
            d.ellipse([px-r,py-r,px+r,py+r], outline=c, width=lw)
        d.line([m-s*0.20, m-s*0.20+r, m-s*0.20, m+s*0.20-r], fill=c, width=lw)
        d.line([m-s*0.20+r, m+s*0.13, m+s*0.20-r*1.4, m-s*0.02], fill=c, width=lw)
    elif glyph == "spark":
        r = s*0.26
        pts = []
        for k in range(8):
            ang = math.pi/4*k
            rad = r if k % 2 == 0 else r*0.4
            pts.append((m+rad*math.cos(ang), m+rad*math.sin(ang)))
        d.polygon(pts, fill=c)
    elif glyph == "robot":
        w_, h_ = s*0.34, s*0.26
        d.rounded_rectangle([m-w_/2, m-h_/2, m+w_/2, m+h_/2], radius=s*0.06, outline=c, width=lw)
        er = s*0.035
        d.ellipse([m-w_*0.2-er, m-er, m-w_*0.2+er, m+er], fill=c)
        d.ellipse([m+w_*0.2-er, m-er, m+w_*0.2+er, m+er], fill=c)
        d.line([m, m-h_/2, m, m-h_/2-s*0.08], fill=c, width=lw)
        d.ellipse([m-s*0.02, m-h_/2-s*0.08-s*0.02, m+s*0.02, m-h_/2-s*0.08+s*0.02], fill=c)
        d.line([m-w_/2, m+h_/2+s*0.02, m+w_/2, m+h_/2+s*0.02], fill=c, width=lw)
    elif glyph == "mail":
        w_, h_ = s*0.36, s*0.26
        x0, y0 = m-w_/2, m-h_/2
        d.rounded_rectangle([x0,y0,x0+w_,y0+h_], radius=s*0.03, outline=c, width=lw)
        d.line([x0, y0, m, y0+h_*0.6], fill=c, width=lw)
        d.line([x0+w_, y0, m, y0+h_*0.6], fill=c, width=lw)
    elif glyph == "chat":
        w_, h_ = s*0.36, s*0.26
        x0, y0 = m-w_/2, m-h_/2-s*0.02
        d.rounded_rectangle([x0,y0,x0+w_,y0+h_], radius=s*0.08, outline=c, width=lw)
        d.polygon([(m-s*0.06, y0+h_), (m-s*0.14, y0+h_+s*0.09), (m+s*0.02, y0+h_)], fill=c)
        for dx in [-0.09, 0, 0.09]:
            d.ellipse([m+s*dx-lw*0.8, y0+h_*0.5-lw*0.8, m+s*dx+lw*0.8, y0+h_*0.5+lw*0.8], fill=c)
    elif glyph == "chart":
        base = m+s*0.18
        bars = [(-0.18, 0.14), (0, 0.26), (0.18, 0.20)]
        w_ = s*0.10
        for dx, hgt in bars:
            x0 = m+s*dx-w_/2
            d.rounded_rectangle([x0, base-s*hgt, x0+w_, base], radius=s*0.02, fill=c)
        d.line([m-s*0.28, base, m+s*0.28, base], fill=c, width=int(lw*0.7))
    elif glyph == "sheet":
        w_, h_ = s*0.36, s*0.36
        x0, y0 = m-w_/2, m-h_/2
        d.rounded_rectangle([x0,y0,x0+w_,y0+h_], radius=s*0.04, outline=c, width=lw)
        d.line([x0, y0+h_*0.36, x0+w_, y0+h_*0.36], fill=c, width=max(2,int(lw*0.7)))
        d.line([x0, y0+h_*0.68, x0+w_, y0+h_*0.68], fill=c, width=max(2,int(lw*0.7)))
        d.line([x0+w_*0.34, y0, x0+w_*0.34, y0+h_], fill=c, width=max(2,int(lw*0.7)))
        d.line([x0+w_*0.67, y0, x0+w_*0.67, y0+h_], fill=c, width=max(2,int(lw*0.7)))
    elif glyph == "rocket":
        d.polygon([(m, m-s*0.30), (m-s*0.10, m-s*0.02), (m+s*0.10, m-s*0.02)], fill=c)
        d.rounded_rectangle([m-s*0.10, m-s*0.05, m+s*0.10, m+s*0.16], radius=s*0.05, fill=c)
        d.polygon([(m-s*0.10, m+s*0.06), (m-s*0.20, m+s*0.20), (m-s*0.10, m+s*0.16)], fill=c)
        d.polygon([(m+s*0.10, m+s*0.06), (m+s*0.20, m+s*0.20), (m+s*0.10, m+s*0.16)], fill=c)
        d.ellipse([m-s*0.035, m-s*0.01, m+s*0.035, m+s*0.06], fill=BLUE)
        d.polygon([(m-s*0.05, m+s*0.17), (m, m+s*0.30), (m+s*0.05, m+s*0.17)], fill=CYAN)
    elif glyph == "check":
        d.line([m-s*0.16, m, m-s*0.03, m+s*0.14], fill=c, width=lw)
        d.line([m-s*0.03, m+s*0.14, m+s*0.20, m-s*0.12], fill=c, width=lw)

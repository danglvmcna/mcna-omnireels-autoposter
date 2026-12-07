"""
Reusable slide layouts for MCNA carousel production.
Import this alongside helpers.py / icons.py. Each function renders one slide onto a
fresh canvas and saves it as a PNG. Content (copy, icons) is passed in by the caller —
this module only handles layout math (dynamic space-filling, wrapping, positioning).

2026-08-08: canvas changed from 9:16 (1080x1920) to 3:4 (1080x1440) and default type/icon
sizes were substantially enlarged per user request. Because vertical space shrank ~25% while
elements got much bigger, default item counts per slide dropped (list: 2-3 items not 3-4,
process: 3 steps not 4, code explains: 2 rows not 3) — see mcna-carousel-production skill for
the updated story-beat guidance.

2026-08-08 (later): icon sizes were pulled back down and the type scale rebalanced ("icon giảm
size xuống; font chữ cân đối") — the first migration overcorrected and icons/headlines felt too
dominant relative to body text. Current scale: icons moderately large (not hero-huge outside the
cover slide), headline sizes harmonized to a narrower 46-50px range across list/grid/definition/
process/code_example (cover keeps the one big hero headline as the intentional exception).
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFilter
from helpers import (W, H, MARGIN, SCALE, NAVY, NAVY_SOFT, BLUE, VIOLET, CYAN, GREY_TXT,
                      GREY_LINE, GREY_DOT, OFFWHITE, WHITE, font, text_size, draw_text_line,
                      new_canvas, add_bg_decoration, header, footer, eyebrow_label,
                      paste_gradient_rounded, drop_shadow, rounded_mask, gradient_image,
                      draw_arrow, draw_arrow_down, draw_code_window, mono_font,
                      TOK_KEYWORD, TOK_STRING, TOK_NUMBER, TOK_COMMENT, TOK_PLAIN, TOK_FUNC)
from icons import icon_tile

CONTENT_TOP = int(H*0.125)
CONTENT_W = W - MARGIN*2
FOOTER_SAFE_TOP = H - 260*SCALE


def base_slide(index, total):
    img = new_canvas()
    add_bg_decoration(img)
    draw = ImageDraw.Draw(img)
    header(img, draw, index, total)
    footer(img, draw, index, total)
    return img, draw


def headline_block(img, draw, y, eyebrow, lines, size=50):
    """lines: list of lines, each line is a list of (text, mode) runs.
    mode in {'navy','grey','white','cyan','gradient'}"""
    yy = eyebrow_label(img, draw, MARGIN, y, eyebrow)
    yy += 24*SCALE
    f = font(800, size*SCALE)
    line_h = int(size*SCALE*1.18)
    for ln in lines:
        draw_text_line(img, draw, (MARGIN, yy), ln, f)
        yy += line_h
    return yy


def wrap_text(draw, text, f, max_w):
    words = text.split(); cur=""; lines=[]
    for w_ in words:
        trial=(cur+" "+w_).strip()
        tw,_=text_size(draw, trial, f)
        if tw>max_w and cur:
            lines.append(cur); cur=w_
        else: cur=trial
    if cur: lines.append(cur)
    return lines


def body_wrap_draw(img, draw, x, y, text, size, max_w, color=GREY_TXT, weight=500, line_h_mult=1.45, align="left", box_width=None):
    f = font(weight, size*SCALE)
    lines = wrap_text(draw, text, f, max_w)
    line_h = int(size*SCALE*line_h_mult)
    yy = y
    for ln in lines:
        if align=="center":
            tw,_=text_size(draw, ln, f)
            draw.text((x+(box_width-tw)/2 if box_width else x, yy), ln, font=f, fill=color)
        else:
            draw.text((x, yy), ln, font=f, fill=color)
        yy += line_h
    return yy


def save(img, index, out_dir):
    path = os.path.join(out_dir, f"{index}.png")
    img.convert("RGB").resize((1080,1440), Image.LANCZOS).save(path)
    return path


# ---------------------------------------------------------------
# LIST layout: eyebrow+headline, then N icon+title+desc cards that
# dynamically grow to fill the available vertical space.
# items: list of (icon_glyph, title, description). Default to 2-3 items.
# ---------------------------------------------------------------
def render_list(index, total, out_dir, eyebrow, headline_lines, items, icon_variant="grad", hl_size=50):
    img, draw = base_slide(index, total)
    y = headline_block(img, draw, CONTENT_TOP, eyebrow, headline_lines, size=hl_size)
    y += 28*SCALE

    n = len(items)
    base_card_h = 220*SCALE
    max_card_h = 320*SCALE
    available = FOOTER_SAFE_TOP - y
    total_h = n*base_card_h
    remaining = available - total_h
    card_h = base_card_h
    if remaining > 0:
        grow = min(remaining*0.6/n, max_card_h-base_card_h)
        card_h = base_card_h + grow
    total_h = n*card_h
    remaining = available - total_h
    gap = remaining/(n-1) if n>1 else remaining
    gap = max(20*SCALE, min(gap, 80*SCALE))

    icon_sz = min(140, int(card_h/SCALE*0.56))
    for i, (glyph, title, desc) in enumerate(items):
        cy = int(y + i*(card_h+gap))
        box = (int(MARGIN), cy, int(W-MARGIN), int(cy+card_h))
        drop_shadow(img, box, radius=32*SCALE, blur=18, color=(20,30,90), alpha=22, offset=(0,8*SCALE))
        mask = rounded_mask((box[2]-box[0], box[3]-box[1]), radius=32*SCALE)
        card = Image.new("RGBA", (box[2]-box[0], box[3]-box[1]), WHITE+(255,))
        img.paste(card, (box[0], box[1]), mask)
        icon_col_w = card_h
        icon_tile(img, (MARGIN+icon_col_w/2)/SCALE, (cy+card_h/2)/SCALE, size=icon_sz, glyph=glyph, variant=icon_variant)
        tx = int(MARGIN + icon_col_w + 22*SCALE)
        tw_avail = (W-MARGIN) - tx - 32*SCALE
        f_title = font(700, 33*SCALE)
        title_lines = wrap_text(draw, title, f_title, tw_avail)
        f_desc_size = 23
        desc_lines = wrap_text(draw, desc, font(500, f_desc_size*SCALE), tw_avail)
        block_h = len(title_lines)*40*SCALE + 12*SCALE + len(desc_lines)*int(f_desc_size*SCALE*1.42)
        ty = cy + card_h/2 - block_h/2
        ty = max(ty, cy+24*SCALE)
        for tl in title_lines:
            draw.text((tx, ty), tl, font=f_title, fill=NAVY)
            ty += 40*SCALE
        ty += 8*SCALE
        body_wrap_draw(img, draw, tx, ty, desc, f_desc_size, tw_avail, color=GREY_TXT, weight=500, line_h_mult=1.42)

    return save(img, index, out_dir)


# ---------------------------------------------------------------
# GRID layout (2 columns): eyebrow+headline, then N cards in a
# 2-col grid that grows to fill available space. items: (glyph,title,desc)
# ---------------------------------------------------------------
def render_grid(index, total, out_dir, eyebrow, headline_lines, items, hl_size=48):
    img, draw = base_slide(index, total)
    y = headline_block(img, draw, CONTENT_TOP, eyebrow, headline_lines, size=hl_size)

    cell_w = (CONTENT_W - 26*SCALE)/2
    row_gap = 22*SCALE
    n_rows = (len(items)+1)//2
    available = FOOTER_SAFE_TOP - y
    cell_h = (available - row_gap*(n_rows-1))/n_rows if n_rows>1 else available
    cell_h = max(300*SCALE, min(cell_h, 480*SCALE))
    top_pad = max(18*SCALE, (available - (cell_h*n_rows+row_gap*(n_rows-1)))/2)
    y += top_pad

    icon_sz = min(105, int(cell_w/SCALE*0.34))
    for i, (glyph, title, desc) in enumerate(items):
        col = i % 2
        row = i // 2
        x0 = MARGIN + col*(cell_w+26*SCALE)
        y0 = y + row*(cell_h+row_gap)
        box = (int(x0), int(y0), int(x0+cell_w), int(y0+cell_h))
        drop_shadow(img, box, radius=32*SCALE, blur=18, color=(20,30,90), alpha=22, offset=(0,8*SCALE))
        mask = rounded_mask((box[2]-box[0], box[3]-box[1]), radius=32*SCALE)
        card = Image.new("RGBA", (box[2]-box[0], box[3]-box[1]), WHITE+(255,))
        img.paste(card, (box[0], box[1]), mask)
        icon_tile(img, (x0+58*SCALE)/SCALE, (y0+78*SCALE)/SCALE, size=icon_sz, glyph=glyph, variant="grad" if i%2==0 else "cyan")
        tx = x0+34*SCALE
        f_title = font(700, 30*SCALE)
        ty = y0+164*SCALE
        maxw = cell_w-64*SCALE
        tlines = wrap_text(draw, title, f_title, maxw)
        for ln in tlines:
            draw.text((tx, ty), ln, font=f_title, fill=NAVY)
            ty += 38*SCALE
        body_wrap_draw(img, draw, tx, ty+8*SCALE, desc, 21, maxw, color=GREY_TXT, weight=500, line_h_mult=1.4)

    return save(img, index, out_dir)


# ---------------------------------------------------------------
# DEFINITION layout: headline, one big centered icon, one centered
# paragraph below — all vertically distributed to fill the slide.
# ---------------------------------------------------------------
def render_definition(index, total, out_dir, eyebrow, headline_lines, body_text, glyph, icon_variant="grad", hl_size=48, icon_size=220, body_size=29):
    img, draw = base_slide(index, total)
    y = headline_block(img, draw, CONTENT_TOP, eyebrow, headline_lines, size=hl_size)

    icon_2x = icon_size*SCALE
    f = font(500, body_size*SCALE)
    maxw = W-MARGIN*2-40*SCALE
    lines = wrap_text(draw, body_text, f, maxw)
    line_h = int(body_size*SCALE*1.5)
    text_h = line_h*len(lines)

    available = FOOTER_SAFE_TOP - y
    used = icon_2x + text_h
    gap = max(26*SCALE, (available - used)/3)

    icon_top = y + gap
    icon_cy = icon_top + icon_2x/2
    icon_tile(img, W/2/SCALE, icon_cy/SCALE, size=icon_size, glyph=glyph, variant=icon_variant)

    y2 = icon_top + icon_2x + gap
    for ln in lines:
        tw,_=text_size(draw, ln, f)
        draw.text(((W-tw)/2, y2), ln, font=f, fill=NAVY_SOFT)
        y2 += line_h

    return save(img, index, out_dir)


# ---------------------------------------------------------------
# PROCESS layout: headline, then N vertical steps (icon, title,
# description) connected by down-arrows, filling available space.
# steps: list of (glyph, title, description). Default to 3 steps.
# ---------------------------------------------------------------
def render_process(index, total, out_dir, eyebrow, headline_lines, steps, hl_size=46, icon_size=105):
    img, draw = base_slide(index, total)
    y = headline_block(img, draw, CONTENT_TOP, eyebrow, headline_lines, size=hl_size)
    y += 10*SCALE

    n = len(steps)
    available = FOOTER_SAFE_TOP - y
    icon_2x = icon_size*SCALE
    f_title = font(700, 28*SCALE)
    f_desc = font(500, 21*SCALE)
    maxw = W-MARGIN*2-60*SCALE
    desc_lines_cache = [wrap_text(draw, d, f_desc, maxw) for _,_,d in steps]
    desc_h = [int(21*SCALE*1.4)*len(l) for l in desc_lines_cache]
    title_h = int(28*SCALE*1.16)
    block_h = [icon_2x + 12*SCALE + title_h + 6*SCALE + dh for dh in desc_h]
    total_blocks = sum(block_h)
    gap = max(18*SCALE, (available - total_blocks)/(n+1))
    gap = min(gap, 52*SCALE)

    cy = y + gap
    for i, (glyph, title, desc) in enumerate(steps):
        icon_tile(img, W/2/SCALE, (cy+icon_2x/2)/SCALE, size=icon_size, glyph=glyph, variant="grad" if i%2==0 else "cyan")
        ty = cy + icon_2x + 12*SCALE
        tw,_ = text_size(draw, title, f_title)
        draw.text(((W-tw)/2, ty), title, font=f_title, fill=NAVY)
        ty += title_h + 6*SCALE
        for ln in desc_lines_cache[i]:
            tw,_=text_size(draw, ln, f_desc)
            draw.text(((W-tw)/2, ty), ln, font=f_desc, fill=GREY_TXT)
            ty += int(21*SCALE*1.4)
        if i < n-1:
            draw_arrow_down(draw, W/2, ty+gap/2, 28*SCALE, GREY_DOT, width=5*SCALE)
        cy = ty + gap

    return save(img, index, out_dir)


# ---------------------------------------------------------------
# CODE EXAMPLE layout: headline, a dark code-editor card, then a
# short list of icon+explanation rows underneath. Default to 2 explains.
# code_tokens: list of lines, each a list of (text, TOK_*) tuples.
# explains: list of (glyph, text)
# ---------------------------------------------------------------
def render_code_example(index, total, out_dir, eyebrow, headline_lines, code_tokens, explains, hl_size=48, code_font_size=26):
    img, draw = base_slide(index, total)
    y = headline_block(img, draw, CONTENT_TOP, eyebrow, headline_lines, size=hl_size)
    y += 24*SCALE

    code_box_h = 76*SCALE + len(code_tokens)*int(code_font_size*SCALE*1.6) + 24*SCALE
    code_box = (MARGIN, int(y), W-MARGIN, int(y+code_box_h))
    draw_code_window(img, draw, code_box, code_tokens, font_size=code_font_size)

    y2 = code_box[3] + 32*SCALE
    n = len(explains)
    row_h = 120*SCALE
    available = FOOTER_SAFE_TOP - y2
    total_h = n*row_h
    gap = max(16*SCALE, (available-total_h)/(n+1))
    ey = y2 + gap
    for glyph, text in explains:
        icon_tile(img, (MARGIN+50*SCALE)/SCALE, (ey+row_h/2)/SCALE, size=78, glyph=glyph, variant="cyan")
        tx = MARGIN+50*SCALE*2+10*SCALE
        maxw = W-MARGIN-tx
        f_ex = font(500, 25*SCALE)
        lines = wrap_text(draw, text, f_ex, maxw)
        ty = ey + row_h/2 - (len(lines)*int(25*SCALE*1.4))/2
        for ln in lines:
            draw.text((tx, ty), ln, font=f_ex, fill=NAVY_SOFT)
            ty += int(25*SCALE*1.4)
        ey += row_h + gap

    return save(img, index, out_dir)


# ---------------------------------------------------------------
# CLOSING / CTA layout: full-bleed gradient card with numbered
# takeaways, a headline, a CTA button and contact line. Content
# height is precomputed so the block sits centered in the card.
# points: list of strings (numbered takeaways)
# ---------------------------------------------------------------
def render_closing(index, total, out_dir, eyebrow, points, headline_lines, subtext, btn_text="Liên hệ tư vấn miễn phí", contact="mcna.vn   |   0939.866.825"):
    img, draw = base_slide(index, total)
    box = (MARGIN, CONTENT_TOP, W-MARGIN, int(FOOTER_SAFE_TOP))
    drop_shadow(img, box, radius=48*SCALE, blur=30, color=(20,30,90), alpha=60, offset=(0,20*SCALE))
    paste_gradient_rounded(img, box, radius=48*SCALE, c1=NAVY, c2=VIOLET, angle=120)
    mask = rounded_mask((box[2]-box[0], box[3]-box[1]), 48*SCALE)
    orb = Image.new("RGBA", (box[2]-box[0], box[3]-box[1]), (0,0,0,0))
    od = ImageDraw.Draw(orb)
    od.ellipse([box[2]-box[0]-320*SCALE, -80*SCALE, box[2]-box[0]+160*SCALE, 380*SCALE], fill=CYAN+(60,))
    orb = orb.filter(ImageFilter.GaussianBlur(90))
    tmp = Image.new("RGBA", (box[2]-box[0], box[3]-box[1]), (0,0,0,0))
    tmp.paste(orb, (0,0), mask)
    img.alpha_composite(tmp, (box[0],box[1]))

    inner_x = box[0]+64*SCALE
    inner_w = (box[2]-box[0])-128*SCALE

    f_eb0 = font(700, 22*SCALE)
    eb_h0 = text_size(draw, "Mg", f_eb0)[1] + 12*SCALE*2
    f_pt0 = font(600, 28*SCALE)
    pts_h0 = 0
    for pt in points:
        ls = wrap_text(draw, pt, f_pt0, inner_w-60*SCALE)
        pts_h0 += len(ls)*int(28*SCALE*1.36) + 16*SCALE
    headline_h0 = int(52*SCALE*1.18)*len(headline_lines)
    f_sub0 = font(500, 25*SCALE)
    sub_lines0 = wrap_text(draw, subtext, f_sub0, inner_w) if subtext else []
    sub_h0 = int(25*SCALE*1.45)*len(sub_lines0)
    f_btn0 = font(700, 27*SCALE)
    btn_h0 = text_size(draw, btn_text, f_btn0)[1] + 22*SCALE*2
    contact_h0 = text_size(draw, "mcna.vn", font(600,25*SCALE))[1]
    gaps0 = 26*SCALE + 16*SCALE + (14*SCALE if subtext else 0) + 24*SCALE + 30*SCALE
    total0 = eb_h0 + pts_h0 + headline_h0 + sub_h0 + btn_h0 + contact_h0 + gaps0
    box_h0 = box[3]-box[1]
    top_pad0 = max(50*SCALE, (box_h0-total0)/2)
    y = int(box[1] + top_pad0)

    tw,th = text_size(draw, eyebrow, f_eb0)
    pad_x,pad_y = 22*SCALE, 12*SCALE
    pill = Image.new("RGBA", (tw+pad_x*2, th+pad_y*2), WHITE+(38,))
    pmask = rounded_mask(pill.size, pill.size[1]//2)
    pill2 = Image.new("RGBA", pill.size, (0,0,0,0))
    pill2.paste(pill,(0,0),pmask)
    img.alpha_composite(pill2, (int(inner_x), int(y)))
    draw.text((inner_x+pad_x, y+pad_y-3*SCALE), eyebrow, font=f_eb0, fill=WHITE)
    y += th+pad_y*2+26*SCALE

    for i, pt in enumerate(points):
        num = f"{i+1}"
        f_num = font(800, 28*SCALE)
        draw.text((inner_x, y), num, font=f_num, fill=CYAN)
        lines = wrap_text(draw, pt, f_pt0, inner_w-60*SCALE)
        ty = y
        for ln in lines:
            draw.text((inner_x+50*SCALE, ty), ln, font=f_pt0, fill=WHITE)
            ty += int(28*SCALE*1.36)
        y = ty + 16*SCALE

    y += 14*SCALE
    f_h = font(900, 52*SCALE)
    for ln in headline_lines:
        draw_text_line(img, draw, (inner_x, y), ln, f_h)
        y += int(52*SCALE*1.18)

    if subtext:
        y += 8*SCALE
        for ln in sub_lines0:
            draw.text((inner_x, y), ln, font=f_sub0, fill=(224,226,245))
            y += int(25*SCALE*1.45)

    y += 24*SCALE
    f_btn = font(700, 27*SCALE)
    bw, bh = text_size(draw, btn_text, f_btn)
    bpad_x, bpad_y = 36*SCALE, 20*SCALE
    btn_box = (inner_x, int(y), int(inner_x+bw+bpad_x*2), int(y+bh+bpad_y*2))
    mask_b = rounded_mask((btn_box[2]-btn_box[0], btn_box[3]-btn_box[1]), (btn_box[3]-btn_box[1])//2)
    btn_img = Image.new("RGBA", (btn_box[2]-btn_box[0], btn_box[3]-btn_box[1]), WHITE+(255,))
    img.paste(btn_img, (btn_box[0], btn_box[1]), mask_b)
    draw_text_line(img, draw, (btn_box[0]+bpad_x, btn_box[1]+bpad_y-4*SCALE), [(btn_text,"gradient")], f_btn)
    y = btn_box[3] + 30*SCALE

    f_c = font(600, 25*SCALE)
    draw.text((inner_x, y), contact, font=f_c, fill=(224,226,245))

    return save(img, index, out_dir)


# ---------------------------------------------------------------
# COVER layout: hero icon, eyebrow, big headline (with an optional
# gradient-highlighted phrase), subtext, and an optional 3-step
# "journey strip" teaser row with connecting arrows.
# journey_steps: list of (glyph, label) — label may contain \n
# ---------------------------------------------------------------
def render_cover(index, total, out_dir, eyebrow, headline_lines, subtext, hero_glyph="code",
                  journey_steps=None, swipe_hint="Vuốt để bắt đầu", hl_size=None):
    img, draw = base_slide(index, total)
    icon_tile(img, W/2/SCALE, 250, size=190, glyph=hero_glyph, variant="grad")

    f_eb = font(700, 24*SCALE)
    tw,th = text_size(draw, eyebrow, f_eb)
    box_x = (W-(tw+46*SCALE))/2
    y = int(400*SCALE)
    yy = eyebrow_label(img, draw, box_x, y, eyebrow)

    y2 = yy + 28*SCALE
    # Adaptive auto-fit headline font size to guarantee text NEVER overflows canvas
    max_safe_w = W - MARGIN*2 - 80*SCALE  # 1840px safe content width
    nominal_size = (hl_size or (56 if len(headline_lines) >= 3 else 62)) * SCALE
    f_test = font(900, nominal_size)
    max_measured_w = 0
    for ln in headline_lines:
        w_line = sum(text_size(draw, txt, f_test)[0] for txt, _ in ln)
        if w_line > max_measured_w:
            max_measured_w = w_line

    if max_measured_w > max_safe_w and max_measured_w > 0:
        scale_ratio = max_safe_w / max_measured_w
        final_size = max(38*SCALE, int(nominal_size * scale_ratio))
    else:
        final_size = nominal_size

    f = font(900, final_size)
    line_h = int(final_size * 1.18)
    for ln in headline_lines:
        draw_text_line(img, draw, (0, y2), ln, f, align="center", box_width=W)
        y2 += line_h

    y2 += 20*SCALE
    y2 = body_wrap_draw(img, draw, MARGIN+30*SCALE, y2, subtext, 27, W-MARGIN*2-60*SCALE,
                         color=GREY_TXT, weight=500, line_h_mult=1.48, align="center", box_width=W-MARGIN*2-60*SCALE)

    if journey_steps:
        n = len(journey_steps)
        icon_sz = 125
        icon_2x = icon_sz*SCALE
        strip_block_h = icon_2x + 24*SCALE + 28*SCALE*2
        f_hint = font(600, 25*SCALE)
        tw_hint,_ = text_size(draw, swipe_hint, f_hint)
        hint_h = int(25*SCALE*1.4)

        available = FOOTER_SAFE_TOP - y2
        used = strip_block_h + hint_h
        gap = max(28*SCALE, (available - used)/3)

        strip_top = y2 + gap
        strip_y = strip_top + icon_2x/2
        slot_w = (W - MARGIN*2) / n
        for i, (glyph, label) in enumerate(journey_steps):
            cx_logical = (MARGIN + slot_w*i + slot_w/2) / SCALE
            icon_tile(img, cx_logical, strip_y/SCALE, size=icon_sz, glyph=glyph, variant="grad" if i<n-1 else "cyan")
            f_lbl = font(700, 25*SCALE)
            parts = label.split("\n")
            ly = strip_top + icon_2x + 20*SCALE
            for p in parts:
                tw,_ = text_size(draw, p, f_lbl)
                cx2 = MARGIN + slot_w*i + slot_w/2
                draw.text((cx2-tw/2, ly), p, font=f_lbl, fill=NAVY_SOFT)
                ly += 32*SCALE
            if i < n-1:
                ax = MARGIN + slot_w*(i+1)
                draw_arrow(draw, ax, strip_y, 34*SCALE, GREY_DOT, width=5*SCALE)

        hint_y = strip_top + strip_block_h + gap
        draw.text(((W-tw_hint-46*SCALE)/2, hint_y), swipe_hint, font=f_hint, fill=GREY_TXT)
        draw_arrow(draw, (W-tw_hint-46*SCALE)/2+tw_hint+34*SCALE, hint_y+18*SCALE, 26*SCALE, GREY_TXT, width=4*SCALE)

    return save(img, index, out_dir)

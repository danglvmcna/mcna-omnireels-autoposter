"""
MCNA Schematic Engine v2 — CHROME (phan dung lai cho MOI video)
Khong sua file nay khi lam video moi. Chi viet mot file scene_<topic>.py.

Chay:  python3 render.py scene_columnar
"""
import os, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SS = 1080, 1920, 30, 2
ASSETS = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(ASSETS, "logo-mcna.png")

# ---------------------------------------------------------------- palette (light / logo tone)
BG          = (255, 255, 255)
TINT        = (238, 241, 253)
DOT         = (192, 201, 236)
LINE_IDLE   = (197, 205, 235)
TXT_GHOST   = (128, 137, 179)
TXT_DIM     = (106, 115, 158)
TXT_MID     = (62, 70, 118)
TXT_BRIGHT  = (20, 27, 60)
VIOLET      = (132, 84, 241)
VIOLET_SOFT = (112, 72, 232)
BLUE        = (76, 80, 231)
CYAN        = (11, 143, 201)
CYAN_HI     = (79, 195, 240)
ROSE        = (226, 62, 92)
ROSE_DIM    = (243, 176, 189)
CELL_BG     = (255, 255, 255)
PILL_BG     = (246, 247, 254)

WORDMARK = "MCNA TECHNOLOGY SCHOOL"
BRANDL   = "mcna.vn   |   0939.866.825"

# ---------------------------------------------------------------- fonts
FONT_URLS = {
    "PJS.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/plusjakartasans/PlusJakartaSans%5Bwght%5D.ttf",
    "JBM.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",
}
def ensure_fonts():
    for name, url in FONT_URLS.items():
        p = os.path.join(ASSETS, name)
        if not os.path.exists(p):
            subprocess.run(["curl", "-sfLo", p, url], check=True)
ensure_fonts()

_fc = {}
def font(kind, size, weight):
    k = (kind, size, weight)
    if k in _fc: return _fc[k]
    f = ImageFont.truetype(os.path.join(ASSETS, "PJS.ttf" if kind == "s" else "JBM.ttf"), size * SS)
    f.set_variation_by_name(weight)
    _fc[k] = f
    return f

# ---------------------------------------------------------------- math / draw helpers
def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def seg(f, a, b): return max(0.0, min(1.0, (f / FPS - a) / (b - a)))
def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))
def rgba(c, a): return (c[0], c[1], c[2], max(0, min(255, int(round(a * 255)))))
def S(v): return int(round(v * SS))

def text(d, xy, s, f, col, a=1.0, anchor="la", track=0):
    if a <= 0.003: return
    x, y = S(xy[0]), S(xy[1])
    if track == 0:
        d.text((x, y), s, font=f, fill=rgba(col, a), anchor=anchor); return
    tr = S(track)
    ws = [d.textlength(ch, font=f) for ch in s]
    total = sum(ws) + tr * (len(s) - 1)
    if anchor[0] == "m": x -= total / 2
    elif anchor[0] == "r": x -= total
    va = anchor[1]
    cx = x
    for ch, w in zip(s, ws):
        d.text((cx, y), ch, font=f, fill=rgba(col, a), anchor="l" + va)
        cx += w + tr

def tw(d, s, f, track=0):
    return (sum(d.textlength(ch, font=f) for ch in s) + S(track) * (len(s) - 1)) / SS

def rrect(d, box, r, outline=None, fill=None, wdt=1.5, a=1.0):
    if a <= 0.003: return
    d.rounded_rectangle([S(box[0]), S(box[1]), S(box[2]), S(box[3])], radius=S(r),
                        outline=rgba(outline, a) if outline else None,
                        fill=rgba(fill, a) if fill else None, width=max(1, S(wdt)))

def line(d, p0, p1, col, wdt=1.5, a=1.0):
    if a <= 0.003: return
    d.line([S(p0[0]), S(p0[1]), S(p1[0]), S(p1[1])], fill=rgba(col, a), width=max(1, S(wdt)))

# ---------------------------------------------------------------- background + logo
def build_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W / 2) / (W * 0.85); dy = (yy - H / 2) / (H * 0.72)
    g = np.clip(1.0 - np.sqrt(dx * dx + dy * dy), 0, 1) ** 2.0
    img = np.zeros((H, W, 3), np.float32)
    for i in range(3):
        img[..., i] = TINT[i] + (BG[i] - TINT[i]) * (0.25 + 0.75 * g)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for y in range(22, H, 44):
        for x in range(22, W, 44):
            d.point((x, y), fill=mix(BG, DOT, 0.34 + 0.60 * float(g[y, x])))
    return im

BGPLATE = build_bg()

LOGO_H = 70
_lg = Image.open(LOGO_PATH).convert("RGBA")
_lg = _lg.crop(_lg.split()[3].getbbox())
LOGO = _lg.resize((int(round(LOGO_H * _lg.width / _lg.height)), LOGO_H), Image.LANCZOS)

def paste_logo(frame, alpha):
    if alpha <= 0.004: return
    lg = LOGO
    if alpha < 0.999:
        a = lg.split()[3].point(lambda v: int(v * alpha))
        lg = lg.copy(); lg.putalpha(a)
    frame.paste(lg, (int(W / 2 - lg.width / 2), 48), lg)

# ---------------------------------------------------------------- brand frame
GRID_TOP = 440          # moc tren cua vung than video (scene ve tu day tro xuong)
BODY_BOT = 1330         # moc duoi truoc khoi counter
CNT_CY   = 1462

def draw_chrome(d, fi, sc, fade_out):
    """Header (logo/wordmark/hashtag/title), pill query, footer. Tra ve alpha logo."""
    a = ease(seg(fi, 0.0, 1.0)) * fade_out
    text(d, (W / 2, 136), WORDMARK, font("m", 21, "Medium"), TXT_DIM, a * 0.9, "ma", track=5)
    ah = ease(seg(fi, 0.35, 1.35)) * fade_out
    text(d, (W / 2, 174), sc.HANDLE, font("m", 20, "Medium"),
         mix(TXT_DIM, VIOLET, 0.40), ah * 0.95, "ma", track=2)
    a2 = ease(seg(fi, 0.15, 1.15)) * fade_out
    text(d, (W / 2, 208 + 16 * (1 - a2)), sc.TITLE, font("s", 88, "ExtraBold"), VIOLET, a2, "ma")

    ap = ease(seg(fi, 0.7, 1.7)) * fade_out
    if ap > 0.003 and sc.PILL:
        fq = font("m", 24, "Medium")
        pw, ph = tw(d, sc.PILL, fq) + 56, 60
        px, py = W / 2 - pw / 2, 318
        rrect(d, (px, py, px + pw, py + ph), 10, outline=LINE_IDLE, fill=PILL_BG, wdt=1.5, a=ap)
        text(d, (W / 2, py + ph / 2), sc.PILL, fq, TXT_MID, ap, "mm")

    af = ease(seg(fi, 1.4, 2.2)) * fade_out
    text(d, (W / 2, 1806), sc.TAGLINE, font("m", 22, "Medium"), TXT_DIM, af * 0.9, "mm", track=6)
    text(d, (W / 2, 1858), BRANDL, font("m", 20, "Medium"), TXT_GHOST, af * 0.9, "mm", track=3)
    return a

def draw_label(d, fi, s, at, until, col=None, a_extra=1.0):
    """Nhan khoi in hoa gian chu ngay tren luoi (y=406)."""
    aa = ease(seg(fi, at, at + 0.6)) * a_extra
    if until is not None:
        aa *= (1 - ease(seg(fi, until, until + 0.8)))
    text(d, (W / 2, 406), s, font("m", 21, "Medium"), col or TXT_DIM, aa, "mm", track=5)

def draw_counter(d, fi, val, col, cap1, cap2, appear=(2.6, 3.2), pulse_win=None, fade_out=1.0):
    ac = ease(seg(fi, *appear)) * fade_out
    if ac <= 0.003: return
    t = fi / FPS
    pulse = 1.0
    if pulse_win and pulse_win[0] <= t <= pulse_win[1]:
        pulse = 0.82 + 0.18 * math.cos((t - pulse_win[0]) * 7.5)
    bx0, bx1, by0, by1, arm = 318, 762, CNT_CY - 90, CNT_CY + 104, 34
    for ax, ay, sx, sy in [(bx0, by0, 1, 1), (bx1, by0, -1, 1), (bx0, by1, 1, -1), (bx1, by1, -1, -1)]:
        line(d, (ax, ay), (ax + arm * sx, ay), col, 2.2, ac * 0.9 * pulse)
        line(d, (ax, ay), (ax, ay + arm * sy), col, 2.2, ac * 0.9 * pulse)
    text(d, (W / 2, CNT_CY - 24), f"{val}", font("s", 108, "ExtraBold"), col, ac * pulse, "mm")
    text(d, (W / 2, CNT_CY + 48), cap1, font("m", 21, "Medium"), TXT_DIM, ac, "mm", track=6)
    text(d, (W / 2, CNT_CY + 78), cap2, font("m", 20, "Medium"),
         mix(TXT_DIM, col, 0.35), ac, "mm", track=5)

def draw_bars(d, fi, rows, t0, maxv, fade_out=1.0, base_y=1616, maxw=620):
    """rows = [(nhan, gia_tri, mau), ...] — khoi so sanh cuoi video."""
    ab = ease(seg(fi, t0, t0 + 0.8)) * fade_out
    if ab <= 0.003: return
    grow = ease(seg(fi, t0 + 0.3, t0 + 1.4))
    fb = font("m", 19, "Medium")
    for i, (lbl, v, c) in enumerate(rows):
        y = base_y + i * 48
        bw = maxw * (v / maxv) * grow
        text(d, (92, y + 12), lbl, fb, TXT_DIM, ab, "lm", track=3)
        rrect(d, (302, y, 302 + max(bw, 2), y + 24), 5, fill=c, outline=None, a=ab * 0.92)
        if grow > 0.85:
            text(d, (302 + max(bw, 2) + 16, y + 12), f"{v}", fb, c, ab, "lm")

def draw_payoff(d, fi, s, t0, fade_out=1.0, base_y=1616):
    aX = ease(seg(fi, t0 + 1.5, t0 + 2.2)) * fade_out
    text(d, (W / 2, base_y + 118), s, font("s", 32, "Bold"),
         mix(VIOLET, CYAN, 0.40), aX, "mm", track=2)

def get_ffmpeg():
    import shutil
    ff = shutil.which("ffmpeg")
    if ff: return ff
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"

# ---------------------------------------------------------------- render loop
def render(sc, out_mp4, wav=None):
    ffmpeg_exe = get_ffmpeg()
    n = int(round(sc.DUR * FPS))
    p = subprocess.Popen(
        [ffmpeg_exe, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", out_mp4], stdin=subprocess.PIPE)
    for i in range(n):
        ov = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        fo = 1.0 - ease(seg(i, sc.DUR - 2.27, sc.DUR))
        a = draw_chrome(d, i, sc, fo)
        sc.body(d, i, fo)
        ov = ov.resize((W, H), Image.BILINEAR)
        fr = BGPLATE.copy(); fr.paste(ov, (0, 0), ov); paste_logo(fr, a)
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    if wav and os.path.exists(wav):
        tmp = out_mp4.replace(".mp4", "_tmp.mp4")
        os.rename(out_mp4, tmp)
        subprocess.run([ffmpeg_exe, "-v", "error", "-y", "-i", tmp, "-i", wav,
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", out_mp4], check=True)
        os.remove(tmp)


def preview(sc, secs, outdir):
    os.makedirs(outdir, exist_ok=True)
    for s in secs:
        i = int(s * FPS)
        ov = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        fo = 1.0 - ease(seg(i, sc.DUR - 2.27, sc.DUR))
        a = draw_chrome(d, i, sc, fo)
        sc.body(d, i, fo)
        ov = ov.resize((W, H), Image.LANCZOS)
        fr = BGPLATE.copy(); fr.paste(ov, (0, 0), ov); paste_logo(fr, a)
        fr.save(f"{outdir}/prev_{s}.png")

# ---------------------------------------------------------------- audio
def build_sfx(sc, out_wav):
    try:
        import soundfile as sf
        has_sf = True
    except ImportError:
        has_sf = False

    SR = 48000; n = int(SR * sc.DUR); t = np.arange(n) / SR
    out = np.zeros(n)
    for f, amp in [(55, 0.055), (82.5, 0.030), (110, 0.018)]:
        out += amp * np.sin(2 * np.pi * f * t + np.sin(2 * np.pi * 0.07 * t) * 0.6)
    out *= (0.35 + 0.65 * np.clip(t / 1.5, 0, 1)) * np.clip((sc.DUR - t) / 2.0, 0, 1)
    rng = np.random.default_rng(3)
    out += np.convolve(rng.normal(0, 1, n), np.ones(220) / 220, "same") * 0.010
    for (ts, fr, amp, dec, nz) in sc.SFX:
        i = int(ts * SR)
        if i >= n: continue
        L = min(int(SR * dec * 4), n - i)
        e = np.exp(-np.arange(L) / (SR * dec))
        sig = np.sin(2 * np.pi * fr * np.arange(L) / SR) * e
        if nz: sig = sig * (1 - nz) + rng.normal(0, 1, L) * e * nz
        out[i:i + L] += sig * amp
    out = out / max(1e-9, np.abs(out).max()) * 0.55
    stereo = np.stack([out, out], 1)
    if has_sf:
        sf.write(out_wav, stereo, SR)
    else:
        import wave
        pcm = (np.clip(stereo, -1.0, 1.0) * 32767).astype(np.int16).tobytes()
        with wave.open(out_wav, "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm)


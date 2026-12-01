import json, math, sys, os, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

STT, FONTS, BASE, OUT = sys.argv[1:5]
STILLS = [float(x) for x in sys.argv[5:]]
W, H, FPS = 1080, 1920, 30
DUR = 60.7
N = round(DUR * FPS)

NAVY = (43, 57, 144)
SKY = (46, 155, 230)
GOLD = (255, 207, 112)

def F(n, s): return ImageFont.truetype(f"{FONTS}/{n}.ttf", s)
f_cap = F("Montserrat-800", 64)
f_phone = F("Montserrat-800", 70)
f_ph_top = F("Montserrat-700", 30)
f_slog = F("Fraunces-600", 70)

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def back(x):
    x = min(max(x, 0.0), 1.0); c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------------- logo (vector recreation) ----------------
def star8(cx, cy, r1, r2):
    pts = []
    for i in range(16):
        r = r1 if i % 2 == 0 else r2
        a = math.pi * i / 8 - math.pi / 2
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def spark(d, cx, cy, r, col):
    d.polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
               (cx, cy + r), (cx - r * 0.28, cy + r * 0.28), (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)], fill=col)

def make_logo(width, text_col=NAVY, icon_col=SKY, bar_col=NAVY):
    S = 4
    w, h = 900 * S, 620 * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    s = S
    # carpet icon
    x0, y0, x1, y1 = 230 * s, 40 * s, 520 * s, 250 * s
    for k in range(8):  # fringe left
        yy = y0 + 18 * s + k * 25 * s
        d.rectangle([x0 - 44 * s, yy, x0 - 4 * s, yy + 11 * s], fill=icon_col)
    d.rectangle([x0, y0, x1, y1], outline=icon_col, width=22 * s)
    d.rectangle([x0 + 44 * s, y0 + 44 * s, x1 - 44 * s, y1 - 44 * s], outline=icon_col, width=14 * s)
    for cx in (x0 + 125 * s, x0 + 220 * s):
        d.polygon(star8(cx, (y0 + y1) / 2, 40 * s, 27 * s), outline=icon_col, width=9 * s)
    # cover right part of carpet behind the squeegee (cleaned area)
    d.rectangle([x1 - 30 * s, y0 - 20 * s, x1 + 40 * s, y1 + 20 * s], fill=(0, 0, 0, 0))
    # squeegee
    bx = x1 - 24 * s
    d.rounded_rectangle([bx - 13 * s, y0 - 6 * s, bx + 13 * s, y1 + 6 * s], radius=12 * s, fill=bar_col)
    d.rounded_rectangle([bx - 4 * s, y0 + 70 * s, bx + 4 * s, y0 + 140 * s], radius=4 * s, fill=icon_col)
    d.rounded_rectangle([bx, (y0 + y1) / 2 - 8 * s, bx + 240 * s, (y0 + y1) / 2 + 8 * s], radius=8 * s, fill=bar_col)
    for (cx, cy, r) in [(600, 60, 30), (700, 70, 20), (585, 180, 18), (680, 205, 32)]:
        spark(d, cx * s, cy * s, r * s, icon_col)
    # text
    ft = ImageFont.truetype(f"{FONTS}/Montserrat-800.ttf", 150 * s)
    fs = ImageFont.truetype(f"{FONTS}/Montserrat-600.ttf", 76 * s)
    t1 = "KARIMOFF"; tw = d.textlength(t1, font=ft)
    d.text(((w - tw) / 2, 290 * s), t1, font=ft, fill=text_col)
    t2 = "CLEANING"; tw2 = d.textlength(t2, font=fs)
    d.text(((w - tw2) / 2, 470 * s), t2, font=fs, fill=text_col)
    bb = im.getbbox(); im = im.crop(bb)
    r = width / im.width
    return im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)

LOGO_FILE = os.environ.get("LOGO")
if LOGO_FILE:
    _L = Image.open(LOGO_FILE).convert("RGBA")
    # remove white background
    a = np.array(_L).astype(np.int16)
    wh = (a[..., 0] > 235) & (a[..., 1] > 235) & (a[..., 2] > 235)
    a[wh, 3] = 0
    _L = Image.fromarray(a.astype(np.uint8)); _L = _L.crop(_L.getbbox())
    def logo_at(width):
        r = width / _L.width
        return _L.resize((int(_L.width * r), int(_L.height * r)), Image.LANCZOS)
else:
    logo_at = make_logo

SMALL = logo_at(230)
# corner logo: just the logo, with a soft glow for legibility (no frame)
SMALL = logo_at(260)
pad = 30
BADGE = Image.new("RGBA", (SMALL.width + pad * 2, SMALL.height + pad * 2), (0, 0, 0, 0))
BADGE.alpha_composite(SMALL, (pad, pad))
_glow = Image.new("RGBA", BADGE.size, (255, 255, 255, 0))
_glow.putalpha(BADGE.split()[3].filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(10)).point(lambda v: min(255, int(v * 0.9))))
BADGE_SH = _glow
BIG = make_logo(760, text_col=(255, 255, 255), icon_col=(120, 196, 255), bar_col=(255, 255, 255)) if not LOGO_FILE else logo_at(760)

# ---------------- captions ----------------
d = json.load(open(STT))
words = [w for w in d["words"] if w["type"] == "word"]
sents, cur = [], []
for w in words:
    cur.append(w)
    if w["text"][-1] in ".?!": sents.append(cur); cur = []
if cur: sents.append(cur)
phrases = []
for se in sents:
    k = -(-len(se) // 5); n = len(se)
    idx = [round(i * n / k) for i in range(k + 1)]
    for i in range(k): phrases.append(se[idx[i]:idx[i + 1]])
for i, w in enumerate(words):
    w["hl_end"] = words[i + 1]["start"] - 0.02 if i + 1 < len(words) else w["end"] + 0.3
    w["hl_end"] = min(w["hl_end"], w["end"] + 0.25)
spans = []
for i, p in enumerate(phrases):
    s = p[0]["start"] - 0.08
    e = min(p[-1]["end"] + 0.5, phrases[i + 1][0]["start"] - 0.08) if i + 1 < len(phrases) else p[-1]["end"] + 0.4
    spans.append((s, e, p))

def draw_caption(img, t):
    if t >= 56.6: return
    for s, e, ws in spans:
        if not (s <= t < e): continue
        ain = ease((t - s) / 0.18); aout = ease((e - t) / 0.15); a = min(ain, aout)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
        lines, line = [], []
        for w in ws:
            test = line + [w]
            if dr.textlength(" ".join(x["text"] for x in test), font=f_cap) > 940 and line:
                lines.append(line); line = [w]
            else: line = test
        lines.append(line)
        lh = 86; y0 = 1330 - lh * len(lines) / 2 + (1 - ain) * 24
        for li, l in enumerate(lines):
            lw = dr.textlength(" ".join(x["text"] for x in l), font=f_cap)
            x = 540 - lw / 2; y = y0 + li * lh
            for w in l:
                ww = dr.textlength(w["text"], font=f_cap)
                active = w["start"] - 0.03 <= t < w["hl_end"]
                if active:
                    k = ease((t - w["start"] + 0.04) / 0.1)
                    dr.rounded_rectangle([x - 12, y - 4, x + ww + 12, y + 76], radius=18, fill=SKY + (int(235 * a * k),))
                x += dr.textlength(w["text"] + " ", font=f_cap)
        sh = lay.copy()
        dr2 = ImageDraw.Draw(sh)
        txt = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dt = ImageDraw.Draw(txt)
        for li, l in enumerate(lines):
            lw = dt.textlength(" ".join(x["text"] for x in l), font=f_cap)
            x = 540 - lw / 2; y = y0 + li * lh
            for w in l:
                dt.text((x, y), w["text"], font=f_cap, fill=(255, 255, 255, int(255 * a)),
                        stroke_width=0)
                x += dt.textlength(w["text"] + " ", font=f_cap)
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        shadow.putalpha(txt.split()[3].point(lambda v: v * 0.75))
        shadow = shadow.filter(ImageFilter.GaussianBlur(7))
        img.alpha_composite(shadow, (0, 4))
        img.alpha_composite(lay)
        img.alpha_composite(txt)
        return

# ---------------- phone icon ----------------
def phone_icon(size, col):
    S = 320
    hs = Image.new("RGBA", (S, S), (0, 0, 0, 0)); hd = ImageDraw.Draw(hs)
    c = (230, 90); r = 150
    hd.arc([c[0] - r, c[1] - r, c[0] + r, c[1] + r], 95, 175, fill=col, width=56)
    for ang in (100, 170):
        ex = c[0] + (r - 28) * math.cos(math.radians(ang)); ey = c[1] + (r - 28) * math.sin(math.radians(ang))
        hd.ellipse([ex - 46, ey - 46, ex + 46, ey + 46], fill=col)
    return hs.crop((40, 60, 300, 320)).resize((size, size), Image.LANCZOS)
PHONE = phone_icon(54, (255, 255, 255, 255))

def draw_phone(img, t, y_base):
    a = ease((t - 46.75) / 0.45)
    if a <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    num = "60-200-10-20"
    nw = ld.textlength(num, font=f_phone)
    pw = nw + 170; ph = 124
    sc = 0.85 + 0.15 * back((t - 46.75) / 0.5)
    x0 = 540 - pw / 2; y = y_base + (1 - a) * 60
    glow = 0.5 + 0.5 * math.sin(t * 4)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle([x0 - 10, y - 10, x0 + pw + 10, y + ph + 10], radius=72, fill=SKY + (int(140 * a * glow),))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
    ld.rounded_rectangle([x0, y, x0 + pw, y + ph], radius=62, fill=NAVY + (int(240 * a),), outline=(255, 255, 255, int(230 * a)), width=3)
    cx, cy = x0 + 66, y + ph / 2
    ld.ellipse([cx - 44, cy - 44, cx + 44, cy + 44], fill=SKY + (int(255 * a),))
    ring = math.sin(t * 28) * 14 if (t % 1.6) < 0.5 else 0
    p = PHONE.rotate(ring, resample=Image.BICUBIC)
    if a < 1: p.putalpha(p.split()[3].point(lambda v: v * a))
    lay.alpha_composite(p, (int(cx - 27), int(cy - 27)))
    ld.text((x0 + 130, y + 20), num, font=f_phone, fill=(255, 255, 255, int(255 * a)))
    img.alpha_composite(lay)

# ---------------- snow for end card ----------------
rng = random.Random(4)
FLAKES = [(rng.random() * W, rng.random() * H, rng.uniform(2, 6), rng.uniform(50, 130), rng.random() * 6.28) for _ in range(150)]

def end_card(img, t):
    a = ease((t - 56.6) / 0.45)
    if a <= 0: return
    bg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = np.zeros((H, W, 4), np.uint8)
    yy = np.linspace(0, 1, H)[:, None]
    g[..., 0] = (14 + 20 * yy).astype(np.uint8); g[..., 1] = (24 + 30 * yy).astype(np.uint8); g[..., 2] = (70 + 60 * yy).astype(np.uint8)
    g[..., 3] = int(232 * a)
    img.alpha_composite(Image.fromarray(g))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
    for x0, y0, r, sp, ph in FLAKES:
        y = (y0 + sp * t) % H; x = (x0 + math.sin(t + ph) * 18) % W
        dr.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(150 * a)))
    img.alpha_composite(lay)
    # logo
    k = back((t - 56.75) / 0.6)
    if k > 0.01:
        L = BIG.resize((max(1, int(BIG.width * (0.6 + 0.4 * k))), max(1, int(BIG.height * (0.6 + 0.4 * k)))), Image.LANCZOS)
        al = ease((t - 56.75) / 0.35)
        L.putalpha(L.split()[3].point(lambda v: v * al))
        img.alpha_composite(L, (540 - L.width // 2, 640 - L.height // 2))
    # light sweep
    sw = (t - 57.5) / 0.9
    if 0 < sw < 1:
        m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
        x = -300 + sw * 1700
        md.polygon([(x, 300), (x + 120, 300), (x - 180, 1000), (x - 300, 1000)], fill=120)
        m = m.filter(ImageFilter.GaussianBlur(30))
        wl = Image.new("RGBA", (W, H), (255, 255, 255, 0)); wl.putalpha(m)
        img.alpha_composite(wl)
    # slogan
    s = ease((t - 58.1) / 0.5)
    if s > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
        lw = 330 * s
        dr.line([(540 - lw, 1000), (540 + lw, 1000)], fill=GOLD + (int(255 * s),), width=4)
        tx = "Sifat bizning imzomiz"; tw = dr.textlength(tx, font=f_slog)
        dr.text((540 - tw / 2, 1035 + (1 - s) * 30), tx, font=f_slog, fill=GOLD + (int(255 * s),))
        img.alpha_composite(lay)

def flash(img, t):
    for ft in (2.0, 44.2):
        dt = t - ft
        if -0.12 < dt < 0.45:
            a = (1 - abs(dt) / 0.12) if dt < 0 else (1 - dt / 0.45)
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * max(a, 0) ** 1.5))))

# vignette (static)
yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
VIG = Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), (np.clip((r - 0.75) / 0.6, 0, 1) * 110).astype(np.uint8)]))
TOPG = np.zeros((H, W, 4), np.uint8)
TOPG[..., 3] = (np.clip(1 - yy / 330, 0, 1) * 70).astype(np.uint8)
TOPG = Image.fromarray(TOPG)

def frame(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    img.alpha_composite(VIG)
    img.alpha_composite(TOPG)
    flash(img, t)
    # corner logo
    la = 0  # corner logo removed; logo only on the end card
    if la > 0:
        b = BADGE.copy(); b.putalpha(b.split()[3].point(lambda v: v * la))
        s2 = BADGE_SH.copy(); s2.putalpha(s2.split()[3].point(lambda v: v * la))
        img.alpha_composite(s2, (20, 30))
        img.alpha_composite(b, (20, 30))
    draw_caption(img, t)
    end_card(img, t)
    if t < 56.6:
        draw_phone(img, t, 1650)
    else:
        draw_phone(img, t, 1300)
    fo = ease((DUR - t) / 0.5)
    if fo < 1:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * (1 - fo)))))
    return img

if STILLS:
    import subprocess as sp
    for s in STILLS:
        fr = frame(s)
        n = round(s * FPS)
        base = sp.run(["ffmpeg", "-v", "error", "-i", BASE, "-vf", f"select=eq(n\\,{n})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        b = Image.frombytes("RGB", (W, H), base).convert("RGBA"); b.alpha_composite(fr)
        b.convert("RGB").save(f"{OUT}_{s:05.1f}.jpg", quality=88)
    sys.exit()

p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-i", BASE, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-filter_complex", "[1:v]scale=2160:3840:flags=lanczos[o];[0:v][o]overlay=0:0:format=auto,format=yuv420p[v]", "-map", "[v]",
                      "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-level", "5.1", "-t", str(DUR), OUT], stdin=subprocess.PIPE)
for i in range(N):
    p.stdin.write(frame(i / FPS).tobytes())
p.stdin.close(); p.wait()

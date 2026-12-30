"""Flat (2D) shots: course screens, documents and reused rendered clips, composed frame by frame without Blender.

A flat shot is {"set": "flat", "secs": S, "say": ..., "chip": ..., "bg": [r, g, b], "layers": [...]}. Layers draw in order:
  {"img": "screens/x.png", "t": [t0, t1], "fade": 0.3, "cam": [[t, cx, cy, zoom], ...], "fit": "contain"|"width"}
        cx, cy: the image point (0..1) put at the frame centre; zoom 1 = the fit size. Keys are eased (smoothstep).
  {"box": [x0, y0, x1, y1], "on": <index of an img layer>, "t": [t0, t1]}       highlight frame in image coordinates
  {"cover": [x0, y0, x1, y1], "on": i, "t": [t0, t1], "reveal": [t0, t1], "steps": n}
        hides a region with the page colour, then uncovers it top to bottom in n steps (lines appearing one by one)
  {"clip": "F5/s03", "t": [t0, t1], "src0": first source frame, "rect": [x, y, w, h] (frame fractions), "frame": true}
  {"prompt": "E   Open suction valve", "pos": [x, y], "t": [t0, t1], "press": t}      game-style interaction prompt
  {"panel": {"title": ..., "rows": [[text, tick_time or null], ...]}, "pos": [x, y, w], "t": [t0, t1]}
  {"tag": "New numbers", "pos": [x, y], "t": [t0, t1]}
  {"stamp": "APPROVED", "pos": [x, y], "t": [t0, t1]}
  {"card": {"from": ..., "subject": ..., "line": ...}, "pos": [x, y, w], "t": [t0, t1], "slide": 0.5}
Clip frames are read from $HSCR_CLIPS/<VID>/sKK/f_####.jpg (frames of an earlier render, without labels)."""
import os, json, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
KIT = os.path.dirname(os.path.abspath(__file__))
ACCENT = (176, 90, 41)

def font(name, size):
    for p in (os.path.join(KIT, "fonts", name), "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def key(cam, t):
    if not cam: return (0.5, 0.5, 1.0)
    if t <= cam[0][0]: return tuple(cam[0][1:])
    for a, b in zip(cam, cam[1:]):
        if a[0] <= t <= b[0]:
            u = ease((t - a[0]) / max(1e-6, b[0] - a[0])); return tuple(a[i] + (b[i] - a[i]) * u for i in (1, 2, 3))
    return tuple(cam[-1][1:])

def alpha(L, t):
    t0, t1 = L.get("t", [0, 1e9]); f = float(L.get("fade", 0.25))
    if t < t0 or t > t1: return 0.0
    if f <= 0: return 1.0
    return min(1.0, (t - t0) / f if t0 > 0 else 1.0, (t1 - t) / f if L.get("fade_out", True) else 1.0)

_IMG = {}
def load(path, assets):
    if path not in _IMG:
        for base in (assets, os.path.join(KIT, "assets_kit"), KIT, ""):
            p = os.path.join(base, path)
            if os.path.exists(p): _IMG[path] = Image.open(p).convert("RGB"); break
        else: raise FileNotFoundError(path)
    return _IMG[path]

def place(L, t, W, H, assets):
    """Scale and offset of an image layer at time t: canvas = img * s + (ox, oy)."""
    im = load(L["img"], assets); cx, cy, z = key(L.get("cam"), t)
    fit = L.get("fit", "contain"); s0 = W / im.width if fit == "width" else min(W / im.width, H / im.height)
    s = s0 * z; ox = W / 2 - cx * im.width * s; oy = H / 2 - cy * im.height * s
    return im, s, ox, oy

def rrect(d, box, r, **kw): d.rounded_rectangle(box, radius=r, **kw)

def frame(shot, t, W, H, assets, clips):
    bg = tuple(shot.get("bg", (244, 243, 239))); im = Image.new("RGBA", (W, H), bg + (255,)); placed = {}
    S = W / 1920
    for i, L in enumerate(shot["layers"]):
        a = alpha(L, t)
        if "img" in L:
            src, s, ox, oy = place(L, t, W, H, assets); placed[i] = (src, s, ox, oy)
            if a <= 0: continue
            # crop the visible part first, then scale it (fast and sharp)
            x0 = max(0, -ox / s); y0 = max(0, -oy / s); x1 = min(src.width, (W - ox) / s); y1 = min(src.height, (H - oy) / s)
            if x1 <= x0 or y1 <= y0: continue
            crop = src.crop((int(x0), int(y0), int(math.ceil(x1)), int(math.ceil(y1))))
            tw, th = max(1, int(round((int(math.ceil(x1)) - int(x0)) * s))), max(1, int(round((int(math.ceil(y1)) - int(y0)) * s)))
            crop = crop.resize((tw, th), Image.LANCZOS).convert("RGBA")
            if L.get("shadow"):
                sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle((int(ox + x0 * s) + 8, int(oy + y0 * s) + 10, int(ox + x0 * s) + tw + 8, int(oy + y0 * s) + th + 10), fill=(0, 0, 0, int(70 * a)))
                im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
            if a < 1: crop.putalpha(int(255 * a))
            im.alpha_composite(crop, (int(round(ox + int(x0) * s)), int(round(oy + int(y0) * s))))
        elif "box" in L or "cover" in L:
            if a <= 0 or L["on"] not in placed: continue
            src, s, ox, oy = placed[L["on"]]; key_ = "box" if "box" in L else "cover"
            x0, y0, x1, y1 = L[key_]; bx = (ox + x0 * src.width * s, oy + y0 * src.height * s, ox + x1 * src.width * s, oy + y1 * src.height * s)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
            if key_ == "box":
                if L.get("dim", True): d.rectangle((0, 0, W, H), fill=(0, 0, 0, int(70 * a))); d.rectangle(bx, fill=(0, 0, 0, 0))
                rrect(d, (bx[0] - 6, bx[1] - 6, bx[2] + 6, bx[3] + 6), int(8 * S), outline=ACCENT + (int(255 * a),), width=max(3, int(5 * S)))
                im.alpha_composite(ov)
            else:
                ra, rb = L.get("reveal", [1e9, 1e9]); n = int(L.get("steps", 6))
                k = 0 if t < ra else (n if t >= rb else int((t - ra) / max(1e-6, rb - ra) * n) + 1)
                yc = bx[1] + (bx[3] - bx[1]) * k / n
                if yc < bx[3]:
                    col = tuple(L.get("color", src.getpixel((int(min(src.width - 1, x0 * src.width + 2)), int(min(src.height - 1, y1 * src.height - 2))))))
                    d.rectangle((bx[0], yc, bx[2], bx[3]), fill=col[:3] + (255,)); im.alpha_composite(ov)
        elif "clip" in L:
            if a <= 0: continue
            vid, sk = L["clip"].split("/"); fps = shot.get("_fps", 30)
            n = int(L.get("src0", 1)) + int((t - L["t"][0]) * fps * float(L.get("speed", 1.0)))
            d_ = os.path.join(clips, vid, sk); fs = sorted(f for f in os.listdir(d_) if f.startswith("f_")) if os.path.isdir(d_) else []
            if not fs: raise FileNotFoundError(f"clip frames missing: {d_}")
            nums = [int(f[2:6]) for f in fs]; pick = max([x for x in nums if x <= n], default=nums[0])
            fr = Image.open(os.path.join(d_, f"f_{pick:04d}.jpg")).convert("RGBA")
            x, y, w, h = L.get("rect", [0, 0, 1, 1]); bw, bh = int(w * W), int(h * H)
            fr = fr.resize((bw, bh), Image.LANCZOS)
            if a < 1: fr.putalpha(int(255 * a))
            if L.get("frame"):
                d = ImageDraw.Draw(im); d.rectangle((int(x * W) - 3, int(y * H) - 3, int(x * W) + bw + 2, int(y * H) + bh + 2), fill=(30, 30, 30, 255))
            im.alpha_composite(fr, (int(x * W), int(y * H)))
        elif "prompt" in L:
            if a <= 0: continue
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); f = font("Poppins-Medium.ttf", int(34 * S)); fk = font("Poppins-SemiBold.ttf", int(30 * S))
            k_, txt = L["prompt"].split(" ", 1); txt = txt.strip(); tw = d.textlength(txt, font=f); kw = int(54 * S); pad = int(18 * S)
            pressed = L.get("press") is not None and t >= L["press"]
            w_ = kw + pad * 3 + tw; h_ = int(74 * S); x = int(L["pos"][0] * W - w_ / 2); y = int(L["pos"][1] * H)
            rrect(d, (x, y, x + w_, y + h_), int(14 * S), fill=(20, 20, 20, int(200 * a)))
            kx = x + pad; ky = y + (h_ - kw) // 2
            rrect(d, (kx, ky, kx + kw, ky + kw), int(10 * S), fill=(ACCENT if pressed else (245, 245, 245)) + (int(255 * a),))
            d.text((kx + kw / 2 - d.textlength(k_, font=fk) / 2, ky + int(6 * S)), k_, font=fk, fill=((255, 255, 255) if pressed else (20, 20, 20)) + (int(255 * a),))
            d.text((kx + kw + pad, y + int(14 * S)), txt, font=f, fill=(255, 255, 255, int(255 * a))); im.alpha_composite(ov)
        elif "panel" in L:
            if a <= 0: continue
            P = L["panel"]; ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
            ft = font("Poppins-SemiBold.ttf", int(28 * S)); fr_ = font("Poppins-Regular.ttf", int(26 * S)); x = int(L["pos"][0] * W); y = int(L["pos"][1] * H); w_ = int(L["pos"][2] * W)
            rows = P.get("rows", []); h_ = int((70 + 52 * len(rows) + 16) * S)
            rrect(d, (x, y, x + w_, y + h_), int(16 * S), fill=(255, 255, 255, int(240 * a)), outline=(220, 220, 215, int(255 * a)), width=2)
            d.text((x + int(24 * S), y + int(20 * S)), P.get("title", ""), font=ft, fill=(25, 25, 25, int(255 * a)))
            for j, (txt, tick) in enumerate(rows):
                yy = y + int((76 + 52 * j) * S); done = tick is not None and t >= tick; cx = x + int(24 * S)
                rrect(d, (cx, yy, cx + int(30 * S), yy + int(30 * S)), int(6 * S), outline=(120, 120, 120, int(255 * a)), width=2, fill=((46, 125, 50) if done else (255, 255, 255)) + (int(255 * a),))
                if done: d.line((cx + int(7 * S), yy + int(16 * S), cx + int(13 * S), yy + int(23 * S), cx + int(24 * S), yy + int(8 * S)), fill=(255, 255, 255, int(255 * a)), width=max(2, int(4 * S)))
                d.text((cx + int(46 * S), yy - int(2 * S)), txt, font=fr_, fill=(30, 30, 30, int(255 * a)))
            im.alpha_composite(ov)
        elif "tag" in L:
            if a <= 0: continue
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); f = font("Poppins-SemiBold.ttf", int(30 * S))
            tw = d.textlength(L["tag"], font=f); x = int(L["pos"][0] * W); y = int(L["pos"][1] * H); pad = int(18 * S)
            rrect(d, (x, y, x + tw + 2 * pad, y + int(58 * S)), int(29 * S), fill=ACCENT + (int(240 * a),)); d.text((x + pad, y + int(10 * S)), L["tag"], font=f, fill=(255, 255, 255, int(255 * a)))
            im.alpha_composite(ov)
        elif "stamp" in L:
            if a <= 0: continue
            u = min(1.0, (t - L["t"][0]) / 0.25); sc = 1.6 - 0.6 * ease(u)
            f = font("Poppins-SemiBold.ttf", int(84 * S * sc)); tmp = Image.new("RGBA", (int(700 * S * sc), int(200 * S * sc)), (0, 0, 0, 0)); d = ImageDraw.Draw(tmp)
            col = (46, 125, 50, int(235 * a * ease(u * 1.5)))
            d.rounded_rectangle((6, 6, tmp.width - 6, tmp.height - 6), radius=int(18 * S), outline=col, width=max(4, int(9 * S * sc)))
            tw = d.textlength(L["stamp"], font=f); d.text(((tmp.width - tw) / 2, tmp.height * 0.18), L["stamp"], font=f, fill=col)
            tmp = tmp.rotate(-8, expand=True, resample=Image.BICUBIC)
            im.alpha_composite(tmp, (int(L["pos"][0] * W - tmp.width / 2), int(L["pos"][1] * H - tmp.height / 2)))
        elif "card" in L:
            if a <= 0: continue
            C = L["card"]; sl = float(L.get("slide", 0.5)); u = ease((t - L["t"][0]) / sl)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
            x = int(L["pos"][0] * W + (1 - u) * 0.35 * W); y = int(L["pos"][1] * H); w_ = int(L["pos"][2] * W); h_ = int(150 * S)
            f1 = font("Poppins-Regular.ttf", int(22 * S)); f2 = font("Poppins-SemiBold.ttf", int(28 * S)); f3 = font("Poppins-Regular.ttf", int(22 * S))
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((x + 6, y + 10, x + w_ + 6, y + h_ + 10), int(14 * S), fill=(0, 0, 0, int(60 * a))); ov.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
            rrect(d, (x, y, x + w_, y + h_), int(14 * S), fill=(255, 255, 255, int(250 * a)), outline=ACCENT + (int(255 * a),), width=3)
            d.ellipse((x + int(20 * S), y + int(22 * S), x + int(34 * S), y + int(36 * S)), fill=ACCENT + (int(255 * a),))
            d.text((x + int(46 * S), y + int(16 * S)), C.get("from", ""), font=f1, fill=(90, 90, 90, int(255 * a)))
            d.text((x + int(22 * S), y + int(52 * S)), C.get("subject", ""), font=f2, fill=(20, 20, 20, int(255 * a)))
            d.text((x + int(22 * S), y + int(98 * S)), C.get("line", ""), font=f3, fill=(70, 70, 70, int(255 * a)))
            im.alpha_composite(ov)
    return im.convert("RGB")

def render(video, k, out_dir, assets, clips, frames=None):
    shot = video["shots"][k]; fps = int(video.get("fps", 30)); shot["_fps"] = fps
    secs = float(shot["secs"]) * float(video.get("time_scale", 1.0)); n = int(round(secs * fps))
    W, H = (1080, 1920) if video.get("format") == "9:16" else (1920, 1080)
    sd = os.path.join(out_dir, f"s{k:02d}"); os.makedirs(sd, exist_ok=True)
    a, b = (1, n) if not frames else [int(x) for x in frames.split("-")]
    for fr in range(a, min(b, n) + 1):
        p = os.path.join(sd, f"f_{fr:04d}.jpg")
        if os.path.exists(p) and os.path.getsize(p) > 0: continue
        frame(shot, (fr - 1) / fps, W, H, assets, clips).save(p, quality=93)
    json.dump(dict(labels=[], titles=[]), open(os.path.join(sd, "overlay.json"), "w"))
    json.dump(dict(shot=shot, secs=secs, card=False), open(os.path.join(sd, "shot.json"), "w"))
    print(f"[flat] shot {k}: frames {a}-{min(b, n)} of {n}")

def clip_sources(video):
    """The rendered clips a video's flat shots reuse: {"F5": {"s03", ...}}."""
    need = {}
    for s in video["shots"]:
        for L in s.get("layers", []) if s.get("set") == "flat" else []:
            if "clip" in L: v, sk = L["clip"].split("/"); need.setdefault(v, set()).add(sk)
    return need

"""produce.py: makes one finished video from its JSON, end to end, and can be stopped and re-run at any point.

   python produce.py --video videos/F5.json --work /content/drive/MyDrive/HSCR_videos/work --assets /content/drive/MyDrive/HSCR_videos/_assets
                     --blender /content/blender/blender --mode preview|final
   python produce.py --queue videos/queue.txt ...      (makes every video listed, in order, skipping finished ones)

Steps (each one is skipped when its output already exists, so a re-run after a disconnect resumes where it stopped):
 1 check the JSON (validate)      2 narration with Kokoro TTS, per sentence -> timing and .srt
 3 stretch the shots to the voice  4 render every shot in Blender (frame by frame resume)
 5 draw labels, titles and cards   6 music and ambience, mix         7 encode MP4 (+ .srt) to <work>/../output
STATE.md in <work> is rewritten after every step: what is done, what failed, and the last error lines (paste it to the AI)."""
import os, sys, json, glob, math, time, shutil, subprocess, argparse, traceback, wave, struct, random, re
KIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
import validate

# ======================================================================================================== state file
def state(work, vid, step, status, detail=""):
    p = os.path.join(work, "STATE.json"); S = json.load(open(p)) if os.path.exists(p) else {}
    S.setdefault(vid, {})[step] = dict(status=status, detail=detail[-3000:], at=time.strftime("%Y-%m-%d %H:%M"))
    json.dump(S, open(p, "w"), indent=1)
    lines = ["# HSCR video state", "", "Updated " + time.strftime("%Y-%m-%d %H:%M") + ". Paste this file to the AI if something failed.", ""]
    for v, steps in S.items():
        lines.append(f"## {v}")
        for k, s in steps.items():
            lines.append(f"- {k}: **{s['status']}** ({s['at']})")
            if s["status"] == "FAILED": lines += ["```", s["detail"], "```"]
        lines.append("")
    open(os.path.join(work, "STATE.md"), "w").write("\n".join(lines))

# ======================================================================================================== 2 narration
def sentences(text):
    if isinstance(text, list): return [t.strip() for t in text if t.strip()]
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]

def silent_timing(video, wd):
    """--no-tts: timing estimated at 140 words per minute and a silent narration track (for layout tests only)."""
    import numpy as np, soundfile as sf
    t = float(video.get("voice_start", 0.8)); timing = []
    for s in sentences(video["narration"]):
        d = len(s.split()) / 140 * 60; timing.append((t, t + d, s)); t += d + 0.3
    sf.write(os.path.join(wd, "narration.wav"), np.zeros(int((t + 1) * 24000)), 24000); return timing, t + 1.0


# How the narrator must say engineering terms (the captions keep the written form).
# P&ID is spelt "P-I-D"; HAZOP and HAZID are said as words ("haz-op", "haz-id"), never letter by letter.
_DIG = "zero one two three four five six seven eight nine".split()
def _tag(m):   # plant tags are said the way people on a plant say them: P-101A -> "P one oh one A"
    return " ".join([m.group(1)] + [("oh" if c == "0" else _DIG[int(c)]) for c in m.group(2)] + ([m.group(3)] if m.group(3) else []))
SAY = [(r"\b([A-Z]{1,3})-(\d{3})([A-Z]?)\b", _tag), (r"P&IDs\b", "PIDs"), (r"P&ID\b", "PID"), (r"\bHAZOPs\b", "[HAZOPs](/hˈæzˌɑps/)"), (r"\bHAZOP\b", "[HAZOP](/hˈæzˌɑp/)"),
       (r"\bHAZIDs\b", "[HAZIDs](/hˈæzˌɪdz/)"), (r"\bHAZID\b", "[HAZID](/hˈæzˌɪd/)")]
def speakable(text):
    import re
    for a, b in SAY: text = re.sub(a, b, text)
    return text

def tts(video, wd):
    """Kokoro TTS, one wav per sentence (24 kHz). Returns [(t0, t1, text)] and total seconds, writes narration.wav."""
    adir = os.path.join(wd, "audio"); os.makedirs(adir, exist_ok=True)
    sents = sentences(video["narration"]); voice = video.get("voice", "am_michael"); speed = float(video.get("speed", 0.95))
    pipe = None; lead = float(video.get("voice_start", 0.8)); gap = float(video.get("gap", 0.3))
    import numpy as np, soundfile as sf
    parts = []; t = lead; timing = []
    for i, s in enumerate(sents):
        f = os.path.join(adir, f"{i:03d}.wav")
        if not os.path.exists(f):
            if pipe is None:
                from kokoro import KPipeline
                pipe = KPipeline(lang_code="a")
            chunks = [a for _, _, a in pipe(speakable(s), voice=voice, speed=speed)]
            audio = np.concatenate([np.asarray(c) for c in chunks]); sf.write(f, audio, 24000)
        a, sr = sf.read(f); d = len(a) / sr
        timing.append((t, t + d, s)); parts.append((t, a)); t += d + gap
    total = t + 1.0
    out = np.zeros(int(total * 24000) + 1)
    for t0, a in parts: i = int(t0 * 24000); out[i:i + len(a)] += a
    sf.write(os.path.join(wd, "narration.wav"), out, 24000)
    return timing, total

def tts_shots(video, wd, silent=False, keep_secs=False):
    """Narration tied to shots: each shot's "say" line is spoken from 0.4 s into that shot, and the shot is lengthened
    if the line needs more time (line + 0.6 s), so picture and voice always match. Sets every shot's "secs" (time_scale 1)."""
    import numpy as np, soundfile as sf
    adir = os.path.join(wd, "audio_shots"); os.makedirs(adir, exist_ok=True)
    voice = video.get("voice", "am_michael"); speed = float(video.get("speed", 0.95)); pipe = None
    t = 0.0; timing = []; parts = []
    for k, s in enumerate(video["shots"]):
        line = (s.get("say") or "").strip(); d = 0.0; a = None
        if line:
            f = os.path.join(adir, f"s{k:02d}.wav")
            if silent: d = len(line.split()) / 150 * 60 / speed; a = np.zeros(int(d * 24000))
            else:
                if not os.path.exists(f):
                    if pipe is None:
                        from kokoro import KPipeline
                        pipe = KPipeline(lang_code="a")
                    chunks = [c for _, _, c in pipe(speakable(line), voice=voice, speed=speed)]
                    sf.write(f, np.concatenate([np.asarray(c) for c in chunks]), 24000)
                a, sr = sf.read(f); d = len(a) / sr
            t0 = t + float(s.get("say_at", 0.4)); timing.append((t0, t0 + d, line)); parts.append((t0, a))
            if keep_secs:                                              # re-voicing finished frames: the shot length is fixed
                room = float(s["secs"]) - float(s.get("say_at", 0.4)) - 0.15
                if d > room: print(f"[tts] shot {k}: new line {d:.2f} s is longer than its slot {room:.2f} s")
            else:
                s["secs"] = round(max(float(s["secs"]), float(s.get("say_at", 0.4)) + d + 0.6), 2)
        t += float(s["secs"])
    out = np.zeros(int((t + 1) * 24000) + 1)
    for t0, a in parts: i = int(t0 * 24000); out[i:i + len(a)] += a
    sf.write(os.path.join(wd, "narration.wav"), out, 24000)
    video["narration"] = " ".join(x[2] for x in timing)
    return timing, t

def srt(timing, path, offset=0.0):
    def ts(x): h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60; return f"{h:02d}:{m:02d}:{int(s):02d},{int((s % 1) * 1000):03d}"
    with open(path, "w") as f:
        for i, (a, b, t) in enumerate(timing, 1):
            words = t.split(); lines = []; cur = ""
            for w in words:                                         # captions: at most 2 lines of about 42 characters
                if len(cur) + len(w) > 42: lines.append(cur.strip()); cur = ""
                cur += w + " "
            lines.append(cur.strip()); f.write(f"{i}\n{ts(a + offset)} --> {ts(b + offset)}\n" + "\n".join(lines) + "\n\n")

# ======================================================================================================== 4 render shots
def render_shots(video, vjson, wd, A):
    fps = int(video.get("fps", 24)); n = len(video["shots"])
    for k in range(n):
        sd = os.path.join(wd, "shots", f"s{k:02d}"); secs = float(video["shots"][k]["secs"]) * video.get("time_scale", 1.0)
        need = int(round(secs * fps)); step = 4 if A.mode == "preview" else 1
        have = len([f for f in glob.glob(os.path.join(sd, "f_*.jpg")) if os.path.getsize(f) > 0])
        if os.path.exists(os.path.join(sd, "overlay.json")) and have >= len(range(1, need + 1, step)):
            print(f"[produce] shot {k}: done ({have} frames)"); continue
        cmd = [A.blender, "-b", "--factory-startup", "-P", os.path.join(KIT, "render_shot.py"), "--", "--video", vjson, "--shot", str(k),
               "--out", os.path.join(wd, "shots"), "--assets", A.assets, "--mode", A.mode] + (["--samples", A.samples] if A.samples else []) + (["--cpu"] if A.cpu else [])
        print("[produce] rendering shot", k, "of", n - 1, flush=True)
        r = subprocess.run(cmd, capture_output=True, text=True)
        log = (r.stdout or "")[-4000:] + (r.stderr or "")[-4000:]
        open(os.path.join(wd, f"render_s{k:02d}.log"), "w").write(log)
        if r.returncode != 0 or "Traceback" in log:
            raise RuntimeError(f"shot {k} failed:\n" + "\n".join([l for l in log.splitlines() if "Error" in l or "Traceback" in l or "File " in l or l.startswith("  ")][-30:]))

# ======================================================================================================== 5 overlay
from PIL import Image, ImageDraw, ImageFont, ImageFilter
def font(name, size):
    for p in (os.path.join(A_glob["assets"], "fonts", name), os.path.join(KIT, "fonts", name), "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()
A_glob = dict(assets=".")
ACCENT = (176, 90, 41)

def draw_label(im, d, text, p, side, s):
    W, H = im.size; x, y = p[0] * W, p[1] * H
    if not (0.02 < p[0] < 0.98 and 0.02 < p[1] < 0.98): return
    f = font("Poppins-Medium.ttf", int(30 * s)); tw = d.textlength(text, font=f); pad = 14 * s; bh = 30 * s + 2 * pad * 0.7
    dx = (110 * s) if side == "right" else -(110 * s) - tw - 2 * pad; bx = min(max(10, x + dx), W - tw - 2 * pad - 10); by = min(max(10, y - 95 * s), H - bh - 10)
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    ex = bx if bx > x else bx + tw + 2 * pad
    od.line((x, y, ex, by + bh / 2), fill=(255, 255, 255, 230), width=max(2, int(2.5 * s)))
    od.ellipse((x - 6 * s, y - 6 * s, x + 6 * s, y + 6 * s), fill=(255, 255, 255, 240))
    od.rounded_rectangle((bx, by, bx + tw + 2 * pad, by + bh), radius=int(10 * s), fill=(29, 29, 29, 204))
    od.text((bx + pad, by + pad * 0.55), text, font=f, fill=(255, 255, 255, 255)); im.alpha_composite(ov)

def draw_title(im, text, sub, s, card=False, logo=None, alpha=1.0):
    W, H = im.size; dark = Image.new("RGBA", im.size, (0, 0, 0, int((150 if card else 95) * alpha))); im.alpha_composite(dark)
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov); a = int(255 * alpha)
    f1 = font("Poppins-SemiBold.ttf", int(70 * s)); f2 = font("Poppins-Regular.ttf", int(36 * s))
    yc = H * (0.42 if card else 0.70)
    if card and logo and os.path.exists(logo):
        lg = Image.open(logo).convert("RGBA"); r = min((80 * s) / lg.height, (W * 0.8) / lg.width); lg = lg.resize((int(lg.width * r), int(lg.height * r)), Image.LANCZOS)
        lg.putalpha(lg.getchannel("A").point(lambda v: int(v * alpha))); ov.alpha_composite(lg, (int(W / 2 - lg.width / 2), int(yc - 150 * s)))
    lines = [text] if d.textlength(text, font=f1) < W * 0.86 else _wrap(d, text, f1, W * 0.86)
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=f1); d.text(((W - tw) / 2 if card else 90 * s, yc + i * 84 * s), ln, font=f1, fill=(255, 255, 255, a))
    yb = yc + len(lines) * 84 * s + 10 * s
    if not card: d.rectangle((90 * s, yc - 26 * s, 90 * s + 120 * s, yc - 18 * s), fill=ACCENT + (a,))
    if sub:
        tw = d.textlength(sub, font=f2); d.text(((W - tw) / 2 if card else 90 * s, yb), sub, font=f2, fill=ACCENT + (a,) if card else (235, 235, 235, a))
    im.alpha_composite(ov)

def _wrap(d, text, f, maxw):
    out, cur = [], ""
    for w in text.split():
        if d.textlength(cur + w, font=f) > maxw: out.append(cur.strip()); cur = ""
        cur += w + " "
    return out + [cur.strip()]

_BUG = {}
def draw_bug(im, s, logo):
    """HSCR logo in the top-right corner of every frame (on a soft dark pill so it reads on bright skies)."""
    if not (logo and os.path.exists(logo)): return
    key = (im.size, logo)
    if key not in _BUG:
        lg = Image.open(logo).convert("RGBA"); hh = int(40 * s); lg = lg.resize((int(lg.width * hh / lg.height), hh), Image.LANCZOS)
        pad = int(12 * s); ov = Image.new("RGBA", (lg.width + 2 * pad, hh + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        d.rounded_rectangle((0, 0, ov.width - 1, ov.height - 1), radius=int(12 * s), fill=(20, 20, 20, 120)); ov.alpha_composite(lg, (pad, pad))
        ov.putalpha(ov.getchannel("A").point(lambda v: int(v * 0.9))); _BUG[key] = ov
    ov = _BUG[key]; m = int(28 * s); im.alpha_composite(ov, (im.width - ov.width - m, m))

def end_card(im, s, logo, video):
    """Closing card: HSCR logo, programme name and the website, over the last frame darkened."""
    W, H = im.size; im.alpha_composite(Image.new("RGBA", im.size, (12, 12, 12, 215)))
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    if logo and os.path.exists(logo):
        lg = Image.open(logo).convert("RGBA"); r = min((96 * s) / lg.height, (W * 0.8) / lg.width); lg = lg.resize((int(lg.width * r), int(lg.height * r)), Image.LANCZOS)
        ov.alpha_composite(lg, (int(W / 2 - lg.width / 2), int(H * 0.36)))
    f1 = font("Poppins-SemiBold.ttf", int(46 * s)); f2 = font("Poppins-Regular.ttf", int(34 * s))
    for t, f, y, col in ((video.get("end_line", "Plant Lifecycle Emulation"), f1, 0.52, (255, 255, 255, 255)), ("hscrgroups.com", f2, 0.60, ACCENT + (255,))):
        tw = d.textlength(t, font=f); d.text(((W - tw) / 2, H * y), t, font=f, fill=col)
    im.alpha_composite(ov)

def draw_chip(im, text, s, alpha=1.0):
    """Lower-third label for a whole shot ("Choose your role"): dark pill with the HSCR accent bar, bottom left."""
    W, H = im.size; ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov); f = font("Poppins-SemiBold.ttf", int(38 * s))
    tw = d.textlength(text, font=f); x = int(80 * s); y = int(H - 190 * s); pad = int(22 * s); a = int(255 * alpha)
    d.rounded_rectangle((x, y, x + tw + 2 * pad + int(14 * s), y + int(76 * s)), radius=int(12 * s), fill=(24, 24, 24, int(215 * alpha)))
    d.rectangle((x, y, x + int(10 * s), y + int(76 * s)), fill=ACCENT + (a,))
    d.text((x + pad + int(14 * s), y + int(14 * s)), text, font=f, fill=(255, 255, 255, a)); im.alpha_composite(ov)

def draw_lines(im, lines, s, alpha=1.0):
    """Extra centred lines under a card title (end card: package, launch, website)."""
    W, H = im.size; ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov); y = H * 0.585; a = int(255 * alpha)
    for i, ln in enumerate(lines):
        f = font("Poppins-Regular.ttf" if i < len(lines) - 1 else "Poppins-Medium.ttf", int(36 * s)); tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2, y), ln, font=f, fill=(ACCENT + (a,)) if i == len(lines) - 1 else (235, 235, 235, a)); y += 58 * s
    im.alpha_composite(ov)

def draw_caption(im, text, s):
    W, H = im.size; d0 = ImageDraw.Draw(im); f = font("Poppins-Medium.ttf", int(40 * s)); lines = _wrap(d0, text, f, W * 0.8)[:2]
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov); y = H * 0.80
    for ln in lines:
        tw = d.textlength(ln, font=f); d.rounded_rectangle(((W - tw) / 2 - 16, y - 6, (W + tw) / 2 + 16, y + 52 * s), 8, fill=(0, 0, 0, 160))
        d.text(((W - tw) / 2, y), ln, font=f, fill=(255, 255, 255, 255)); y += 60 * s
    im.alpha_composite(ov)

def composite(video, wd, timing, A):
    """Writes every output frame to <wd>/comp/c_%06d.jpg; in preview mode missing frames repeat the last rendered one."""
    cd = os.path.join(wd, "comp"); os.makedirs(cd, exist_ok=True); fps = int(video.get("fps", 24)); g = 0
    burn = video.get("burn_captions", video.get("format") == "9:16"); logo = os.path.join(A.assets, "logo", "hscr_logo.png")
    if not os.path.exists(logo): logo = os.path.join(KIT, "assets_kit", "logo", "hscr_logo.png")   # the kit's copy, drawn from the website header
    for k, sh in enumerate(video["shots"]):
        sd = os.path.join(wd, "shots", f"s{k:02d}"); ov = json.load(open(os.path.join(sd, "overlay.json"))); meta = json.load(open(os.path.join(sd, "shot.json")))
        n = int(round(meta["secs"] * fps)); t_shot0 = sum(float(s["secs"]) * video.get("time_scale", 1.0) for s in video["shots"][:k])
        have = [f for f in range(1, n + 1) if os.path.exists(os.path.join(sd, f"f_{f:04d}.jpg")) and os.path.getsize(os.path.join(sd, f"f_{f:04d}.jpg")) > 0]
        for fr in range(1, n + 1):
            g += 1; dst = os.path.join(cd, f"c_{g:06d}.jpg")
            if os.path.exists(dst) or not have: continue
            prv = max([f for f in have if f <= fr], default=have[0]); nxt = min([f for f in have if f >= fr], default=have[-1])
            im = Image.open(os.path.join(sd, f"f_{prv:04d}.jpg")).convert("RGBA")
            if nxt != prv:                                  # preview renders every 4th frame: cross-fade between them so motion reads smoothly
                im = Image.blend(im, Image.open(os.path.join(sd, f"f_{nxt:04d}.jpg")).convert("RGBA"), (fr - prv) / (nxt - prv))
            if A.mode == "preview": im = im.resize((1920, 1080) if im.width > im.height else (1080, 1920))
            s = im.width / 1920 if im.width > im.height else im.width / 1080; d = ImageDraw.Draw(im); t = (fr - 1) / fps
            for lb in ov["labels"]:
                if lb["t0"] <= t <= lb["t1"]:
                    p = lb["pos"].get(str(fr)) or lb["pos"].get(str(max(1, fr - fr % 4))) if isinstance(lb["pos"], dict) else None
                    if p: draw_label(im, d, lb["text"], p, lb.get("side", "right"), s)
            for ti in ov["titles"]:
                if ti["t0"] <= t <= ti["t1"]:
                    fade = min(1.0, (t - ti["t0"]) / 0.6, (ti["t1"] - t) / 0.6 + 0.0001)
                    draw_title(im, ti["text"], ti.get("sub", ""), s, card=meta["card"], logo=logo, alpha=max(0, fade))
            if meta["card"] and not ov["titles"]:
                draw_title(im, sh.get("title", ""), sh.get("sub", ""), s, card=True, logo=logo)
            if meta["card"] and sh.get("lines"):
                draw_lines(im, sh["lines"], s, alpha=max(0.0, min(1.0, (t - 0.3) / 0.6)))
            if sh.get("chip") and 0.3 <= t <= meta["secs"] - 0.15:
                draw_chip(im, sh["chip"], s, alpha=max(0.0, min(1.0, (t - 0.3) / 0.4, (meta["secs"] - 0.15 - t) / 0.3)))
            if burn:
                tg = t_shot0 + t
                for a, b, txt in timing:
                    if a <= tg <= b: draw_caption(im, txt, s)
            if not meta["card"] and not (sh.get("set") == "flat" and any("img" in L for L in sh.get("layers", []))): draw_bug(im, s, logo)   # course screens carry their own HSCR header
            im.convert("RGB").save(dst, quality=92); last = dst
    # closing card (2.5 s): fades in over the last frame
    if video.get("end_card", True) and g:
        base = Image.open(os.path.join(cd, f"c_{g:06d}.jpg")).convert("RGBA"); s = base.width / 1920 if base.width > base.height else base.width / 1080
        card = base.copy(); end_card(card, s, logo, video); n_end = int(2.5 * fps)
        for i in range(n_end):
            g += 1; dst = os.path.join(cd, f"c_{g:06d}.jpg")
            if os.path.exists(dst): continue
            a = min(1.0, i / (0.6 * fps)); Image.blend(base, card, a).convert("RGB").save(dst, quality=92)
    return g

# ======================================================================================================== 6 music and ambience
MUSIC = {   # royalty-free tracks by Kevin MacLeod (incompetech.com), licence CC BY 4.0: the credit line must go in the video description
    "calm_corporate": dict(url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Inspired.mp3",
                           credit='"Inspired" Kevin MacLeod (incompetech.com). Licensed under Creative Commons: By Attribution 4.0 License. http://creativecommons.org/licenses/by/4.0/'),
    "hopeful": dict(url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Wholesome.mp3",
                    credit='"Wholesome" Kevin MacLeod (incompetech.com). Licensed under Creative Commons: By Attribution 4.0 License. http://creativecommons.org/licenses/by/4.0/'),
}
def music_file(name, assets, seconds):
    """The named track from assets/music (downloaded once), or a soft synthesized pad (our own, no licence needed) if the download fails."""
    md = os.path.join(assets, "music"); os.makedirs(md, exist_ok=True); f = os.path.join(md, name + ".mp3")
    if name in MUSIC and not os.path.exists(f):
        subprocess.run(["wget", "-q", "-O", f, MUSIC[name]["url"]]);
        if os.path.exists(f) and os.path.getsize(f) < 100000: os.remove(f)
    if os.path.exists(f): return f, MUSIC.get(name, {}).get("credit", "")
    print("[produce] music download failed: using the synthesized pad (no credit needed)")
    import numpy as np, soundfile as sf
    sr = 44100; t = np.arange(int(sr * (seconds + 2))) / sr; out = np.zeros_like(t)
    chords = [(220.0, 277.18, 329.63), (196.0, 246.94, 293.66), (174.61, 220.0, 261.63), (196.0, 246.94, 329.63)]
    for i, ch in enumerate(chords * int(seconds / 16 + 2)):
        a0 = i * 4.0; m = (t >= a0) & (t < a0 + 5.0); tt = t[m] - a0; env = np.sin(np.pi * np.clip(tt / 5.0, 0, 1)) ** 2
        for fr in ch: out[m] += env * (np.sin(2 * np.pi * fr * tt) + 0.3 * np.sin(2 * np.pi * 2 * fr * tt)) / 6
    f = os.path.join(md, "pad_synth.wav"); sf.write(f, 0.5 * out / (np.abs(out).max() + 1e-9), sr); return f, ""

def ambience(seconds, path):
    import numpy as np, soundfile as sf
    sr = 44100; n = int(sr * seconds); w = np.cumsum(np.random.randn(n)); w -= np.convolve(w, np.ones(2000) / 2000, "same")   # brown noise: distant fans
    hum = 0.25 * np.sin(2 * np.pi * 100 * np.arange(n) / sr) + 0.1 * np.sin(2 * np.pi * 50 * np.arange(n) / sr)                 # motor hum
    a = w / (np.abs(w).max() + 1e-9) + 0.3 * hum; sf.write(path, 0.4 * a / np.abs(a).max(), sr)

# ======================================================================================================== 7 encode
def encode(video, wd, nframes, A, out_dir):
    fps = int(video.get("fps", 24)); secs = nframes / fps; os.makedirs(out_dir, exist_ok=True)
    name = f"HSCR_{video['id']}_{video.get('slug', 'video')}_v{video.get('version', 1)}" + ("_PREVIEW" if A.mode == "preview" else "")
    inputs = ["-framerate", str(fps), "-i", os.path.join(wd, "comp", "c_%06d.jpg"), "-i", os.path.join(wd, "narration.wav")]
    filt = "[1:a]apad,atrim=0:%.2f,volume=1.0[v]" % secs; mix = ["[v]"]; credit = ""
    if video.get("music"):
        mf, credit = music_file(video["music"], A.assets, secs); inputs += ["-stream_loop", "-1", "-i", mf]
        filt += ";[2:a]atrim=0:%.2f,afade=t=in:d=1.5,afade=t=out:st=%.2f:d=2.5,volume=%.3f[m]" % (secs, max(0, secs - 2.5), video.get("music_level", 0.12)); mix.append("[m]")
    if video.get("ambience", True):
        af = os.path.join(wd, "ambience.wav"); ambience(secs, af); i = len([x for x in inputs if x == "-i"])
        inputs += ["-i", af]; filt += ";[%d:a]volume=%.3f[a]" % (i, video.get("ambience_level", 0.05)); mix.append("[a]")
    filt += ";" + "".join(mix) + "amix=inputs=%d:normalize=0,alimiter=limit=0.95[out]" % len(mix)
    mp4 = os.path.join(out_dir, name + ".mp4")
    crf = str(video.get("crf", 21))
    cmd = ["ffmpeg", "-y", *inputs, "-filter_complex", filt, "-map", "0:v", "-map", "[out]", "-c:v", "libx264", "-preset", "medium", "-crf", crf,
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-t", "%.2f" % secs, mp4]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0: raise RuntimeError("ffmpeg failed:\n" + r.stderr[-2500:])
    limit = video.get("max_mb")
    if limit and os.path.getsize(mp4) > limit * 1e6:          # re-encode at the bitrate that fits the size limit
        kbps = int(limit * 8e3 / secs * 0.92) - 160; cmd[cmd.index("-crf"):cmd.index("-crf") + 2] = ["-b:v", f"{kbps}k"]
        subprocess.run(cmd, capture_output=True, text=True)
    shutil.copy(os.path.join(wd, "captions.srt"), os.path.join(out_dir, name + ".srt"))
    if credit: open(os.path.join(out_dir, name + "_MUSIC_CREDIT.txt"), "w").write(credit + "\n")
    return mp4

# ======================================================================================================== main
def make(vpath, A):
    video = json.load(open(vpath)); vid = video["id"]; wd = os.path.join(A.work, vid + ("_preview" if A.mode == "preview" else "")); os.makedirs(wd, exist_ok=True)
    A_glob["assets"] = A.assets; out_dir = os.path.join(os.path.dirname(A.work.rstrip("/")), "output")
    try:
        errs = validate.check(video)
        if errs: raise ValueError("JSON problems:\n- " + "\n- ".join(errs))
        state(A.work, vid, "1 check", "OK")
        timing, total = silent_timing(video, wd) if A.no_tts else tts(video, wd); state(A.work, vid, "2 narration", "OK", f"{total:.1f} s")
        shots_s = sum(float(s["secs"]) for s in video["shots"])
        video["time_scale"] = max(0.6, min(1.8, total / shots_s)) if video.get("fit_to_voice", True) else 1.0
        if video.get("fit_to_voice", True) and not 0.6 <= total / shots_s <= 1.8:
            print(f"[produce] WARNING: narration {total:.1f} s vs shots {shots_s:.1f} s: adjust the shot seconds")
        vjson = os.path.join(wd, "video.json"); json.dump(video, open(vjson, "w"), indent=1)
        srt(timing, os.path.join(wd, "captions.srt")); state(A.work, vid, "3 timing", "OK", f"scale {video['time_scale']:.2f}")
        render_shots(video, vjson, wd, A); state(A.work, vid, "4 render", "OK")
        n = composite(video, wd, timing, A); state(A.work, vid, "5 overlay", "OK", f"{n} frames")
        mp4 = encode(video, wd, n, A, out_dir); state(A.work, vid, "7 video", "OK", mp4)
        print("[produce] DONE:", mp4); return True
    except Exception as e:
        state(A.work, vid, "error", "FAILED", "".join(traceback.format_exception_only(type(e), e)) + "\n" + traceback.format_exc()[-1500:])
        print("[produce] FAILED, see STATE.md:", e); return False

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--video"); ap.add_argument("--queue"); ap.add_argument("--work", required=True)
    ap.add_argument("--assets", required=True); ap.add_argument("--blender", default="blender"); ap.add_argument("--mode", default="preview")
    ap.add_argument("--samples"); ap.add_argument("--cpu", action="store_true"); ap.add_argument("--no-tts", dest="no_tts", action="store_true")
    A = ap.parse_args()
    todo = [A.video] if A.video else [os.path.join(os.path.dirname(A.queue), l.strip() + ".json") for l in open(A.queue) if l.strip() and not l.startswith("#")]
    for v in todo:
        if not make(v, A) and A.queue: print("[produce] moving on to the next video in the queue")

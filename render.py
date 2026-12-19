"""Dark mannequin + one-word captions + HUD diagrams, drawn with Pillow, voiced by Piper."""
import math, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 720, 1280, 30
VOICE = "en_US-ryan-high"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
RED, WHITE, GREY = (230, 57, 70), (235, 235, 240), (165, 165, 172)
F = lambda p, s: ImageFont.truetype(p, s)
FM, FS = F(MONO, 24), F(MONO, 19)

def background():
    y, x = np.mgrid[0:H, 0:W]
    cone = np.clip(1 - abs(x - W / 2) / (W * 0.34 + y * 0.2), 0, 1) * np.clip(1.1 - y / (H * 0.8), 0.1, 1)
    b = 7 + 26 * cone ** 2
    img = Image.fromarray(np.stack([b, b, b + 6], -1).clip(0, 255).astype("uint8"))
    ImageDraw.Draw(img).ellipse((W * .1, H * .56, W * .9, H * .63), fill=(22, 22, 30))
    return img

def figure(d, cx, top, h, col=GREY):
    r = h * .07
    d.ellipse((cx - r, top, cx + r, top + 2 * r), fill=col)
    ny = top + 2 * r + 5; sh = h * .13
    d.polygon([(cx - sh, ny), (cx + sh, ny), (cx + sh * .7, ny + h * .38), (cx - sh * .7, ny + h * .38)], fill=col)
    for s in (-1, 1):
        d.line((cx + s * sh, ny + 6, cx + s * sh * 1.3, ny + h * .34), fill=col, width=int(h * .03))
        d.line((cx + s * sh * .35, ny + h * .38, cx + s * sh * .4, top + h), fill=col, width=int(h * .036))

def ease(p): return 1 - (1 - min(max(p, 0), 1)) ** 3
def center(d, xy, text, font, fill=WHITE): d.text(xy, text, font=font, fill=fill, anchor="mm")

def tag(d, text, y=250):
    if not text: return
    center(d, (W / 2, y), text.upper()[:34], FM)
    w = d.textlength(text.upper()[:34], font=FM)
    d.line((W / 2 - w / 2, y + 20, W / 2 - w / 2 + w * .5, y + 20), fill=RED, width=3)

def icon(d, kind, cx, cy, T):
    pulse = (T * 1.2) % 1
    for k in range(2):
        q = (pulse + k * .5) % 1
        d.ellipse((cx - 30 - 60 * q, cy - 30 - 60 * q, cx + 30 + 60 * q, cy + 30 + 60 * q),
                  outline=tuple(int(c * (1 - q)) for c in WHITE), width=2)
    d.ellipse((cx - 24, cy - 24, cx + 24, cy + 24), outline=WHITE, width=3, fill=(14, 14, 20))
    if kind == "eye":
        d.ellipse((cx - 14, cy - 8, cx + 14, cy + 8), outline=WHITE, width=3); d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=WHITE)
    elif kind == "pause":
        d.rectangle((cx - 9, cy - 11, cx - 3, cy + 11), fill=WHITE); d.rectangle((cx + 3, cy - 11, cx + 9, cy + 11), fill=WHITE)
    else:
        d.text((cx, cy), "♥", font=F(BOLD, 30), fill=WHITE, anchor="mm")

def v_figures(d, sc, p, T, n):
    xs = [W / 2] if n == 1 else [W / 2 - 120, W / 2 + 120]
    for x in xs: figure(d, x, 520, 330)
    tag(d, sc.get("tag"))
    if sc.get("icon") in ("heart", "eye", "pause"):
        icon(d, sc["icon"], xs[0], 620, T)

def v_bars(d, sc, p, T):
    tag(d, sc.get("tag"), 300)
    for i, (label, val, status) in enumerate((sc.get("bars") or [["SIGNAL", .7, "RISING"]])[:3]):
        y = 430 + i * 120
        d.text((110, y - 34), label.upper()[:16], font=FS, fill=GREY)
        d.text((W - 110, y - 34), status.upper()[:12], font=FS, fill=RED if i == 0 else WHITE, anchor="ra")
        d.line((110, y, W - 110, y), fill=(60, 60, 70), width=3)
        x = 110 + (W - 220) * float(val) * ease(p * 1.5)
        d.line((110, y, x, y), fill=WHITE, width=4)
        d.ellipse((x - 11, y - 11, x + 11, y + 11), outline=RED if i == 0 else WHITE, width=3, fill=(14, 14, 20))
    figure(d, W / 2, 740, 200, (95, 95, 102))

def v_network(d, sc, p, T):
    rnd = random.Random(sc["text"]); cx, cy = W / 2, 470
    d.ellipse((cx - 130, cy - 130, cx + 130, cy + 130), outline=(110, 110, 120), width=2)
    pts = [(cx + rnd.uniform(-90, 90), cy + rnd.uniform(-90, 90)) for _ in range(9)]
    k = max(2, int(len(pts) * ease(p * 1.4)))
    for a, b in zip(pts[:k], pts[1:k]): d.line((*a, *b), fill=WHITE, width=2)
    for x, y in pts[:k]: d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=WHITE)
    center(d, (cx, cy + 165), (sc.get("tag") or "MAPPING").upper()[:30], FS, RED if p > .8 else GREY)
    figure(d, W / 2, 740, 200)

def v_brain(d, sc, p, T):
    rnd = random.Random(7); cx, cy = W / 2, 470
    d.ellipse((cx - 210, cy - 140, cx + 210, cy + 120), fill=(150, 150, 158))
    for _ in range(46):
        x, y = cx + rnd.uniform(-170, 170), cy + rnd.uniform(-100, 85)
        if ((x - cx) / 200) ** 2 + ((y - cy + 10) / 125) ** 2 < 1:
            d.arc((x - 20, y - 12, x + 20, y + 12), rnd.randint(0, 180), rnd.randint(200, 360), fill=(70, 70, 80), width=3)
    for i, (dx, dy) in enumerate([(-90, -40), (10, -70), (70, -20)][:max(1, int(3 * ease(p * 1.6)))]):
        d.ellipse((cx + dx - 9, cy + dy - 9, cx + dx + 9, cy + dy + 9), fill=RED)
    d.line((cx - 230, cy - 20, cx + 230, cy - 20), fill=WHITE, width=1)
    center(d, (cx, 250), (sc.get("tag") or "PREFRONTAL CORTEX").upper()[:30], FM)
    figure(d, W / 2, 740, 200)

def v_chat(d, sc, p, T):
    tag(d, sc.get("tag"), 300)
    txt = (sc.get("chat") or sc["text"])[:40]
    d.rounded_rectangle((90, 430, W - 90, 530), 18, outline=WHITE, width=3)
    shown = txt[:int(len(txt) * min(1, p * 1.6))] + ("|" if int(T * 2) % 2 == 0 else "")
    d.text((120, 480), shown, font=FM, fill=WHITE, anchor="lm")
    figure(d, W / 2, 640, 270)

def draw_visual(d, sc, p, T):
    v = sc.get("visual", "figures")
    if v == "bars": v_bars(d, sc, p, T)
    elif v == "network": v_network(d, sc, p, T)
    elif v == "brain": v_brain(d, sc, p, T)
    elif v == "chat": v_chat(d, sc, p, T)
    elif v == "one": v_figures(d, sc, p, T, 1)
    else: v_figures(d, sc, p, T, 2)

def caption(d, word):
    w = word.upper().strip(".,!?;:\"'")
    size = 92
    while d.textlength(w, font=F(BOLD, size)) > W - 80 and size > 30: size -= 4
    d.text((W / 2, 990), w, font=F(BOLD, size), fill=WHITE, anchor="mm")

def render(scenes, out="build/final.mp4"):
    import os
    os.makedirs("build", exist_ok=True)
    subprocess.run([sys.executable, "-m", "piper.download_voices", VOICE], check=True)
    pad, timeline, t0, chunks, rate = .35, [], 0.0, [], None
    for i, sc in enumerate(scenes):
        wav = f"build/{i}.wav"
        subprocess.run([sys.executable, "-m", "piper", "-m", VOICE, "-f", wav], input=sc["text"], text=True, check=True)
        with wave.open(wav) as w:
            rate = w.getframerate(); dur = w.getnframes() / rate; chunks.append(w.readframes(w.getnframes()))
        words = sc["text"].split(); weights = [len(x) + 2 for x in words]; tot = sum(weights); acc = 0; ws = []
        for x, wt in zip(words, weights):
            ws.append((t0 + dur * acc / tot, t0 + dur * (acc + wt) / tot, x)); acc += wt
        timeline.append((t0, t0 + dur + pad, ws)); t0 += dur + pad
        chunks.append(b"\0\0" * int(rate * pad))
    with wave.open("build/audio.wav", "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(b"".join(chunks))
    bg = background()
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "build/audio.wav", "-c:v", "libx264",
        "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "-shortest", out],
        stdin=subprocess.PIPE)
    for n in range(int(t0 * FPS)):
        T = n / FPS
        i = next((k for k, (a, b, _) in enumerate(timeline) if a <= T < b), len(scenes) - 1)
        a, b, ws = timeline[i]
        img = bg.copy(); d = ImageDraw.Draw(img)
        draw_visual(d, scenes[i], (T - a) / (b - a), T)
        word = next((x for s, e, x in ws if s <= T < e), None)
        if word: caption(d, word)
        ff.stdin.write(img.tobytes())
    ff.stdin.close(); ff.wait()
    return out

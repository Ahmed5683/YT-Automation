"""Stick figure rig, camera, captions, synthesized effects and MP4 writer (low-memory)."""
import math, random, subprocess, wave, os, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---- Low-memory render settings ----
W, H, FPS, SS = 720, 1280, 15, 1

INK = (25, 25, 28)
RED = (214, 55, 48)
PAPER = (250, 247, 238)
BLUE = (52, 110, 200)


def clamp(x, a=0, b=1):
    return max(a, min(b, x))


def seg(t, a, b):
    u = clamp((t - a) / (b - a))
    return u * u * (3 - 2 * u)


def pop(t, a, d=.35):
    u = clamp((t - a) / d)
    return 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2 if u > 0 else 0


def lerp(a, b, u):
    return a + (b - a) * u


def lp(p, q, u):
    return (lerp(p[0], q[0], u), lerp(p[1], q[1], u))


class Cam:
    def __init__(s, x=540, y=960, z=1, shake=0, t=0):
        s.z = z
        s.x = x + shake * math.sin(t * 91)
        s.y = y + shake * math.cos(t * 77)

    def p(s, pt):
        return (((pt[0] - s.x) * s.z + W / 2) * SS,
                ((pt[1] - s.y) * s.z + H / 2) * SS)


BOIL = [0]


def boil(t):
    BOIL[0] = int(t * 8)


def rough(pts, amp=3.2, step=28):
    out = []
    n = 0
    ph = BOIL[0] % 3
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        k = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(k):
            u = i / k
            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            out.append((x + amp * math.sin(n * 2.3 + ph * 2.1),
                        y + amp * math.cos(n * 1.7 + ph * 4.3)))
            n += 1
    out.append(pts[-1])
    return out


def stroke(d, cam, pts, w, c):
    q = [cam.p(p) for p in pts]
    wd = max(1, int(w * cam.z * SS))
    d.line(q, fill=c, width=wd, joint='curve')
    r = wd / 2
    for x, y in (q[0], q[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=c)


def line(d, cam, pts, w=16, c=INK):
    stroke(d, cam, rough(pts, 3.2 if w >= 12 else 1.0), w * .85, c)
    if w >= 12:
        stroke(d, cam, rough([(x + 3, y - 2) for x, y in pts], 4.5, 40), w * .22, c)


def circle(d, cam, c, r, fill=None, outline=INK, w=14):
    if r <= 0:
        return
    ring = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a))
            for a in np.linspace(-1.6, -1.6 + 2 * math.pi, 30)]
    if r < 30 or outline is None:
        x, y = cam.p(c)
        q = r * cam.z * SS
        d.ellipse((x - q, y - q, x + q, y + q), fill=fill, outline=outline,
                  width=max(1, int(w * cam.z * SS)) if outline else 0)
        return
    if fill:
        d.polygon([cam.p(p) for p in rough(ring, 2.5)], fill=fill)
    line(d, cam, ring, w, outline)


def joint(a, b, l, bend):
    dx, dy = b[0] - a[0], b[1] - a[1]
    dist = math.hypot(dx, dy) or 1
    k = min(1, 2 * l / dist)
    b = (a[0] + dx * k, a[1] + dy * k)
    h = math.sqrt(max(0, l * l - (min(dist, 2 * l) / 2) ** 2))
    m = ((a[0] + b[0]) / 2 - dy / dist * h * bend,
         (a[1] + b[1]) / 2 + dx / dist * h * bend)
    return [a, m, b]


def figure(d, cam, x, ground, face='flat', look=1, lean=0, walk=None, hands=None, t=0, jump=0, droop=0, color=INK):
    bob = abs(math.sin(walk)) * 14 if walk is not None else math.sin(t * 3.2) * 4
    hip = (x, ground - 239 - bob * .4 - jump)
    neck = (x + lean, hip[1] - 200 + droop * .4)
    head = (neck[0] + lean * .3 + droop * .5 * look, neck[1] - 105 + droop)
    for i, side in enumerate((-1, 1)):
        if walk is not None:
            ph = walk + i * math.pi
            foot = (x + math.sin(ph) * 95 * look, ground - max(0, math.cos(ph)) * 55 - jump)
        else:
            foot = (x + side * 70, ground - jump)
        line(d, cam, joint(hip, foot, 122, -look), 18, color)
    line(d, cam, [hip, neck], 20, color)
    for i, side in enumerate((-1, 1)):
        if hands:
            h = (neck[0] + hands[i][0], neck[1] + hands[i][1])
        else:
            sw = math.sin((walk or 0) + (1 - i) * math.pi) * 70 * look if walk is not None else 0
            h = (neck[0] + side * 90 + sw, neck[1] + 170 + math.sin(t * 3.2) * 5)
        sh = (neck[0], neck[1] + 25)
        line(d, cam, joint(sh, h, 105, side if hands else -side), 16, color)
    circle(d, cam, head, 100, fill=PAPER, outline=color, w=18)
    hx, hy = head[0] + look * 18, head[1]
    blink = (t % 2.7) < .1
    for side in (-1, 1):
        e = (hx + side * 34, hy - 14)
        if face == 'shock':
            circle(d, cam, e, 17, fill=(255, 255, 255), w=7)
            circle(d, cam, e, 6, fill=INK, outline=None)
        elif blink or face == 'closed':
            line(d, cam, [(e[0] - 13, e[1]), (e[0] + 13, e[1])], 8)
        else:
            circle(d, cam, e, 11, fill=INK, outline=None)
        if face in ('sad', 'shock'):
            line(d, cam, [(e[0] - side * 20, e[1] - 40), (e[0] + side * 20, e[1] - 24)], 8)
    my = hy + 42
    if face == 'happy':
        pts = [(hx + math.cos(a) * 38, my - 12 + math.sin(a) * 28) for a in np.linspace(.3, 2.84, 14)]
    elif face in ('sad', 'closed'):
        pts = [(hx + math.cos(a) * 32, my + 22 + math.sin(a) * 22) for a in np.linspace(3.5, 5.92, 14)]
    else:
        pts = [(hx - 26, my), (hx + 26, my)]
    if face == 'shock':
        circle(d, cam, (hx, my + 6), 18, fill=INK, outline=None)
    else:
        line(d, cam, pts, 9)
    return head, neck


def heart(d, cam, c, r, color=RED, split=0):
    if r <= 0:
        return
    pts = [(c[0] + r * math.sin(a) ** 3,
            c[1] - r * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16)
           for a in np.linspace(0, 2 * math.pi, 60)]
    for side, half in ((-1, pts[30:]), (1, pts[:31])):
        d.polygon([cam.p((x + side * split, y + split * .8)) for x, y in half], fill=color)


def font(size):
    here = os.path.dirname(os.path.abspath(__file__))
    for f in (os.path.join(here, '..', 'assets', 'patrickhand.ttf'),
              os.path.join(here, 'patrickhand.ttf'),
              '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size=size)


def caption(im, text, age, y=1560, color=INK):
    k = pop(age, 0, .25)
    if k <= 0:
        return
    y = int(y * H / 1920)
    f = font(max(10, int(88 * k * H / 1920)))
    d = ImageDraw.Draw(im)
    d.text((W / 2, y), text, font=f, anchor='mm', fill=color,
           stroke_width=10, stroke_fill=(255, 255, 255))


R = 44100


def sfx(kind):
    rng = np.random.default_rng(1)
    def tt(s):
        return np.arange(int(R * s)) / R
    if kind == 'step':
        t = tt(.09); return np.sin(2 * np.pi * 110 * t) * np.exp(-t * 45) * .25
    if kind == 'pop':
        t = tt(.14); return np.sin(2 * np.pi * (350 + 2600 * t) * t) * np.exp(-t * 25) * .35
    if kind == 'whoosh':
        t = tt(.45)
        n = np.convolve(rng.uniform(-1, 1, len(t)), np.ones(12) / 12, 'same')
        return n * np.sin(np.pi * t / .45) ** 2 * .7
    if kind == 'slam':
        t = tt(.8)
        return (np.sin(2 * np.pi * 55 * t) * np.exp(-t * 6) +
                rng.uniform(-1, 1, len(t)) * np.exp(-t * 18) * .6) * .8
    if kind == 'sad':
        t = tt(1.2)
        return (np.sin(2 * np.pi * (330 - 60 * t) * t) +
                .5 * np.sin(2 * np.pi * (262 - 45 * t) * t)) * np.sin(np.pi * t / 1.2) * .12
    raise ValueError(kind)


def render(out, seconds, draw, sounds, voices=()):
    tmp = tempfile.mkdtemp()
    v = f'{tmp}/v.mp4'
    a = f'{tmp}/a.wav'

    ffmpeg_v = [
        'ffmpeg', '-v', 'quiet', '-nostats',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24',
        '-s', f'{W}x{H}', '-r', str(FPS),
        '-i', '-',
        '-threads', '1',
        '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '30',
        '-pix_fmt', 'yuv420p',
        v,
    ]
    p = subprocess.Popen(ffmpeg_v, stdin=subprocess.PIPE,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    n_frames = int(seconds * FPS)
    for fi in range(n_frames):
        t = fi / FPS
        img = draw(t)
        if img.size != (W, H):
            img = img.resize((W, H), Image.Resampling.BILINEAR)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        p.stdin.write(img.tobytes())
        img.close()
        if fi % 30 == 0:
            print(f"frame {fi}/{n_frames}", flush=True)

    p.stdin.close()
    assert p.wait() == 0

    mix = np.zeros(int(seconds * R))
    for at, k in sounds:
        s = sfx(k)
        i = int(at * R)
        n = min(len(s), len(mix) - i)
        mix[i:i + n] += s[:n]
    for at, path in voices:
        w = wave.open(path)
        r = w.getframerate()
        s = np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768
        w.close()
        s = np.interp(np.arange(int(len(s) * R / r)) * r / R,
                      np.arange(len(s)), s)
        s *= .9 / max(.01, np.abs(s).max())
        i = int(at * R)
        n = min(len(s), len(mix) - i)
        mix[i:i + n] += s[:n]

    w = wave.open(a, 'wb')
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(R)
    w.writeframes((np.clip(mix, -.98, .98) * 32767).astype('<i2').tobytes())
    w.close()
    del mix

    subprocess.run([
        'ffmpeg', '-v', 'quiet', '-nostats', '-y',
        '-i', v, '-i', a,
        '-c:v', 'copy', '-c:a', 'aac', '-b:a', '96k',
        '-threads', '1', '-movflags', '+faststart', out,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    print(f"Render done: {out}", flush=True)
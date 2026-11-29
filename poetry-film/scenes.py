from functools import cache

import cv2
import numpy as np

W, H, FPS = 1440, 1080, 24
HW, HH = W // 2, H // 2
DURATIONS = (8, 6, 8, 7, 6, 10, 6, 7, 6, 8, 6, 12)
cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
Y = YY[:, :1]
X = XX[:1, :]
RANDOM = np.random.RandomState


def clamp(value, low=0.0, high=1.0):
    return np.clip(value, low, high)


def ease(start, end, t):
    u = min(max((t - start) / (end - start), 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def color(rgb):
    return np.array(rgb, np.float32)


def vgrad(top, bottom):
    weight = (Y / H)[..., None]
    gradient = color(top) * (1 - weight) + color(bottom) * weight
    return np.broadcast_to(gradient, (H, W, 3))


def noise(h, w, cell, seed):
    samples = RANDOM(seed).rand(max(2, h // cell), max(2, w // cell)).astype(np.float32)
    return cv2.resize(samples, (w, h), interpolation=cv2.INTER_CUBIC) - 0.5


def fbm(h, w, seed, cells=(256, 96, 32, 12, 4, 2), amps=(1, .7, .5, .35, .3, .2)):
    return sum(amp * noise(h, w, cell, seed + i) for i, (cell, amp) in enumerate(zip(cells, amps)))


VIGNETTE = (1 - .38 * clamp(((X - W / 2) / (W * .72)) ** 2
                          + ((Y - H / 2) / (H * .72)) ** 2))[..., None]


def concrete(seed, size=1024):
    n = fbm(size, size, seed)
    rng = RANDOM(seed + 50)
    pits = np.zeros((size, size), np.float32)
    for _ in range(2600):
        point = int(rng.randint(size)), int(rng.randint(size))
        radius = int(rng.choice([1, 1, 1, 2, 2, 3]))
        cv2.circle(pits, point, radius, float(rng.uniform(.3, 1)), -1, cv2.LINE_AA)
    pits = cv2.GaussianBlur(pits, (0, 0), .7)
    return (n * 38 - pits * 34 + RANDOM(seed + 9).randn(size, size) * 3).astype(np.float32)


CON = concrete(3)
CON_SCREEN = cv2.resize(CON, (W, H))


class Matter:
    def __init__(self, n=170, m=1300, seed=1):
        rng = RANDOM(seed)
        self.n, self.m = n, m
        self.u = np.linspace(0, 1, m, dtype=np.float32)[None, :]
        self.o = rng.randn(n, 1).astype(np.float32)
        self.p = (rng.randn(n, 3) * .9).astype(np.float32)
        self.b = (rng.uniform(.25, 1, (n, 1)) ** 2).astype(np.float32)

    def wob(self, t, speed=1.0):
        u, p = self.u, self.p
        a = np.sin(u * 7.0 + t * .9 * speed + p[:, 0:1])
        b = np.sin(u * 15.0 - t * 1.3 * speed + p[:, 1:2] * 1.7)
        c = np.sin(u * 31.0 + t * .7 * speed + p[:, 2:3] * 2.3)
        return a + .5 * b + .22 * c

    def splat(self, x, y, weight):
        x, y = (x * .5).ravel(), (y * .5).ravel()
        weight = np.broadcast_to(weight, (self.n, self.m)).ravel()
        x0, y0 = np.floor(x).astype(np.intp), np.floor(y).astype(np.intp)
        keep = (x0 >= 0) & (x0 < HW - 1) & (y0 >= 0) & (y0 < HH - 1)
        x, y, weight, x0, y0 = x[keep], y[keep], weight[keep], x0[keep], y0[keep]
        fx, fy = x - x0, y - y0
        i, size = y0 * HW + x0, HW * HH
        density = np.bincount(i, weight * (1 - fx) * (1 - fy), minlength=size)
        density += np.bincount(i + 1, weight * fx * (1 - fy), minlength=size)
        density += np.bincount(i + HW, weight * (1 - fx) * fy, minlength=size)
        density += np.bincount(i + HW + 1, weight * fx * fy, minlength=size)
        return density.reshape(HH, HW).astype(np.float32)


def paint(bg, density, rgb, strength=1.0, blur=.8, glow=.5, opacity=1.0):
    core = cv2.GaussianBlur(density, (0, 0), blur)
    halo = cv2.resize(density, (HW // 4, HH // 4), interpolation=cv2.INTER_AREA)
    halo = cv2.resize(cv2.GaussianBlur(halo, (0, 0), 4), (HW, HH))
    alpha = 1 - np.exp(-strength * (core + halo * glow * 2.2))
    alpha = cv2.resize(alpha, (W, H))[..., None] * opacity
    return bg + (color(rgb) - bg) * alpha


M = Matter()
M2 = Matter(110, 1500, 7)


def build_city():
    rng = RANDOM(11)
    img = np.full((H, W), 34, np.float32)
    x = -40
    while x < W:
        tower_width = int(rng.randint(205, 330))
        base = rng.uniform(62, 104)
        cv2.rectangle(img, (x, 0), (x + tower_width, H), float(base), -1)
        columns = int(rng.randint(4, 7))
        cw = (tower_width - 24) / columns
        ch, offset = int(rng.randint(46, 62)), int(rng.randint(0, 40))
        for j in range(-1, H // ch + 2):
            y = j * ch + offset
            cv2.rectangle(img, (x, y - 5), (x + tower_width, y - 2), float(base + 17), -1)
            for i in range(columns):
                a, b = int(x + 12 + i * cw + 4), int(x + 12 + (i + 1) * cw - 4)
                tone = rng.uniform(22, 50) if rng.rand() > .07 else rng.uniform(105, 140)
                cv2.rectangle(img, (a, y + 8), (b, y + ch - 14), float(tone), -1)
                cv2.line(img, (a, y + ch - 13), (b, y + ch - 13), float(base + 25), 2)
                mid = (a + b) // 2
                cv2.line(img, (mid, y + 8), (mid, y + ch - 14), float(tone + 16), 1)
        cv2.rectangle(img, (x, 0), (x + 7, H), float(base - 30), -1)
        x += tower_width + int(rng.randint(8, 22))
    img = (img + CON_SCREEN * .35) * (1.12 - .45 * Y / H)
    img = cv2.GaussianBlur(img, (0, 0), .7)
    return np.stack([img * .97, img, img * 1.03], axis=-1)


CITY = build_city()
CITY_BLUR = cv2.GaussianBlur(CITY, (0, 0), 24) * .62 + 14


def matchboxes(t):
    shadow = 1 - .16 * np.exp(-((X + Y * .35 - (-500 + t * 260)) / 420) ** 2)
    frame = CITY * shadow[..., None]
    growth = ease(3.5, 7.5, t)
    if growth > 0:
        u = M.u
        x = 720 + 90 * np.sin(u * 5 + t * .35) + M.o * (4 + 26 * u)
        x += M.wob(t, .5) * (8 + 22 * u)
        y = 1130 - u * (250 + 650 * growth) + M.o * 5 + M.wob(t + 3, .4) * 10
        density = M.splat(x, y, M.b * clamp((1 - u) * 3) * .16)
        frame = paint(frame, density, (196, 198, 197), 1, 1.2, .5, growth * .85)
    return frame


def column(width, warm):
    profile = np.interp(Y[:, 0], [0, 260, 560, 820, 1080], [300, 215, 190, 235, 430])
    profile = profile.astype(np.float32) * width
    d = (X - W / 2) / profile[:, None]
    inside = clamp((1 - np.abs(d)) * 14)
    shade = np.sqrt(clamp(1 - d * d))
    light = clamp(.62 + .5 * shade - .22 * d - .28 * Y / H)
    skin = color((92, 92, 95)) * (1 - warm) + color((150, 121, 108)) * warm
    bg = vgrad((38, 40, 43), (19, 20, 22)) + warm * color((14, 6, 1))
    body = skin * light[..., None] + CON_SCREEN[..., None] * .12
    inside = cv2.GaussianBlur(inside, (0, 0), 14)[..., None]
    return bg * (1 - inside) + body * inside, profile


def coils(frame, profile, t, radius, lift, loose, rgb, opacity):
    u = M.u
    theta = u * 2 * np.pi * 3.7 + t * .55 + M.o * .34 + M.wob(t, .5) * (.16 + .25 * loose)
    y = 150 + u * 760 + np.roll(M.o, 17, 0) * (19 + 30 * loose * u)
    y += M.wob(t + 2, .6) * (15 + 30 * loose) + 26 * np.sin(u * 17 + t * .3)
    y -= lift * (.4 + u * .2)
    base = np.interp(y, np.arange(H), profile).astype(np.float32)
    x = W / 2 + (base * radius + M.o * (17 + 25 * loose)
                 + M.wob(t, .8) * (13 + 45 * loose)) * np.cos(theta)
    y += 34 * np.sin(theta)
    front = clamp(np.sin(theta) * 2.5 + .6)
    ends = clamp(u * 8) * clamp((1 - u) * 8)
    weight = M.b * (.015 + front * .17) * ends
    shadow = M.splat(x + 22, y + 30, weight)
    shadow = cv2.resize(1 - np.exp(-cv2.GaussianBlur(shadow, (0, 0), 7)), (W, H))
    frame *= 1 - .5 * shadow[..., None] * opacity
    return paint(frame, M.splat(x, y, weight), rgb, 1.25, .7, .25, opacity)


def tightening(t):
    k = ease(0, 6, t)
    breath = np.sin(2 * np.pi * (t * .38 + t * t * .022))
    frame, profile = column(1 - .07 * k + .012 * breath * (1 - k * .5), 0)
    return coils(frame, profile, t, 1.55 - .52 * k, 0, 0, (198, 201, 202), ease(0, 1.5, t) * .95)


def loosening(t):
    k = ease(0, 6.5, t)
    frame, profile = column(.93 + .08 * k, ease(.3, 4.5, t))
    return coils(frame, profile, t + 20, 1.03 + .5 * k, 330 * ease(1.5, 7, t),
                 k, (226, 214, 203), .95)


def iris_texture():
    width, radius = 1440, 360

    def angular_noise(ct, cr, seed):
        samples = RANDOM(seed).rand(radius // cr + 2, width // ct).astype(np.float32)
        samples = np.concatenate([samples, samples[:, :4]], axis=1)
        return cv2.resize(samples, (width + 4 * ct, radius),
                          interpolation=cv2.INTER_CUBIC)[:, :width] - .5

    texture = (angular_noise(3, 60, 1) * .75 + angular_noise(10, 90, 2) * .8
               + angular_noise(30, 40, 3) * .6 + angular_noise(6, 12, 4) * .3)
    r = np.linspace(0, 1, radius, dtype=np.float32)[:, None]
    texture = 68 + texture * 40 + 30 * np.exp(-((r - .36) / .1) ** 2) - 40 * clamp((r - .8) / .2)
    return cv2.GaussianBlur(texture, (0, 0), 1.3)


IRIS = iris_texture()
SKIN = color((72, 64, 63)) + CON_SCREEN[..., None] * .22


def eye(t, cx, cy, lid, tint, flow=0.0, reflection=0.0, sky=0.0, pupil=150.0, low=520.0):
    radius = 500.0
    dx, dy = X - cx, Y - cy
    r, theta = np.sqrt(dx * dx + dy * dy), np.arctan2(dy, dx)
    irregularity = 7 * np.sin(theta * 23) + 4 * np.sin(theta * 57 + 2)
    v = (r - pupil) / (radius - pupil)
    mx = (theta / (2 * np.pi) + .5) * 1439 + 6 * np.sin(r * .02 + t * .2)
    my = clamp(v + irregularity * .0016 * (1 - v)) * 359 + flow * 60
    iris = cv2.remap(
        IRIS, mx.astype(np.float32, copy=False), my.astype(np.float32, copy=False),
        cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT,
    )
    frame = iris[..., None] * color(tint)
    pm = clamp((r - pupil - irregularity) / 26)[..., None]
    frame = color((9, 10, 12)) * (1 - pm) + frame * pm
    om = clamp((r - radius + 30) / 60)[..., None]
    sclera = clamp(118 - .1 * r, 22, 70)[..., None] * color((.98, .98, 1))
    frame = frame * (1 - om) + sclera * om
    if reflection > 0:
        windows = np.zeros((H, W), np.float32)
        for i in range(6):
            for j in range(5):
                px = cx - 215 + i * 47 + j * 3
                py = cy - 250 + j * 43 + (i - 2.5) ** 2 * 3
                cv2.rectangle(windows, (int(px), int(py)), (int(px + 31), int(py + 27)),
                              float(.5 + .08 * ((i * j) % 3)), -1)
        windows = cv2.GaussianBlur(windows, (0, 0), 3.5)[..., None]
        frame += (color((175, 182, 186)) - frame) * windows * reflection
    if sky > 0:
        g = np.exp(-2 * (((dx + 110) / 200) ** 2 + ((dy + 170) / 130) ** 2))[..., None]
        frame += (color((178, 205, 224)) - frame) * g * sky * .85
    highlight = np.exp(-((dx - 170) ** 2 + (dy + 130) ** 2) / 224 ** 2)[..., None]
    frame += (color((225, 230, 232)) - frame) * highlight * .55
    q = ((X - W / 2) / 900) ** 2
    top, bottom = cy - 640 + lid * 560 + q * 430, cy + low - q * 360
    up = clamp((top - Y) / 46 + .5)[..., None]
    down = clamp((Y - bottom) / 60 + .5)[..., None]
    frame *= 1 - .6 * clamp(1 - (Y - top) / 230)[..., None]
    crease = 1 - .35 * np.exp(-((Y - top + 120) / 28) ** 2) - .5 * np.exp(-((Y - top + 8) / 16) ** 2)
    frame = frame * (1 - up) + SKIN * crease[..., None] * clamp(.55 + (Y - top + 400) / 900)[..., None] * up
    frame = frame * (1 - down) + SKIN * .8 * down
    return cv2.GaussianBlur(frame, (0, 0), 1.1)


def closed_eye(t):
    lid = .80 + .06 * np.sin(t * .75) + .05 * ease(5, 8, t)
    return eye(t, 720, 560, lid, (.9, .93, .96), pupil=150 + 7 * np.sin(t * 1.1), low=345)


def looking_up(t):
    k = ease(2.2, 5.6, t)
    return eye(t, 720, 570 - 120 * k, .55 - .35 * k, (.9, .93, .96),
               reflection=.55 * (1 - ease(3.8, 6, t)), sky=ease(3.6, 6, t),
               pupil=148 - 35 * k, low=345 + 175 * k)


DISTORTION = cv2.resize(RANDOM(31).rand(1, 36).astype(np.float32), (W, 1),
                        interpolation=cv2.INTER_CUBIC)


def melting_eye(t):
    k = ease(.4, 5.8, t)
    frame = eye(t, 720, 455 + 25 * k, .22 + .12 * k, (.9 + .05 * k, .94, .98),
                sky=1 - .35 * k, pupil=116 + 20 * k)
    if k > 0:
        amount = (30 + 330 * clamp(DISTORTION - .15) ** 1.5) * k
        my = Y - amount * clamp((Y - 230) / 600)
        mx = X + 9 * k * np.sin(Y * .013 + t * 1.3)
        frame = cv2.remap(frame, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        small = cv2.resize(frame, (HW // 2, HH // 2), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), .3 + 6 * k)
        frame += (cv2.resize(small, (W, H)) - frame) * ease(0, .5, k)
    return frame


def grey_head(t):
    k, u = ease(0, 4.2, t), M.u
    hx, hy = 800 + 230 * np.sin(t * .72 + .4), 1180 - 690 * k + 45 * np.sin(t * 1.25)
    bx, by = 470, 1220
    px = bx + (hx - bx) * u + 250 * np.sin(u * np.pi * 1.7 + t * .8) * (1 - u * .35) * np.sin(u * np.pi)
    py = by + (hy - by) * u + 60 * np.sin(u * 8 - t) * np.sin(u * np.pi)
    width = 26 + 30 * np.sin(u * np.pi) + 62 * np.exp(-((u - .93) / .065) ** 2)
    width *= np.sqrt(clamp((1 - u) * 16, .16, 1))
    x = px + M.o * width * .55 + M.wob(t, .9) * width * .28
    y = py + np.roll(M.o, 31, 0) * width * .4 + M.wob(t + 5, .8) * width * .22
    density = M.splat(x, y, M.b * (.07 + .09 * np.exp(-((u - .92) / .09) ** 2)))
    return paint(CITY_BLUR, density, (201, 201, 198), 1.1, 1 + 2.2 * (1 - ease(1.5, 3.5, t)), .5, .93)


@cache
def build_blue_sky():
    g = (Y / H)[..., None]
    top, middle, base = color((132, 170, 203)), color((169, 196, 214)), color((206, 219, 225))
    sky = np.where(g < .55, top + (middle - top) * g / .55, middle + (base - middle) * (g - .55) / .45)
    return sky + fbm(H, W, 61, (512, 256), (1, .5))[..., None] * 3


def blue_sky(t):
    return build_blue_sky()


def rising(t):
    k = ease(0, 6, t)
    frame = vgrad((40 + 95 * k, 43 + 98 * k, 47 + 100 * k), (20 + 60 * k, 21 + 62 * k, 24 + 63 * k))
    phase = t * 1.2 + t ** 3 * .055
    for matter, center, shift, opacity in ((M2, 520, 0, .55), (M, 760, 4, .9), (M2, 980, 9, .5)):
        u = matter.u
        x = center + 150 * np.sin(u * 4.2 + phase * .5 + shift) * (.3 + u)
        x = x + matter.o * (14 + 75 * (1 - u)) + matter.wob(phase + shift) * (10 + 45 * u)
        y = 1250 - u * 1500 + matter.o[::-1] * 22 + matter.wob(phase * 2.2 + shift) * 14
        flicker = .6 + .4 * np.sin(u * 26 - phase * 7 + matter.p[:, 0:1])
        density = matter.splat(x, y, matter.b * flicker * .12)
        frame = paint(frame, density, (212, 212, 208), 1, 1, .5, opacity * ease(0, .8, t))
    return frame


@cache
def concrete_closeup(scale, warm, roughness):
    mx = (XX - W / 2) / scale * .8 + 512
    my = (YY - H / 2) / scale * .8 + 512
    texture = cv2.remap(CON, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    base = color((112, 113, 114)) * (1 - warm) + color((158, 127, 113)) * warm
    light = (1.14 - .42 * (X / W * .5 + Y / H * .5))[..., None]
    return (base + texture[..., None] * roughness) * light


def dissolving_eye(t):
    k, zoom = ease(2.5, 7.8, t), 1 + .35 * ease(0, 8, t)
    concrete_frame = concrete_closeup(2.6, .35, .35)
    if k == 1:
        return concrete_frame
    frame = eye(t, 720, 480, .2, (.92 - .02 * k, .94, .97),
                flow=t * t * .06, sky=.65 * (1 - ease(0, 4, t)), pupil=136 + 60 * k)
    transform = np.float32([[zoom, 0, 720 * (1 - zoom)], [0, zoom, 480 * (1 - zoom)]])
    frame = cv2.warpAffine(frame, transform, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if t > .5:
        u = M.u
        x = 720 + M.o * 190 + M.wob(t, .7) * 70 + 260 * np.sin(u * 3 + M.o * .4)
        y = 1200 - u * 1300 + M.wob(t + 1, .6) * 30
        weight = M.b * (.6 + .4 * np.sin(u * 18 - t * 5 + M.p[:, 0:1])) * .07
        frame = paint(frame, M.splat(x, y, weight), (166, 167, 167), 1, 2, .8, ease(.5, 5, t))
    return frame * (1 - k) + concrete_frame * k


SKIN_LINES = np.sin(X * .045 + Y * .021 + CON_SCREEN * .14) * np.sin(X * -.019 + Y * .052)
TEXTURE_THRESHOLD = cv2.resize(fbm(HH, HW, 77), (W, H))


def hardening(t):
    k = ease(.8, 5, t)
    soft = cv2.GaussianBlur(concrete_closeup(2.6, .35, .35), (0, 0), .1 + 2.5 * (1 - k) * ease(0, 1.5, t))
    soft += (SKIN_LINES * 5 * (1 - k))[..., None]
    hard = concrete_closeup(1.15, 0, 1.15)
    mask = clamp((k * 2.2 - 1.1 - TEXTURE_THRESHOLD) * 2.2 + .5 * (k * 2 - 1) + .5 * k)
    mask = (mask * ease(.6, 1.6, t))[..., None]
    return soft * (1 - mask) + hard * mask


HORIZON = 500.0


@cache
def build_roof():
    below = np.maximum(YY - HORIZON, 1.0)
    depth = 520 / below
    lateral = (XX - W / 2) * depth * .9
    mx, my = lateral + 512, depth * 620
    coarse = cv2.remap(CON, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    fine = cv2.remap(CON, (mx * 3.1) % 1023, (my * 3.1) % 1023,
                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    haze = clamp((YY - HORIZON) / 260)
    floor = color((106, 107, 108)) + (coarse * haze * .42
                                     + fine * clamp((YY - HORIZON - 60) / 300) * .75)[..., None]
    seams = (np.abs(my % 900 - 450) > 443) | (np.abs(lateral % 1100 - 550) > 544)
    seams = cv2.GaussianBlur(seams.astype(np.float32), (0, 0), 1)
    floor -= (seams * haze * 34)[..., None]
    floor *= (1.06 - .3 * clamp((Y - HORIZON) / (H - HORIZON)))[..., None]
    g = clamp(Y / HORIZON)[..., None]
    sky = color((142, 146, 151)) + (color((188, 190, 190)) - color((142, 146, 151))) * g
    sky = sky + fbm(H, W, 88, (512, 200, 90), (1, .6, .3))[..., None] * 14
    far = color((172, 174, 175))
    floor = far + (floor - far) * clamp((Y - HORIZON) / 170)[..., None] ** .6
    mask = clamp((Y - HORIZON) / 3 + .5)[..., None]
    return sky * (1 - mask) + floor * mask


def rooftop(t):
    frame = build_roof()
    alpha = 1 - ease(5, 10, t)
    if alpha == 0:
        return frame
    k, u = ease(2, 9.5, t), M.u
    x = 330 + u * 800 + M.o * (6 + 60 * k * u) + M.wob(t * .6, .7) * (8 + 55 * k)
    y = 850 - 70 * np.sin(u * np.pi * 1.6 + .5) - k * u * u * 520
    y = y + np.roll(M.o, 9, 0) * (8 + 40 * k * u) + M.wob(t * .5 + 4, .6) * (5 + 30 * k)
    weight = M.b * clamp(u * 6) * clamp((1 - u) * 3) * .11
    shadow = M.splat(x + 10, 850 + (y - 850) * .15 + 26, weight)
    shadow = cv2.resize(1 - np.exp(-cv2.GaussianBlur(shadow, (0, 0), 6)), (W, H))
    frame = frame * (1 - .3 * shadow[..., None] * alpha)
    return paint(frame, M.splat(x, y, weight), (212, 212, 209), .7, .9, .4, alpha * .9)


SCENES = (
    matchboxes, tightening, closed_eye, grey_head, looking_up, blue_sky, melting_eye,
    loosening, rising, dissolving_eye, hardening, rooftop,
)

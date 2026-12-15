"""The Merchant's Revenge - Levels 1 and 2 in 3D (the dark forest and the castle).

Install:  pip install pygame PyOpenGL
Run:      python merchants_revenge_3d.py

Controls: WASD = float, mouse = look, Enter/Space = skip text, M = map, Esc = leave.
The ghost is a real 3D model (revenge/the_shrouded_wraith.glb); the trees, castle and flames are built in code.

Sound: a rain loop and thunder (after each lightning flash) are made automatically the first time
you run the game and saved in a 'sounds' folder next to this script.

The ghost's lines are shown as subtitles (Options turns them off).
"""
import io
import json
import math
import os
import random
import struct
import sys

import pygame

try:
    from OpenGL.GL import *
    from OpenGL.GLU import *
except ImportError:
    sys.exit("PyOpenGL is missing. Install it with:  pip install pygame PyOpenGL")

pygame.init()
W, H = 1100, 700
pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
pygame.display.set_mode((W, H), pygame.DOUBLEBUF | pygame.OPENGL)
pygame.display.set_caption("The Merchant's Revenge")
clock = pygame.time.Clock()
try:
    if not pygame.mixer.get_init():
        pygame.mixer.init(44100, -16, 2, 1024)
    print("Audio ready:", pygame.mixer.get_init())
except pygame.error as err:
    print("AUDIO PROBLEM: the sound system could not start:", err)


def font(size, italic=False, bold=False):
    return pygame.font.SysFont("georgia,timesnewroman,serif", size, bold=bold, italic=italic)


F_TEXT, F_SUB, F_MENU, F_TITLE, F_HUD = font(30, True), font(22, True), font(36), font(70, bold=True), font(20)
settings = {"subtitles": True}
FOREST_SPEED = 5.8          # how fast he floats through the forest (was 7.5)

# ----------------------------------------------------------------------------- script
INTRO = [
    ("intro_1", "Once upon a time, there stood a kingdom, alive with laughter and ruled by a strict king."),
    ("intro_2", "I was a merchant then, wandering its roads, selling my wares for a humble living."),
    ("intro_3", "Then came a night, and the king gave his order: let every merchant perish."),
    ("intro_4", "All for one false soul, one thief who broke the trust of many, the last to fall, after he fled."),
    ("intro_5", "Now I return, changed. A wraith? A shadow? I know not what I am."),
    ("intro_6", "I know only that I want justice."),
    ("intro_7", "Yet the kingdom I find is not the one I left... What hath happened here?"),
]
START = [
    ("start_1", "I journeyed to the kingdom to look upon it once more."),
    ("start_2", "It looks as it did of old... yet darker, as though some shadow hath wrapped its hands about it."),
    ("start_3", "Something rules here, and it must be gone, once and for all."),
    ("start_4", "But first... the forest. What do mine eyes behold?"),
    ("start_5", "My old comrades... floating, lost, lonely in the dark."),
    ("start_6", "I must free them."),
]
CASTLE_LINES = [
    ("castle_1", "The gates have opened... and I did not touch them."),
    ("castle_2", "I step within, and each door yields before me, as though unseen hands do part them."),
    ("castle_3", "Who aideth me? Mine old comrades, mayhap... the flames I set free, guiding me through the dark."),
    ("castle_4", "Yet I must see for myself what lieth within these walls."),
]
CASTLE_START = [                                 # the first things he says inside, in the dark
    ("castle_dark", "Huh... no light. Only the wooden fire on the walls holding itself to lighten up such castle."),
    ("castle_dark2", "It used to be as bright as the sun, now it is as dark as a wrath."),
    ("castle_goal", "I need to free the three merchants before meeting that evil King Arthur!"),
]
CASTLE_IDLE = [                                  # he mutters while wandering the maze
    ("castle_idle_1", "These halls are empty... and yet I feel eyes upon me."),
    ("castle_idle_2", "The torches gutter, as though the castle itself did breathe."),
    ("castle_idle_3", "Up and down, round and round... a maze built to swallow the lost."),
    ("castle_idle_4", "Where did they keep my comrades? Below, mayhap, in the dark."),
]
CASTLE_SENSE = [                                 # when a jail is close
    ("castle_sense_1", "Hark... a pale light weepeth behind yon bars."),
    ("castle_sense_2", "I feel thee, old friend. Hold fast, I am coming."),
]
JAIL_LINE = ("castle_jail", "He even tortured them inside such jail as rats. I won't pass this.")
CASTLE_FREED = {
    1: ("castle_freed_1", "One more soul is free. Two yet remain."),
    2: ("castle_freed_2", "Two are free... one waiteth still in the dark."),
    3: ("castle_freed_3", "All three are free. Now, King Arthur... I come for thee."),
}
CASTLE_STAIRS = ("castle_stairs", "Stairs descending into the dark... the dungeon, I fear.")
CASTLE_DOOR_SHUT = ("castle_shut", "The great door will not move... there are souls that still wait for me.")
CASTLE_DOOR_OPEN = ("castle_open", "The great door yieldeth. Whatever lieth beyond, I am ready.")
FOREST_START = ("forest_start", "The fog lieth thick upon the forest... I must seek out mine old comrades.")
FOREST_IDLE = [                                  # he mutters to himself while searching
    ("forest_idle_1", "Where hide ye, old friends? The fog doth swallow all."),
    ("forest_idle_2", "The rain falleth, yet no soul answereth me."),
    ("forest_idle_3", "I feel thee near, my comrades... but mine eyes cannot find thee."),
    ("forest_idle_4", "Dead trees and darkness... surely some light yet lingereth here."),
]
FOREST_SENSE = [                                 # when a lost spirit is close
    ("forest_sense_1", "Hark... a pale light stirreth in the dark."),
    ("forest_sense_2", "A soul is nigh. I must go gently."),
]
FOREST_FREED = {
    1: ("forest_freed_1", "One soul is at peace. Six yet wander."),
    2: ("forest_freed_2", "Two are free. The fog doth thin a little."),
    3: ("forest_freed_3", "Three... the dark beginneth to loosen its grip."),
    4: ("forest_freed_4", "Four are free. Only three remain."),
    5: ("forest_freed_5", "Five. Two lonely souls yet wander."),
    6: ("forest_freed_6", "Six are free. Only one remaineth."),
}
GATE_LINE = ("forest_gate", "The fog thins... and the castle gate stands open.")
STAY = ("forest_stay", "Stay, gentle spirit, I mean thee no harm.")
FEAR = ("forest_fear", "Fear not, good soul, for I am but thy kin.")


# ----------------------------------------------------------------------------- small helpers
SOUND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
_storm = {"rain": None, "thunder": [], "k": -1, "at": None}
_warned = set()


def warn(msg):
    if msg not in _warned:                                 # say each problem once, in the console
        _warned.add(msg)
        print(msg)


class Speech:
    """One line at a time. Catching a soul always cuts in; other lines wait their turn instead of being lost."""

    def __init__(self):
        self.text, self.left, self.prio, self.queue, self.key = "", 0.0, 0, [], ""

    def say(self, line, prio=1):
        if self.left > 0 and prio <= self.prio:
            if line[1] != self.text and all(q[0][0] != line[0] for q in self.queue):
                self.queue.append([line, prio, 6.0 if prio >= 3 else 60.0])
                self.queue = self.queue[-3:]
            return
        self._play(line, prio)

    def _play(self, line, prio):
        self.text, self.left, self.prio, self.key = line[1], dur(line[1]), prio, line[0]

    def busy(self):
        return self.left > 0 or bool(self.queue)

    def update(self, dt):
        for q in self.queue:
            q[2] -= dt
        self.queue = [q for q in self.queue if q[2] > 0]
        if self.left > 0:
            self.left -= dt
        if self.left <= 0 and self.queue:
            line, prio, _ = self.queue.pop(0)
            self._play(line, prio)


# ----------------------------------------------------------------------------- rain and thunder
SR = 22050


def _save_wav(path, samples):
    import array
    import wave
    peak = max(1e-9, max(abs(v) for v in samples))
    data = array.array("h", (int(v / peak * 0.85 * 32767) for v in samples))
    if sys.byteorder == "big":
        data.byteswap()
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def make_rain(path):
    """Ten seconds of soft hissing rain with tiny droplets, crossfaded so it loops without a click."""
    rnd = random.Random(5)
    fade, length = SR, SR * 10
    lp = hp = drop = 0.0
    raw = []
    for _ in range(length + fade):
        lp += 0.45 * (rnd.uniform(-1, 1) - lp)             # take the sharpest edge off the hiss
        hp += 0.015 * (lp - hp)                            # and the low rumble
        if rnd.random() < 0.0012:
            drop = rnd.uniform(0.3, 1.0)
        raw.append((lp - hp) + drop * rnd.uniform(-1, 1) * 0.9)
        drop *= 0.985
    out = raw[:length]
    for i in range(fade):
        r = i / fade
        out[i] = raw[length + i] * (1 - r) + raw[i] * r
    _save_wav(path, out)


def make_thunder(path, seed):
    """A sharp crack followed by a deep rolling rumble that slowly dies away."""
    rnd = random.Random(seed)
    n = SR * 7
    a = b = 0.0
    hits = [(0.0, 1.0)] + [(rnd.uniform(0.8, 3.5), rnd.uniform(0.3, 0.7)) for _ in range(4)]
    phase = rnd.uniform(0, 6.28)
    out = []
    for i in range(n):
        t = i / SR
        a += 0.03 * (rnd.uniform(-1, 1) - a)               # heavy low-pass = deep rumble
        b += 0.05 * (a - b)
        env = 0.0
        for ht, amp in hits:
            d = t - ht
            if d >= 0:
                env += amp * math.exp(-d / 1.6) * min(1.0, d * 20)
        v = b * env * 14 * (0.7 + 0.3 * math.sin(t * 9 + phase))
        if t < 0.35:
            v += rnd.uniform(-1, 1) * math.exp(-t * 14) * 0.5     # the crack
        out.append(v * min(1.0, (n - i) / (SR * 0.6)))            # fade the tail
    _save_wav(path, out)


def load_storm_sounds():
    try:
        os.makedirs(SOUND_DIR, exist_ok=True)
        real_rain = os.path.join(SOUND_DIR, "rain_loop.wav")       # your own rain recording, if you added it
        files = {"thunder1.wav": lambda p: make_thunder(p, 11),
                 "thunder2.wav": lambda p: make_thunder(p, 42)}
        if not os.path.exists(real_rain):
            files["rain.wav"] = lambda p: make_rain(p)             # otherwise make a rain loop ourselves
        for name, make in files.items():
            path = os.path.join(SOUND_DIR, name)
            if not os.path.exists(path):
                print("Making the %s sound (first run only)..." % name)
                make(path)
        if os.path.exists(real_rain):
            _storm["rain"] = pygame.mixer.Sound(real_rain)
            _storm["rain"].set_volume(0.5)
        else:
            _storm["rain"] = pygame.mixer.Sound(os.path.join(SOUND_DIR, "rain.wav"))
            _storm["rain"].set_volume(0.35)
        _storm["thunder"] = [pygame.mixer.Sound(os.path.join(SOUND_DIR, n)) for n in ("thunder1.wav", "thunder2.wav")]
    except (pygame.error, OSError) as err:
        warn("SOUND PROBLEM: could not make or load the rain/thunder sounds: %s" % err)


def start_rain():
    load_storm_sounds()
    if _storm["rain"] is not None:
        _storm["rain"].play(loops=-1, fade_ms=2500)


def stop_rain(ms=1500):
    try:
        pygame.mixer.fadeout(ms)
    except pygame.error:
        pass


def thunder_tick(t):
    """Rolls thunder a moment after each lightning flash (the flash itself is drawn in render_scene)."""
    if not _storm["thunder"]:
        return
    k, p = int((t + 6.0) // 13.0), (t + 6.0) % 13.0
    now = pygame.time.get_ticks()
    if p < 0.5 and k != _storm["k"]:
        _storm["k"] = k
        _storm["at"] = now + random.randint(500, 2200)     # light travels faster than sound
    if _storm["at"] is not None and now >= _storm["at"]:
        _storm["at"] = None
        snd = random.choice(_storm["thunder"])
        snd.set_volume(random.uniform(0.7, 1.0))
        snd.play()


def dur(text):
    return max(3.0, len(text) * 0.06)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def wrap(text, fnt, width):
    rows, cur = [], ""
    for word in text.split():
        test = (cur + " " + word).strip()
        if fnt.size(test)[0] <= width:
            cur = test
        else:
            rows.append(cur)
            cur = word
    rows.append(cur)
    return rows


def pump():
    events = []
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        events.append(e)
    return events


def enter_pressed(events):
    return any(e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE) for e in events)


def vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def vnorm(a):
    n = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


# ----------------------------------------------------------------------------- 2D overlay (text, fades)
_text_cache = {}


def text_tex(text, fnt, color):
    key = (text, id(fnt), color)
    if key not in _text_cache:
        surf = fnt.render(text, True, color)
        w, h = surf.get_size()
        tid = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tid)
        glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE,
                     pygame.image.tostring(surf, "RGBA", False))
        _text_cache[key] = (tid, w, h)
    return _text_cache[key]


def begin2d():
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glOrtho(0, W, H, 0, -1, 1)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glDisable(GL_DEPTH_TEST)
    glDisable(GL_LIGHTING)
    glDisable(GL_FOG)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)


def end2d():
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)
    glPopMatrix()
    glEnable(GL_DEPTH_TEST)


def draw_text(text, fnt, color, cx, cy, alpha=1.0):
    tid, w, h = text_tex(text, fnt, color)
    begin2d()
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, tid)
    glColor4f(1, 1, 1, alpha)
    x0, y0 = cx - w / 2, cy - h / 2
    glBegin(GL_QUADS)
    glTexCoord2f(0, 0); glVertex2f(x0, y0)
    glTexCoord2f(1, 0); glVertex2f(x0 + w, y0)
    glTexCoord2f(1, 1); glVertex2f(x0 + w, y0 + h)
    glTexCoord2f(0, 1); glVertex2f(x0, y0 + h)
    glEnd()
    glDisable(GL_TEXTURE_2D)
    end2d()


def fill_rect(x, y, w, h, alpha):
    begin2d()
    glColor4f(0, 0, 0, alpha)
    glBegin(GL_QUADS)
    glVertex2f(x, y); glVertex2f(x + w, y); glVertex2f(x + w, y + h); glVertex2f(x, y + h)
    glEnd()
    end2d()


def clear_black():
    glClearColor(0, 0, 0, 1)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)


def narration(lines):
    """Dark screen, one line at a time. Enter/Space skips a line."""
    for key, text in lines:
        total, t, skip = dur(text), 0.0, False
        rows = wrap(text, F_TEXT, 900)
        while not skip and t <= total + 0.7:
            t += clock.tick(60) / 1000
            skip = enter_pressed(pump())
            a = min(1.0, t / 0.8) * clamp((total + 0.7 - t) / 0.7, 0, 1)
            clear_black()
            y = H // 2 - (len(rows) - 1) * 22
            for row in rows:
                draw_text(row, F_TEXT, (200, 208, 225), W // 2, y, a)
                y += 44
            pygame.display.flip()


def wait_enter(message="Press Enter"):
    t = 0.0
    while True:
        t += clock.tick(60) / 1000
        if enter_pressed(pump()):
            return
        clear_black()
        draw_text(message, F_SUB, (110, 130, 170), W // 2, H // 2, 0.6 + 0.4 * math.sin(t * 3))
        pygame.display.flip()


def draw_subtitle(text, color=(215, 222, 240)):
    rows = wrap(text, F_SUB, 860)
    h = len(rows) * 30 + 20
    fill_rect(W // 2 - 450, H - h - 30, 900, h, 0.6)
    for i, row in enumerate(rows):
        draw_text(row, F_SUB, color, W // 2, H - h - 30 + 25 + i * 30)


# ----------------------------------------------------------------------------- 3D world
LIM = 70.0
START_POS = (0.0, 55.0)
FOG_COLOR = (0.09, 0.10, 0.13)       # a pale fog, so the black figure stands out
SIGHT = [18 + 3 * i for i in range(8)]     # how far the fog lets you see; grows as souls are freed
QUAD = gluNewQuadric()
gluQuadricNormals(QUAD, GLU_SMOOTH)


def make_glow_texture():
    s = pygame.Surface((128, 128), pygame.SRCALPHA)
    for r in range(64, 0, -1):
        pygame.draw.circle(s, (255, 255, 255, int(255 * (1 - r / 64) ** 2)), (64, 64), r)
    tid = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tid)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, 128, 128, 0, GL_RGBA, GL_UNSIGNED_BYTE,
                 pygame.image.tostring(s, "RGBA", False))
    return tid


GLOW_TEX = make_glow_texture()


def path_x(z):
    """Centre line of the old merchants' road that winds through the forest to the castle gate."""
    amp = clamp((z + 88) / 45, 0, 1) * clamp((57 - z) / 15, 0, 1)
    return amp * (8 * math.sin(z * 0.07) + 3 * math.sin(z * 0.19 + 1))


def make_bark_texture(size=128):
    rnd = random.Random(3)
    img = pygame.Surface((size, size), 0, 24)
    for x in range(size):                                  # vertical streaks of rough bark
        base = rnd.randint(-40, 25)
        for y in range(size):
            c = clamp(118 + base + rnd.randint(-14, 14), 35, 190)
            img.set_at((x, y), (c, int(c * 0.93), int(c * 0.86)))
    img = pygame.transform.smoothscale(pygame.transform.smoothscale(img, (size // 2, size)), (size, size))
    tid = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tid)
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
    gluBuild2DMipmaps(GL_TEXTURE_2D, GL_RGB, size, size, GL_RGB, GL_UNSIGNED_BYTE,
                      pygame.image.tostring(img, "RGB", False))
    return tid


BARK_TEX = make_bark_texture()
gluQuadricTexture(QUAD, GL_TRUE)


def bark_on():
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, BARK_TEX)


def bark_off():
    glDisable(GL_TEXTURE_2D)


def tree_branch(rng, length, radius, depth):
    glPushMatrix()
    glRotatef(-90, 1, 0, 0)
    gluCylinder(QUAD, radius, radius * 0.6, length, 6, 1)
    glPopMatrix()
    glTranslatef(0, length, 0)
    glRotatef(rng.uniform(-9, 9), 0, 0, 1)                 # a gnarled, crooked bend
    glRotatef(rng.uniform(-9, 9), 1, 0, 0)
    if depth > 0:
        for _ in range(rng.choice((2, 2, 3))):
            glPushMatrix()
            glRotatef(rng.uniform(0, 360), 0, 1, 0)
            glRotatef(rng.uniform(18, 52), 0, 0, 1)
            tree_branch(rng, length * rng.uniform(0.64, 0.84), radius * 0.64, depth - 1)
            glPopMatrix()


def tree_base(rng, r):
    """Flared trunk foot with roots gripping the mud."""
    glPushMatrix()
    glRotatef(-90, 1, 0, 0)
    gluCylinder(QUAD, r * 2.0, r, 0.9, 8, 1)
    glPopMatrix()
    for _ in range(rng.randint(4, 6)):
        glPushMatrix()
        glTranslatef(0, 0.5, 0)
        glRotatef(rng.uniform(0, 360), 0, 1, 0)
        glRotatef(rng.uniform(22, 40), 1, 0, 0)
        gluCylinder(QUAD, r * 0.6, r * 0.08, rng.uniform(1.1, 1.9), 5, 1)
        glPopMatrix()


def build_tree_lists(count=10):
    base = glGenLists(count)
    for i in range(count):
        rng = random.Random(100 + i)
        r = rng.uniform(0.3, 0.42)
        glNewList(base + i, GL_COMPILE)
        bark_on()
        tree_base(rng, r)
        glTranslatef(0, 0.8, 0)
        tree_branch(rng, rng.uniform(3.4, 5.2), r, 4)
        bark_off()
        glEndList()
    return base


TREE_VARIANTS = 10
TREE_LISTS = build_tree_lists(TREE_VARIANTS)
_rng = random.Random(7)
TREES = []
while len(TREES) < 260:
    tx, tz = _rng.uniform(-LIM - 8, LIM + 8), _rng.uniform(-LIM - 8, LIM + 8)
    if math.hypot(tx - START_POS[0], tz - START_POS[1]) < 6 or (abs(tx) < 6 and tz < -55):
        continue
    if abs(tx - path_x(tz)) < 3.4:                         # keep the old road clear
        continue
    TREES.append((tx, tz, _rng.randrange(TREE_VARIANTS), _rng.uniform(0.8, 1.45), _rng.uniform(0, 360)))


# ----------------------------------------------------------------------------- the ground
def make_ground_texture(size=512):
    """Muddy, dead earth: layers of soft noise, brown-grey."""
    rnd = random.Random(11)
    img = pygame.Surface((size, size), 0, 24)
    img.fill((40, 37, 32))
    for cells, weight in ((4, 40), (8, 30), (16, 24), (32, 18), (64, 14), (128, 10)):
        layer = pygame.Surface((cells, cells), 0, 24)
        for x in range(cells):
            for y in range(cells):
                v = rnd.randint(0, weight)
                layer.set_at((x, y), (v, int(v * 0.92), int(v * 0.8)))
        img.blit(pygame.transform.smoothscale(layer, (size, size)), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    tid = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tid)
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_MIRRORED_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_MIRRORED_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
    gluBuild2DMipmaps(GL_TEXTURE_2D, GL_RGB, size, size, GL_RGB, GL_UNSIGNED_BYTE,
                      pygame.image.tostring(img, "RGB", False))
    return tid


CELL = 20


def build_ground_detail():
    """Grass, rocks, puddles, logs, stumps and bramble. One display list per 20x20 patch of forest,
    so the game only draws the patches near you (this is what keeps it smooth)."""
    cells = {}
    for ci in range(-5, 5):
        for cj in range(-5, 5):
            rnd = random.Random(1000 + ci * 31 + cj * 7)
            x0, z0 = ci * CELL, cj * CELL
            lst = glGenLists(1)
            glNewList(lst, GL_COMPILE)
            glNormal3f(0, 1, 0)
            glBegin(GL_TRIANGLES)
            for _ in range(70):                            # dead grass
                cx, cz = rnd.uniform(x0, x0 + CELL), rnd.uniform(z0, z0 + CELL)
                if abs(cx - path_x(cz)) < 1.6:
                    continue
                for _ in range(rnd.randint(3, 6)):
                    ang = rnd.uniform(0, 6.283)
                    bx, bz = cx + rnd.uniform(-0.25, 0.25), cz + rnd.uniform(-0.25, 0.25)
                    h, lean, w = rnd.uniform(0.35, 0.95), rnd.uniform(0.1, 0.4), 0.035
                    dx, dz = math.cos(ang), math.sin(ang)
                    shade = rnd.uniform(0.7, 1.15)
                    glColor4f(0.22 * shade, 0.20 * shade, 0.11 * shade, 1)
                    glVertex3f(bx - dz * w, 0, bz + dx * w)
                    glVertex3f(bx + dz * w, 0, bz - dx * w)
                    glVertex3f(bx + dx * lean, h, bz + dz * lean)
            glEnd()
            for _ in range(rnd.randint(1, 3)):             # half-buried rocks
                shade = rnd.uniform(0.7, 1.2)
                glColor4f(0.20 * shade, 0.20 * shade, 0.23 * shade, 1)
                glPushMatrix()
                glTranslatef(rnd.uniform(x0, x0 + CELL), 0, rnd.uniform(z0, z0 + CELL))
                glScalef(rnd.uniform(0.3, 0.9), rnd.uniform(0.15, 0.4), rnd.uniform(0.3, 0.9))
                gluSphere(QUAD, 1, 8, 6)
                glPopMatrix()
            if rnd.random() < 0.3:                         # a rain puddle with a soft edge
                cx, cz = rnd.uniform(x0 + 3, x0 + CELL - 3), rnd.uniform(z0 + 3, z0 + CELL - 3)
                rx = rnd.uniform(0.9, 2.8)
                rz = rx * rnd.uniform(0.5, 0.9)
                glBegin(GL_TRIANGLE_FAN)
                glColor4f(0.11, 0.16, 0.26, 0.95)
                glVertex3f(cx, 0.04, cz)
                for k in range(13):
                    ang = k / 12 * 6.2832
                    glColor4f(0.05, 0.07, 0.11, 0.0)
                    glVertex3f(cx + math.cos(ang) * rx, 0.04, cz + math.sin(ang) * rz)
                glEnd()
            bark_on()
            if rnd.random() < 0.26:                        # a fallen log
                r = rnd.uniform(0.18, 0.4)
                length = rnd.uniform(2.5, 6.0)
                glColor4f(0.34, 0.32, 0.36, 1)
                glPushMatrix()
                glTranslatef(rnd.uniform(x0 + 3, x0 + CELL - 3), r * 0.8, rnd.uniform(z0 + 3, z0 + CELL - 3))
                glRotatef(rnd.uniform(0, 360), 0, 1, 0)
                glTranslatef(0, 0, -length / 2)
                gluCylinder(QUAD, r, r * 0.85, length, 6, 1)
                glPopMatrix()
            if rnd.random() < 0.3:                         # a broken stump
                r, h = rnd.uniform(0.3, 0.55), rnd.uniform(0.4, 1.2)
                glColor4f(0.34, 0.32, 0.36, 1)
                glPushMatrix()
                glTranslatef(rnd.uniform(x0 + 2, x0 + CELL - 2), 0, rnd.uniform(z0 + 2, z0 + CELL - 2))
                glRotatef(-90, 1, 0, 0)
                gluCylinder(QUAD, r * 1.25, r, h, 6, 1)
                glPopMatrix()
            for _ in range(rnd.choice((0, 0, 1, 1))):      # a small thorny dead bush
                cx, cz = rnd.uniform(x0 + 1, x0 + CELL - 1), rnd.uniform(z0 + 1, z0 + CELL - 1)
                if abs(cx - path_x(cz)) < 2.0:
                    continue
                glColor4f(0.30, 0.27, 0.26, 1)
                for _ in range(3):
                    glPushMatrix()
                    glTranslatef(cx, 0, cz)
                    glRotatef(rnd.uniform(0, 360), 0, 1, 0)
                    glRotatef(rnd.uniform(12, 35), 0, 0, 1)
                    tree_branch(rnd, 0.7, 0.035, 2)
                    glPopMatrix()
            bark_off()
            glEndList()
            cells[(ci, cj)] = lst
    return cells


def build_path():
    """A muddy cart road with wheel ruts, fading softly into the forest floor."""
    lst = glGenLists(1)
    glNewList(lst, GL_COMPILE)
    glNormal3f(0, 1, 0)

    def strip(off, half, rgb, alpha, edge_a):
        for side in (-1, 1):
            glBegin(GL_QUAD_STRIP)
            z = 82.0
            while z > -97:
                x = path_x(z) + off
                glColor4f(rgb[0], rgb[1], rgb[2], alpha)
                glVertex3f(x, 0.03, z)
                glColor4f(rgb[0], rgb[1], rgb[2], edge_a)
                glVertex3f(x + side * half, 0.03, z)
                z -= 1.5
            glEnd()

    strip(0.0, 2.6, (0.21, 0.19, 0.17), 0.9, 0.0)         # packed earth
    strip(-0.75, 0.28, (0.09, 0.07, 0.06), 0.75, 0.0)     # wheel ruts
    strip(0.75, 0.28, (0.09, 0.07, 0.06), 0.75, 0.0)
    glEndList()
    return lst


GROUND_TEX = make_ground_texture()
DETAIL_LIST = build_ground_detail()
PATH_LIST = build_path()


def draw_box(x0, y0, z0, x1, y1, z1):
    glBegin(GL_QUADS)
    glVertex3f(x0, y0, z1); glVertex3f(x1, y0, z1); glVertex3f(x1, y1, z1); glVertex3f(x0, y1, z1)   # front
    glVertex3f(x0, y0, z0); glVertex3f(x0, y1, z0); glVertex3f(x1, y1, z0); glVertex3f(x1, y0, z0)   # back
    glVertex3f(x0, y0, z0); glVertex3f(x0, y0, z1); glVertex3f(x0, y1, z1); glVertex3f(x0, y1, z0)   # left
    glVertex3f(x1, y0, z0); glVertex3f(x1, y1, z0); glVertex3f(x1, y1, z1); glVertex3f(x1, y0, z1)   # right
    glVertex3f(x0, y1, z0); glVertex3f(x0, y1, z1); glVertex3f(x1, y1, z1); glVertex3f(x1, y1, z0)   # top
    glEnd()


def draw_roof(x0, z0, x1, z1, y, height):
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    glBegin(GL_TRIANGLES)
    for (ax, az, bx, bz) in ((x0, z1, x1, z1), (x1, z1, x1, z0), (x1, z0, x0, z0), (x0, z0, x0, z1)):
        glVertex3f(ax, y, az); glVertex3f(bx, y, bz); glVertex3f(cx, y + height, cz)
    glEnd()


def cyl(x, z, r, h, y0=0.0):
    glPushMatrix()
    glTranslatef(x, y0, z)
    glRotatef(-90, 1, 0, 0)
    gluCylinder(QUAD, r, r * 0.96, h, 14, 1)
    glPopMatrix()


def cone(x, y, z, r, h):
    glPushMatrix()
    glTranslatef(x, y, z)
    glRotatef(-90, 1, 0, 0)
    gluCylinder(QUAD, r, 0, h, 14, 1)
    glPopMatrix()


def merlons(x0, x1, y, z0, z1):
    """A row of battlement teeth along a wall."""
    n = max(2, int(max(abs(x1 - x0), abs(z1 - z0)) / 2.4))
    for k in range(n):
        a = k / n
        draw_box(x0 + (x1 - x0) * a - 0.6, y, z0 + (z1 - z0) * a - 0.6,
                 x0 + (x1 - x0) * a + 0.6, y + 1.6, z0 + (z1 - z0) * a + 0.6)


def tower(x, z, r, h, roof=0.0, ring=False):
    cyl(x, z, r, h)
    cyl(x, z, r * 1.12, 1.2, h - 1.2)                      # corbelled top
    if roof:
        cone(x, h, z, r * 1.45, roof)
    if ring:
        for k in range(10):
            a = k / 10 * 6.2832
            draw_box(x + math.cos(a) * r * 1.0 - 0.55, h, z + math.sin(a) * r * 1.0 - 0.55,
                     x + math.cos(a) * r * 1.0 + 0.55, h + 1.5, z + math.sin(a) * r * 1.0 + 0.55)


# lit slits: (x, y, z, half-width, half-height)
WINDOWS = ([(x, 6.5, -94.0, 0.45, 1.0) for x in (-26, -20, -14, 14, 20, 26)] +
           [(-34, 15, -91.5, 0.5, 1.3), (-34, 9, -91.5, 0.5, 1.3), (34, 15, -91.5, 0.5, 1.3), (34, 9, -91.5, 0.5, 1.3),
            (-20, 12, -92.0, 0.45, 1.2), (20, 12, -92.0, 0.45, 1.2), (-7, 11, -91.0, 0.5, 1.2), (7, 11, -91.0, 0.5, 1.2),
            (0, 26, -97.0, 0.9, 2.0), (-4, 20, -97.0, 0.6, 1.4), (4, 20, -97.0, 0.6, 1.4), (-14, 28, -103.0, 0.5, 1.6),
            (14, 28, -103.0, 0.5, 1.6), (0, 34, -97.0, 0.7, 1.6)])


def draw_castle(alpha, gate_open):
    """A far-off silhouette that fades in as the fog thins. Drawn without fog."""
    glDisable(GL_LIGHTING)
    glDisable(GL_FOG)
    glDisable(GL_TEXTURE_2D)
    glDepthMask(GL_FALSE)
    glBegin(GL_QUADS)                                    # pale horizon glow behind the castle
    glColor4f(0.03, 0.04, 0.07, 0.0); glVertex3f(-240, 90, -140); glVertex3f(240, 90, -140)
    glColor4f(0.14, 0.19, 0.30, alpha * 0.9); glVertex3f(240, 0, -140); glVertex3f(-240, 0, -140)
    glEnd()
    glDepthMask(GL_TRUE)
    dw = DAWN[0]
    glColor4f(0.40 * dw, 0.42 * dw, 0.50 * dw + 0.012, min(1.0, alpha * 1.6))
    draw_box(-34, 0, -98, 34, 11, -94)                   # front curtain wall
    merlons(-34, 34, 11, -96.6, -96.6)
    draw_box(-35, 0, -124, -33, 11, -96)                 # side walls running back
    draw_box(33, 0, -124, 35, 11, -96)
    draw_box(-34, 0, -126, 34, 11, -124)
    draw_box(-9, 0, -112, 9, 30, -100)                   # the keep
    draw_roof(-9.8, -112.8, 9.8, -99.2, 30, 15)
    draw_box(-5, 0, -99, 5, 18, -93)                     # gatehouse block
    merlons(-5, 5, 18, -96, -96)
    for gx in (-7.5, 7.5):                               # gate towers
        tower(gx, -95.5, 3.6, 19, 9)
    for gx in (-34, 34):                                 # corner towers
        tower(gx, -96, 6.0, 25, 12)
        tower(gx, -124, 5.0, 20, 0, True)
    for gx in (-20, 20):                                 # mid towers, open battlements
        tower(gx, -96, 3.2, 17, 0, True)
    for gx in (-14, 14):                                 # tall witch-hat spires behind
        tower(gx, -106, 3.0, 38, 15)
    tower(0, -106, 4.2, 30, 0)
    cone(0, 30, -106, 6.0, 16)
    t = pygame.time.get_ticks() / 1000.0
    for fx, fy, fz in ((0, 46, -106), (-14, 53, -106), (14, 53, -106), (-34, 37, -96), (34, 37, -96)):
        glBegin(GL_TRIANGLES)                            # tattered flags
        wave = math.sin(t * 3 + fx) * 0.8
        glVertex3f(fx, fy, fz); glVertex3f(fx, fy - 1.6, fz); glVertex3f(fx + 4 + wave, fy - 0.8, fz + wave)
        glEnd()
    glDepthMask(GL_FALSE)
    glBegin(GL_QUADS)                                    # a low band of mist hiding the castle's feet
    glColor4f(FOG_COLOR[0] * 1.4, FOG_COLOR[1] * 1.4, FOG_COLOR[2] * 1.4, min(1.0, alpha) * 0.5)
    glVertex3f(-80, 0, -89); glVertex3f(80, 0, -89)
    glColor4f(FOG_COLOR[0] * 1.4, FOG_COLOR[1] * 1.4, FOG_COLOR[2] * 1.4, 0.0)
    glVertex3f(80, 5, -89); glVertex3f(-80, 5, -89)
    glEnd()
    glDepthMask(GL_FALSE)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    glBegin(GL_QUADS)                                    # lit windows, flickering like candles behind glass
    for k, (wx, wy, wz, hw, hh) in enumerate(WINDOWS):
        fl = 0.75 + 0.25 * math.sin(t * 5 + k * 1.7)
        glColor4f(0.25, 0.5, 1.0, alpha * 0.85 * fl)
        glVertex3f(wx - hw, wy - hh, wz); glVertex3f(wx + hw, wy - hh, wz)
        glVertex3f(wx + hw * 0.7, wy + hh, wz); glVertex3f(wx - hw * 0.7, wy + hh, wz)
    glEnd()
    if gate_open:
        glColor4f(0.3, 0.6, 1.0, 0.9)
        glBegin(GL_POLYGON)
        for gx, gy in ((-2.6, 0), (2.6, 0), (2.6, 7), (1.6, 9.2), (0, 10), (-1.6, 9.2), (-2.6, 7)):
            glVertex3f(gx, gy, -92.9)
        glEnd()
    else:                                                # shut portcullis: faint bars
        glColor4f(0.15, 0.3, 0.6, alpha * 0.5)
        glBegin(GL_QUADS)
        for bx in (-2.2, -1.1, 0.0, 1.1, 2.2):
            glVertex3f(bx - 0.08, 0, -92.9); glVertex3f(bx + 0.08, 0, -92.9)
            glVertex3f(bx + 0.08, 9, -92.9); glVertex3f(bx - 0.08, 9, -92.9)
        glEnd()
    glEnable(GL_TEXTURE_2D)                              # torches either side of the gate
    glBindTexture(GL_TEXTURE_2D, GLOW_TEX)
    for tx_ in (-4.2, 4.2):
        fl = 0.8 + 0.2 * math.sin(t * 11 + tx_)
        for size, col, a in ((5.0, (1.0, 0.55, 0.2), 0.55), (1.4, (1.0, 0.85, 0.5), 0.9)):
            glColor4f(col[0], col[1], col[2], a * fl * alpha)
            glBegin(GL_QUADS)
            glTexCoord2f(0, 0); glVertex3f(tx_ - size / 2, 4.5 - size / 2, -92.5)
            glTexCoord2f(1, 0); glVertex3f(tx_ + size / 2, 4.5 - size / 2, -92.5)
            glTexCoord2f(1, 1); glVertex3f(tx_ + size / 2, 4.5 + size / 2, -92.5)
            glTexCoord2f(0, 1); glVertex3f(tx_ - size / 2, 4.5 + size / 2, -92.5)
            glEnd()
    glDisable(GL_TEXTURE_2D)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDepthMask(GL_TRUE)


# ----------------------------------------------------------------------------- the smoke wraith
# The ghost is a few hundred soft black smoke puffs arranged as a hooded figure: pointed cowl,
# a void where the face should be, wide mantle, sleeves, a robe that dissolves into drifting wisps.
GHOST_BASE = 1.3
GHOST_SCALE = 0.62
GHOST_DETAIL = 1.0          # lower (0.6, 0.4) if the game runs slowly
GHOST_MOVE = [0.0, 0.0]     # smoothed movement direction, makes the robe trail behind him
QUADV = ((0, 0, -1, -1), (1, 0, 1, -1), (1, 1, 1, 1), (0, 1, -1, 1))


def ghost_y(t):
    return GHOST_BASE + math.sin(t * 2.3) * 0.12


def make_smoke_texture():
    s = pygame.Surface((128, 128), pygame.SRCALPHA)
    for r in range(64, 0, -1):
        pygame.draw.circle(s, (255, 255, 255, int(255 * (1 - r / 64) ** 1.4)), (64, 64), r)
    tid = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tid)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, 128, 128, 0, GL_RGBA, GL_UNSIGNED_BYTE,
                 pygame.image.tostring(s, "RGBA", False))
    return tid


SMOKE_TEX = make_smoke_texture()


def build_wraith():
    rng = random.Random(5)
    parts = []

    def add(x, y, z, size, alpha, col, amp):
        parts.append((x, y, z, size, alpha, col, amp, rng.uniform(0, 6.28)))

    def blob(cx, cy, cz, rx, ry, rz):
        while True:
            x, y, z = rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)
            if x * x + y * y + z * z <= 1:
                return cx + x * rx, cy + y * ry, cz + z * rz

    def tone(y):                                          # a little moonlight on the upper parts
        b = 0.02 + 0.05 * clamp((y + 0.5) / 1.5, 0, 1)
        return (b, b * 1.05, b * 1.5)

    for _ in range(90):                                   # hood
        x, y, z = blob(0, 1.15, 0, 0.30, 0.36, 0.32)
        add(x, y, z, rng.uniform(0.28, 0.42), rng.uniform(0.25, 0.4), (0.09, 0.10, 0.14), 0.02)
    for _ in range(26):                                   # pointed peak
        k = rng.random()
        add(rng.uniform(-0.06, 0.06) * (1 - k), 1.4 + k * 0.55, -0.05 - k * 0.12,
            0.3 * (1 - k) + 0.12, 0.3, (0.08, 0.09, 0.12), 0.03)
    for _ in range(40):                                   # the void where the face should be
        x, y, z = blob(0, 1.10, 0.16, 0.20, 0.25, 0.14)
        add(x, y, z, 0.30, 0.5, (0, 0, 0), 0.01)
    for _ in range(60):                                   # mantle over the shoulders
        x, y, z = blob(0, 0.78, 0, 0.55, 0.24, 0.36)
        add(x, y, z, 0.40, 0.30, tone(y), 0.04)
    for _ in range(100):                                  # robe
        y = rng.uniform(-0.95, 0.55)
        a, rr = rng.uniform(0, 6.283), (0.30 + 0.12 * (0.55 - y)) * math.sqrt(rng.random())
        add(math.cos(a) * rr, y, math.sin(a) * rr, rng.uniform(0.4, 0.6), 0.28, tone(y), 0.05 + 0.05 * (0.55 - y))
    for s in (-1, 1):                                     # sleeves
        for _ in range(16):
            k = rng.random()
            add(s * (0.42 + 0.10 * k), 0.85 - 0.75 * k, 0.30 * k, 0.22, 0.35, tone(0.5), 0.03)
    for _ in range(80):                                   # wisps instead of legs
        y = rng.uniform(-2.2, -0.9)
        rr = max(0.04, 0.4 * (1 + (y + 0.9) / 1.3)) * math.sqrt(rng.random())
        a = rng.uniform(0, 6.283)
        add(math.cos(a) * rr, y, math.sin(a) * rr, rng.uniform(0.35, 0.6), 0.16, (0.025, 0.028, 0.045), 0.12)
    rng.shuffle(parts)
    return parts


GHOST_PARTS = build_wraith()


def draw_smoke(ghost, forward, r, u, t):
    gx, gz, face, _ = ghost
    cf, sf, gy = math.cos(face), math.sin(face), ghost_y(t)
    mx, mz = GHOST_MOVE
    items = []
    for x, y, z, size, alpha, col, amp, ph in GHOST_PARTS[: int(len(GHOST_PARTS) * GHOST_DETAIL)]:
        x += math.sin(t * 1.7 + ph) * amp
        y += math.sin(t * 1.3 + ph * 1.7) * amp * 0.7
        z += math.cos(t * 1.5 + ph * 0.8) * amp
        lag = clamp((0.4 - y) / 1.5, 0, 1) * 0.6          # the lower robe lags behind his movement
        wx = gx + GHOST_SCALE * (x * cf + z * sf) - mx * lag
        wz = gz + GHOST_SCALE * (-x * sf + z * cf) - mz * lag
        wy = gy + GHOST_SCALE * y
        depth = wx * forward[0] + wy * forward[1] + wz * forward[2]
        items.append((depth, wx, wy, wz, size * GHOST_SCALE * 0.65 * 1.3,
                      alpha * (0.85 + 0.15 * math.sin(t * 2 + ph)), col))
    items.sort(key=lambda it: it[0], reverse=True)         # far puffs first, so they blend correctly
    glBegin(GL_QUADS)
    for _, wx, wy, wz, s, a, col in items:
        glColor4f(col[0], col[1], col[2], a)
        for tx, ty, sx, sy in QUADV:
            glTexCoord2f(tx, ty)
            glVertex3f(wx + (r[0] * sx + u[0] * sy) * s, wy + (r[1] * sx + u[1] * sy) * s,
                       wz + (r[2] * sx + u[2] * sy) * s)
    glEnd()


# ----------------------------------------------------------------------------- real 3D model (.glb)
GHOST_MODEL_FILE = "the_shrouded_wraith.glb"
GHOST_STATUS = ""                    # shown on screen if the model could not be loaded
GHOST_HEIGHT = 2.3                    # how tall he stands in the game
GHOST_HOVER = 0.35                    # how far the bottom of his robe floats above the ground
GHOST_TINT = (0.03, 0.03, 0.035)      # his color: 0 = pure black
GHOST_USE_TEXTURE = False             # False = one solid black (no blue-grey cloth, no pale hands)
GHOST_HEM_FADE = 0.0                  # 0 = solid black all the way down; 0.3 = the hem fades into mist
GHOST_TEX_SIZE = 1024                 # texture size sent to the GPU (2048 = sharper but heavier)
MODEL_EYE = (-0.11, 0.80, 0.13, 0.035)   # eye spot inside the hood, in the model's own units: x, y, z, half-gap


def parse_glb(path):
    """Read a .glb with the standard library only. Returns positions, normals, uvs, triangles, png bytes."""
    data = open(path, "rb").read()
    if data[:4] != b"glTF":
        raise ValueError("this is not a .glb file")
    pos, js, binstart = 12, None, 0
    while pos < len(data):
        clen, ctype = struct.unpack_from("<II", data, pos)
        if ctype == 0x4E4F534A:
            js = json.loads(data[pos + 8:pos + 8 + clen])
        elif ctype == 0x004E4942:
            binstart = pos + 8
        pos += 8 + clen

    def read(i, fmt, n):
        a = js["accessors"][i]
        v = js["bufferViews"][a["bufferView"]]
        start = binstart + v.get("byteOffset", 0) + a.get("byteOffset", 0)
        size, count = struct.calcsize("<" + fmt) * n, a["count"]
        stride = v.get("byteStride") or size
        if stride == size:
            flat = struct.unpack_from("<%d%s" % (count * n, fmt), data, start)
            return [flat[k * n:(k + 1) * n] for k in range(count)]
        return [struct.unpack_from("<" + fmt * n, data, start + k * stride) for k in range(count)]

    ident = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]

    def mul(a, b):
        return [sum(a[k * 4 + r] * b[c * 4 + k] for k in range(4)) for c in range(4) for r in range(4)]

    placed = []

    def walk(ni, parent):
        node = js["nodes"][ni]
        m = mul(parent, node.get("matrix", ident))
        if "mesh" in node:
            placed.append((node["mesh"], m))
        for child in node.get("children", []):
            walk(child, m)

    for ni in js["scenes"][js.get("scene", 0)]["nodes"]:
        walk(ni, ident)

    P, N, UV, TRI, png = [], [], [], [], None
    index_fmt = {5121: "B", 5123: "H", 5125: "I"}
    for mesh_i, m in placed:
        for prim in js["meshes"][mesh_i]["primitives"]:
            if prim.get("mode", 4) != 4 or "indices" not in prim:
                continue
            att, base = prim["attributes"], len(P)
            pos_ = read(att["POSITION"], "f", 3)
            nor_ = read(att["NORMAL"], "f", 3) if "NORMAL" in att else [(0, 1, 0)] * len(pos_)
            uv_ = read(att["TEXCOORD_0"], "f", 2) if "TEXCOORD_0" in att else [(0, 0)] * len(pos_)
            for (x, y, z), (nx, ny, nz) in zip(pos_, nor_):
                P.append((m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13],
                          m[2] * x + m[6] * y + m[10] * z + m[14]))
                N.append((m[0] * nx + m[4] * ny + m[8] * nz, m[1] * nx + m[5] * ny + m[9] * nz,
                          m[2] * nx + m[6] * ny + m[10] * nz))
            UV.extend(uv_)
            idx = read(prim["indices"], index_fmt[js["accessors"][prim["indices"]]["componentType"]], 1)
            idx = [i[0] + base for i in idx]
            TRI.extend(zip(idx[0::3], idx[1::3], idx[2::3]))
            if png is None and "material" in prim:
                bc = js["materials"][prim["material"]].get("pbrMetallicRoughness", {}).get("baseColorTexture")
                if bc:
                    img = js["images"][js["textures"][bc["index"]]["source"]]
                    v = js["bufferViews"][img["bufferView"]]
                    s0 = binstart + v.get("byteOffset", 0)
                    png = data[s0:s0 + v["byteLength"]]
    if not P:
        raise ValueError("no triangle mesh found in the file")
    return P, N, UV, TRI, png


def load_ghost_model():
    """Find the .glb next to this script, build a display list from it. Returns None if anything fails."""
    global GHOST_STATUS
    here = os.path.dirname(os.path.abspath(__file__))
    path = None
    for folder in (os.path.join(here, "revenge"), here, os.getcwd()):   # only this exact file name is ever loaded
        if os.path.exists(os.path.join(folder, GHOST_MODEL_FILE)):
            path = os.path.join(folder, GHOST_MODEL_FILE)
            break
    if path is None:
        GHOST_STATUS = "Model not found: put %s in a 'revenge' folder next to the game" % GHOST_MODEL_FILE
        print(GHOST_STATUS)
        return None
    try:
        P, N, UV, TRI, png = parse_glb(path)
        ys = [p[1] for p in P]
        ymin, ymax = min(ys), max(ys)
        cx = (min(p[0] for p in P) + max(p[0] for p in P)) / 2
        cz = (min(p[2] for p in P) + max(p[2] for p in P)) / 2
        s = GHOST_HEIGHT / (ymax - ymin)

        tex = None
        if png and GHOST_USE_TEXTURE:
            surf = pygame.image.load(io.BytesIO(png)).convert_alpha()
            if surf.get_width() > GHOST_TEX_SIZE:
                surf = pygame.transform.smoothscale(surf, (GHOST_TEX_SIZE, GHOST_TEX_SIZE))
            w, h = surf.get_size()
            tex = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, tex)
            glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
            gluBuild2DMipmaps(GL_TEXTURE_2D, GL_RGBA, w, h, GL_RGBA, GL_UNSIGNED_BYTE,
                              pygame.image.tostring(surf, "RGBA", False))

        lst = glGenLists(1)
        glNewList(lst, GL_COMPILE)
        glBegin(GL_TRIANGLES)
        for tri in TRI:
            for vi in tri:
                x, y, z = P[vi]
                height = (y - ymin) * s
                fade = 1.0 if GHOST_HEM_FADE <= 0 else clamp(height / (GHOST_HEIGHT * GHOST_HEM_FADE), 0, 1) ** 0.6
                glColor4f(GHOST_TINT[0], GHOST_TINT[1], GHOST_TINT[2], fade)
                glNormal3f(*N[vi])
                glTexCoord2f(*UV[vi])
                glVertex3f((x - cx) * s, height, (z - cz) * s)
        glEnd()
        glEndList()

        extra = {}                                       # the same model in red (the false merchant) and white (the freed ones)
        for name, tint in (("red", (1.0, 0.10, 0.07)), ("white", (0.96, 0.98, 1.0))):
            lst2 = glGenLists(1)
            glNewList(lst2, GL_COMPILE)
            glBegin(GL_TRIANGLES)
            for tri in TRI:
                for vi in tri:
                    x, y, z = P[vi]
                    glColor4f(tint[0], tint[1], tint[2], 1.0)
                    glNormal3f(*N[vi])
                    glVertex3f((x - cx) * s, (y - ymin) * s, (z - cz) * s)
            glEnd()
            glEndList()
            extra[name] = lst2

        ex, ey, ez, gap = MODEL_EYE
        print("Loaded %s (%d triangles)" % (path, len(TRI)))
        return dict({"list": lst, "tex": tex, "eye": ((ex - cx) * s, (ey - ymin) * s, (ez - cz) * s, gap * s)}, **extra)
    except Exception as err:                              # never stop the game over a model problem
        GHOST_STATUS = "Model error: " + str(err)[:90]
        print(GHOST_STATUS)
        return None


GHOST_MODEL = load_ghost_model()


def draw_wraith_model(gx, gz, face, t, gy=0.0):
    glPushMatrix()
    glTranslatef(gx, gy + GHOST_HOVER + math.sin(t * 2.3) * 0.12, gz)
    glRotatef(math.degrees(face), 0, 1, 0)
    glRotatef(math.sin(t * 1.3) * 2.0, 0, 0, 1)           # a slow sway
    if GHOST_MODEL["tex"]:
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, GHOST_MODEL["tex"])
    glCallList(GHOST_MODEL["list"])
    glDisable(GL_TEXTURE_2D)
    glPopMatrix()


def sprite(p, size, color, alpha, r, u):
    s = size / 2
    glColor4f(color[0], color[1], color[2], alpha)
    glBegin(GL_QUADS)
    for tx, ty, sx, sy in ((0, 0, -1, -1), (1, 0, 1, -1), (1, 1, 1, 1), (0, 1, -1, 1)):
        glTexCoord2f(tx, ty)
        glVertex3f(p[0] + (r[0] * sx + u[0] * sy) * s, p[1] + (r[1] * sx + u[1] * sy) * s,
                   p[2] + (r[2] * sx + u[2] * sy) * s)
    glEnd()


FOGPUFFS = [[random.uniform(-80, 80), random.uniform(-80, 80), random.uniform(0.3, 2.0),
             random.uniform(7, 14), random.uniform(0.2, 0.8)] for _ in range(30)]


def lightning(t):
    """A rare flash of storm light. 0 = none, 1 = full."""
    p = (t + 6.0) % 13.0
    if p < 0.08:
        return 0.8
    if p < 0.14:
        return 0.1
    if p < 0.34:
        return 0.9 * (1 - (p - 0.14) / 0.2)
    return 0.0


def draw_atmosphere(eye, r, u, t):
    """Drifting ground mist and a pale moon smeared behind the clouds."""
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, SMOKE_TEX)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    for px_, pz_, py_, size, spd in FOGPUFFS:
        x = eye[0] + (px_ + t * spd - eye[0] + 40) % 80 - 40
        z = eye[2] + (pz_ + t * spd * 0.35 - eye[2] + 40) % 80 - 40
        d = math.hypot(x - eye[0], z - eye[2])
        a = clamp(1 - d / 38, 0, 1) * clamp((d - 3) / 8, 0, 1) * 0.11 * (1 - 0.85 * DAWN[0])
        sprite((x, py_, z), size, (0.32, 0.38, 0.5), a, r, u)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    glBindTexture(GL_TEXTURE_2D, GLOW_TEX)
    dw = DAWN[0]
    sprite((eye[0] - 60, 95, eye[2] - 250), 130, (0.5, 0.62, 0.9), 0.32 * (1 - dw), r, u)    # the moon behind the cloud
    sprite((eye[0] - 60, 95, eye[2] - 250), 30, (0.8, 0.88, 1.0), 0.35 * (1 - dw), r, u)
    if dw > 0:                                                                                # ...and then the sun
        sprite((eye[0] - 40, 70 + 40 * dw, eye[2] - 250), 150, (1.0, 0.82, 0.45), 0.45 * dw, r, u)
        sprite((eye[0] - 40, 70 + 40 * dw, eye[2] - 250), 55, (1.0, 0.97, 0.85), 0.95 * dw, r, u)
    glDisable(GL_TEXTURE_2D)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)


DAWN = [0.0]        # 0 = the dark kingdom, 1 = the sun has come back (only the ending changes this)


RAIN = [[random.uniform(-22, 22), random.uniform(0, 20), random.uniform(-22, 22)] for _ in range(900)]


def render_scene(eye, target, level, t, dt, glows=(), ghost=None, freed=0):
    """glows = list of (x, y, z, alpha, phase) for the blue flames."""
    dawn = DAWN[0]
    flash = lightning(t) * (1 - dawn)
    if dawn < 0.05:
        thunder_tick(t)
    fc = (FOG_COLOR[0] + flash * 0.16, FOG_COLOR[1] + flash * 0.19, FOG_COLOR[2] + flash * 0.27)
    fc = (lerp(fc[0], 0.70, dawn), lerp(fc[1], 0.84, dawn), lerp(fc[2], 0.98, dawn))
    glClearColor(fc[0], fc[1], fc[2], 1)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(65, W / H, 0.1, 400)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    gluLookAt(eye[0], eye[1], eye[2], target[0], target[1], target[2], 0, 1, 0)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDisable(GL_TEXTURE_2D)

    glEnable(GL_FOG)
    glFogi(GL_FOG_MODE, GL_EXP2)
    glFogfv(GL_FOG_COLOR, (*fc, 1.0))
    glFogf(GL_FOG_DENSITY, 2.0 / SIGHT[level] * (1 - 0.8 * dawn))
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)
    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glLightModeli(GL_LIGHT_MODEL_TWO_SIDE, GL_TRUE)
    glLightfv(GL_LIGHT0, GL_AMBIENT, (lerp(0.16, 0.30, dawn), lerp(0.18, 0.29, dawn), lerp(0.25, 0.25, dawn), 1))
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (lerp(0.12, 0.30, dawn) + flash * 0.25, lerp(0.13, 0.29, dawn) + flash * 0.28, lerp(0.18, 0.25, dawn) + flash * 0.38, 1))
    glLightfv(GL_LIGHT0, GL_DIFFUSE, (lerp(0.30, 0.85, dawn), lerp(0.36, 0.74, dawn), lerp(0.55, 0.52, dawn), 1))
    glLightfv(GL_LIGHT0, GL_POSITION, (0.3, 1.0, 0.2, 0.0))

    glEnable(GL_TEXTURE_2D)                               # muddy ground
    glBindTexture(GL_TEXTURE_2D, GROUND_TEX)
    glColor4f(1, 1, 1, 1)
    glNormal3f(0, 1, 0)
    if dawn > 0.01:                                       # in daylight the ground is cut into tiles so fog and light are even
        glBegin(GL_QUADS)
        for ix in range(-10, 10):
            for iz in range(-10, 10):
                for cx_, cz_ in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    gx0, gz0 = (ix + cx_) * 16, (iz + cz_) * 16
                    glTexCoord2f(gx0 / 8, gz0 / 8)
                    glVertex3f(gx0, 0, gz0)
        glEnd()
    else:
        glBegin(GL_QUADS)
        for gx0, gz0 in ((-160, -160), (-160, 160), (160, 160), (160, -160)):
            glTexCoord2f(gx0 / 8, gz0 / 8)
            glVertex3f(gx0, 0, gz0)
        glEnd()
    glDisable(GL_TEXTURE_2D)
    glDisable(GL_LIGHTING)
    glCallList(PATH_LIST)                                 # the old merchants' road
    glEnable(GL_LIGHTING)
    dcull = SIGHT[level] * 1.1 + 3 + CELL * 0.75          # only draw the forest patches near you
    for (ci, cj), lst in DETAIL_LIST.items():
        ccx, ccz = ci * CELL + CELL / 2, cj * CELL + CELL / 2
        if (ccx - eye[0]) ** 2 + (ccz - eye[2]) ** 2 <= dcull * dcull:
            glCallList(lst)

    glColor4f(0.42, 0.40, 0.46, 1)                        # dead trees
    cull = (SIGHT[level] * 1.1 + 3) ** 2
    for tx, tz, variant, scale, rot in TREES:
        if (tx - eye[0]) ** 2 + (tz - eye[2]) ** 2 > cull:
            continue
        glPushMatrix()
        glTranslatef(tx, 0, tz)
        glRotatef(rot, 0, 1, 0)
        glScalef(scale, scale, scale)
        glCallList(TREE_LISTS + variant)
        glPopMatrix()

    if ghost and GHOST_MODEL:
        draw_wraith_model(ghost[0], ghost[1], ghost[2], t)
    glDisable(GL_LIGHTING)

    if freed >= 7:
        draw_castle(1.0, True)
    elif freed > 0:
        draw_castle(0.9 * (freed / 7) ** 2, False)

    # rain: falls around the camera
    glEnable(GL_FOG)
    glColor4f(0.55, 0.65, 0.8, 0.35)
    glBegin(GL_LINES)
    for d in RAIN[: int((900 - level * 90) * (1 - clamp(dawn * 1.8, 0, 1)))]:
        d[1] -= 22 * dt
        if d[1] < 0:
            d[1] = 20
        for axis in (0, 2):
            if d[axis] - eye[axis] > 22:
                d[axis] -= 44
            elif d[axis] - eye[axis] < -22:
                d[axis] += 44
        glVertex3f(d[0], d[1], d[2])
        glVertex3f(d[0] - 0.05, d[1] + 0.7, d[2])
    glEnd()

    # glowing things (additive, no fog)
    glDisable(GL_FOG)
    f = vnorm(vsub(target, eye))
    r = vnorm(vcross(f, (0, 1, 0)))
    u = vcross(r, f)
    glDepthMask(GL_FALSE)
    draw_atmosphere(eye, r, u, t)
    if ghost and GHOST_MODEL is None:                      # fallback body, only if the model is missing
        glEnable(GL_TEXTURE_2D)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glBindTexture(GL_TEXTURE_2D, SMOKE_TEX)
        glEnable(GL_FOG)
        draw_smoke(ghost, f, r, u, t)
        glDisable(GL_FOG)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, GLOW_TEX)
    for x, y, z, a, ph in glows:
        flick = 0.85 + 0.15 * math.sin(t * 9 + ph)
        grow = 1.0 + 0.045 * math.hypot(x - eye[0], z - eye[2])      # bigger when far, so you can spot it
        sprite((x, y, z), 3.0 * grow, (0.25, 0.55, 1.0), a * 0.8 * flick, r, u)
        sprite((x, y, z), 0.8 * grow, (0.8, 0.93, 1.0), a * flick, r, u)
    if freed >= 7:
        sprite((0, 4, -92), 26, (0.3, 0.6, 1.0), 0.5 + 0.1 * math.sin(t * 2), r, u)   # beacon at the gate
    glDisable(GL_TEXTURE_2D)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDepthMask(GL_TRUE)


# ----------------------------------------------------------------------------- the flames
class Flame:
    """A merchant's soul. Hides in the fog, runs when seen, calms when caught, then rises."""

    def __init__(self, x, z):
        self.x, self.z, self.h, self.state = x, z, 1.4, "idle"
        self.ang = random.uniform(0, 6.28)
        self.t = random.uniform(0, 9)
        self.timer, self.fade, self.counted = 0.0, 1.0, False

    def update(self, dt, px, pz, sight, say):
        self.t += dt
        d = math.hypot(self.x - px, self.z - pz) or 1.0
        if self.state == "idle":
            self.ang += random.uniform(-2, 2) * dt
            self.x += math.cos(self.ang) * 1.2 * dt
            self.z += math.sin(self.ang) * 1.2 * dt
            if d < sight * 0.9:
                self.state = "flee"
                say(STAY)
        elif self.state == "flee":
            ux, uz = (self.x - px) / d, (self.z - pz) / d
            wob = math.sin(self.t * 3) * 0.5
            vx, vz = ux - uz * wob, uz + ux * wob
            m = math.hypot(vx, vz) or 1.0
            speed = 5.0 if d < 28 else 1.5
            self.x += vx / m * speed * dt
            self.z += vz / m * speed * dt
            if d < 1.8:
                self.state, self.timer = "caught", 0.0
                say(FEAR)
        elif self.state == "caught":
            self.timer += dt
            if self.timer > 1.8 or d > 9:                  # calmed (or he walked off): now it comes to him
                self.state, self.timer = ("come" if d <= 9 else "rise"), 0.0
        elif self.state == "come":
            self.timer += dt
            self.x += (px - self.x) / d * 2.5 * dt
            self.z += (pz - self.z) / d * 2.5 * dt
            if d < 1.0 or self.timer > 2.5 or d > 9:      # arrived, or he walked on: it rises either way
                self.state = "rise"
        elif self.state == "rise":
            self.h += 1.6 * dt
            self.fade -= dt * 0.45
            if self.fade <= 0:
                self.state = "gone"
        if self.state in ("idle", "flee"):
            self.x = clamp(self.x, -LIM + 2, LIM - 2)
            self.z = clamp(self.z, -80, LIM - 2)

    def glow(self, px, pz, sight):
        d = math.hypot(self.x - px, self.z - pz)
        if self.state in ("idle", "flee"):
            near = clamp((sight - d) / 5, 0, 1)          # clear at the edge of the fog
            far = clamp((sight * 1.9 - d) / (sight * 0.6), 0, 1) * 0.45   # a faint glimmer further out
            a = max(near, far)
        else:
            a = self.fade if self.state == "rise" else 1.0
        y = self.h + math.sin(self.t * 2) * 0.15
        return (self.x, y, self.z, a, self.t)


def spawn_flames():
    flames = []
    while len(flames) < 7:
        x, z = random.uniform(-60, 60), random.uniform(-70, 35)
        if math.hypot(x - START_POS[0], z - START_POS[1]) > 24 and \
                all(math.hypot(x - f.x, z - f.z) > 20 for f in flames):
            flames.append(Flame(x, z))
    return flames


# ----------------------------------------------------------------------------- minimap
MAP_W, MAP_H = 150, 177
SENSE = 45.0                                  # how far away the map can feel a lost spirit


def draw_minimap(px, pz, yaw, flames, t):
    """Top-right map: your road, the castle, you, and any spirit you are close enough to feel."""
    x0, y0 = W - MAP_W - 18, 18
    sx, sz = MAP_W / (2 * LIM), MAP_H / 165.0

    def m(x, z):
        return x0 + (clamp(x, -LIM, LIM) + LIM) * sx, y0 + (clamp(z, -90, 75) + 90) * sz

    begin2d()
    glDisable(GL_TEXTURE_2D)
    glColor4f(0.02, 0.03, 0.06, 0.6)
    glBegin(GL_QUADS)
    glVertex2f(x0, y0); glVertex2f(x0 + MAP_W, y0); glVertex2f(x0 + MAP_W, y0 + MAP_H); glVertex2f(x0, y0 + MAP_H)
    glEnd()
    glLineWidth(1.5)
    glColor4f(0.35, 0.45, 0.70, 0.8)
    glBegin(GL_LINE_LOOP)
    glVertex2f(x0, y0); glVertex2f(x0 + MAP_W, y0); glVertex2f(x0 + MAP_W, y0 + MAP_H); glVertex2f(x0, y0 + MAP_H)
    glEnd()
    glColor4f(0.50, 0.44, 0.36, 0.75)                      # the old road
    glBegin(GL_LINE_STRIP)
    for zz in range(75, -91, -5):
        glVertex2f(*m(path_x(zz), zz))
    glEnd()
    cx0, cy0 = m(-9, -90)
    cx1, cy1 = m(9, -82)
    glColor4f(0.62, 0.68, 0.85, 0.9)                       # the castle
    glBegin(GL_QUADS)
    glVertex2f(cx0, cy0); glVertex2f(cx1, cy0); glVertex2f(cx1, cy1); glVertex2f(cx0, cy1)
    glEnd()
    for f in flames:                                       # spirits, only when you are near enough
        if f.state == "gone":
            continue
        d = math.hypot(f.x - px, f.z - pz)
        a = 1.0 if f.state in ("caught", "come", "rise") else clamp((SENSE - d) / 15, 0, 1)
        if a <= 0:
            continue
        fx, fy = m(f.x, f.z)
        r = 3.5 + 1.2 * math.sin(t * 5 + f.t)
        glColor4f(0.35, 0.65, 1.0, a)
        glBegin(GL_QUADS)
        glVertex2f(fx, fy - r); glVertex2f(fx + r, fy); glVertex2f(fx, fy + r); glVertex2f(fx - r, fy)
        glEnd()
    ux, uz = -math.sin(yaw), -math.cos(yaw)                # you: a white arrow pointing the way you look
    qx, qy = m(px, pz)
    glColor4f(1, 1, 1, 1)
    glBegin(GL_TRIANGLES)
    glVertex2f(qx + ux * 8, qy + uz * 8)
    glVertex2f(qx - ux * 4 - uz * 4, qy - uz * 4 + ux * 4)
    glVertex2f(qx - ux * 4 + uz * 4, qy - uz * 4 - ux * 4)
    glEnd()
    glLineWidth(1.0)
    end2d()
    draw_text("MAP  (M)", F_HUD, (150, 170, 210), x0 + MAP_W / 2, y0 + MAP_H + 14)


# ----------------------------------------------------------------------------- level 1
def forest():
    px, pz = START_POS
    yaw, pitch, face, t = 0.0, -0.15, 0.0, 0.0
    keys_down = set()
    flames = spawn_flames()
    freed, fade_t = 0, None
    speech = Speech()
    show_map = True
    next_idle, sensed, started = 16.0, set(), False

    def say(line):
        speech.say(line, {"forest_fear": 4, "forest_stay": 3}.get(line[0], 1))

    pygame.mouse.set_visible(False)
    pygame.mouse.set_pos((W // 2, H // 2))
    pygame.mouse.get_rel()
    try:
        while True:
            dt = min(clock.tick(60) / 1000, 0.05)
            t += dt
            speech.update(dt)
            for e in pump():
                if e.type == pygame.KEYDOWN:
                    keys_down.add(e.scancode)                   # physical key position: any keyboard layout
                    if e.key == pygame.K_ESCAPE:
                        return "quit"
                    if e.key == pygame.K_m:
                        show_map = not show_map
                elif e.type == pygame.KEYUP:
                    keys_down.discard(e.scancode)

            def held(*codes):
                return 1 if any(c in keys_down for c in codes) else 0

            mx, my = pygame.mouse.get_rel()                     # mouse look; the cursor is re-centred each frame
            if mx or my:
                pygame.mouse.set_pos((W // 2, H // 2))
                pygame.mouse.get_rel()
            yaw -= mx * 0.003 + (held(pygame.KSCAN_RIGHT) - held(pygame.KSCAN_LEFT)) * 1.8 * dt
            pitch = clamp(pitch - my * 0.003 + (held(pygame.KSCAN_UP) - held(pygame.KSCAN_DOWN)) * 1.2 * dt, -0.9, 0.35)

            fx, fz = -math.sin(yaw), -math.cos(yaw)             # forward on the ground
            rx, rz = math.cos(yaw), -math.sin(yaw)              # right
            ahead = held(pygame.KSCAN_W) - held(pygame.KSCAN_S)
            side = held(pygame.KSCAN_D) - held(pygame.KSCAN_A)
            mvx, mvz = fx * ahead + rx * side, fz * ahead + rz * side
            n = math.hypot(mvx, mvz)
            if n > 0 and fade_t is None:
                mvx, mvz = mvx / n, mvz / n
                px = clamp(px + mvx * FOREST_SPEED * dt, -LIM, LIM)
                pz = clamp(pz + mvz * FOREST_SPEED * dt, -90, 75)
                want = math.atan2(mvx, mvz)
                diff = (want - face + math.pi) % (2 * math.pi) - math.pi
                face += diff * min(1.0, dt * 8)

            tgt = (mvx, mvz) if (n > 0 and fade_t is None) else (0.0, 0.0)
            GHOST_MOVE[0] += (tgt[0] - GHOST_MOVE[0]) * min(1.0, dt * 6)
            GHOST_MOVE[1] += (tgt[1] - GHOST_MOVE[1]) * min(1.0, dt * 6)

            if not started and t > 1.5:                         # he speaks as the forest begins
                started = True
                say(FOREST_START)
            elif not speech.busy() and fade_t is None:
                for f in flames:                                # and when a lost spirit is close by
                    if f.state == "idle" and id(f) not in sensed and math.hypot(f.x - px, f.z - pz) < 38:
                        sensed.add(id(f))
                        say(random.choice(FOREST_SENSE))
                        break
                else:
                    if t > next_idle:                           # otherwise he mutters while searching
                        next_idle = t + random.uniform(18, 30)
                        say(random.choice(FOREST_IDLE))
            level = min(freed, 7)
            sight = SIGHT[level]
            for f in flames:
                f.update(dt, px, pz, sight, say)
                if f.state == "gone" and not f.counted:
                    f.counted = True
                    freed += 1
                    if freed == 7:
                        speech.say(GATE_LINE, 2)
                    elif freed in FOREST_FREED:
                        speech.say(FOREST_FREED[freed], 2)
            level = min(freed, 7)

            if freed >= 7 and fade_t is None and pz < -86 and abs(px) < 8:
                fade_t = 0.0

            target = (px, 1.9, pz)
            dirv = (-math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch))
            eye = (target[0] - dirv[0] * 6.5, max(0.6, target[1] - dirv[1] * 6.5), target[2] - dirv[2] * 6.5)
            glows = [f.glow(px, pz, SIGHT[level]) for f in flames if f.state != "gone"]
            render_scene(eye, target, level, t, dt, glows, (px, pz, face, t), freed)

            draw_text(f"Souls freed: {freed} / 7", F_HUD, (120, 150, 200), 100, 26)
            if show_map:
                draw_minimap(px, pz, yaw, flames, t)
            if t < 10:
                draw_text("WASD = move     mouse or arrows = look     M = map     Esc = leave", F_HUD, (150, 170, 210), W // 2, 60)
            if GHOST_MODEL is None and GHOST_STATUS:
                for li, line in enumerate(GHOST_STATUS.split("\n")):
                    draw_text(line, F_HUD, (230, 130, 130), W // 2, 92 + li * 26)
            if speech.left > 0 and settings["subtitles"]:
                draw_subtitle(speech.text)
            if fade_t is not None:
                fade_t += dt
                fill_rect(0, 0, W, H, min(1.0, fade_t))
                if fade_t >= 1.0:
                    return "castle"
            pygame.display.flip()
    finally:
        pygame.mouse.set_visible(True)


# ----------------------------------------------------------------------------- level 2: inside the castle
# Two floors of stone halls (the castle above, the dungeon below) joined by one long staircase.
# Three merchants are locked in jails. A guiding wisp (one of the souls you freed) shows the way if you are lost.
def upload_texture(surf, wrap=GL_REPEAT):
    w, h = surf.get_size()
    tid = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tid)
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, wrap)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, wrap)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
    gluBuild2DMipmaps(GL_TEXTURE_2D, GL_RGB, w, h, GL_RGB, GL_UNSIGNED_BYTE,
                      pygame.image.tostring(surf, "RGB", False))
    return tid


def noise_surface(w, h, seed, base, layers, tint=(1.0, 0.92, 0.8)):
    """Layers of soft noise. layers = [(cells_x, cells_y, strength), ...]"""
    rnd = random.Random(seed)
    img = pygame.Surface((w, h), 0, 24)
    img.fill(base)
    for cx, cy, weight in layers:
        layer = pygame.Surface((cx, cy), 0, 24)
        for x in range(cx):
            for y in range(cy):
                v = rnd.randint(0, weight)
                layer.set_at((x, y), (int(v * tint[0]), int(v * tint[1]), int(v * tint[2])))
        img.blit(pygame.transform.smoothscale(layer, (w, h)), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return img


def make_stone_texture(kind="brick"):
    """Dark castle stone: staggered bricks (walls) or big square flagstones (floors)."""
    size, rnd = 256, random.Random(31 if kind == "brick" else 32)
    img = pygame.Surface((size, size), 0, 24)
    img.fill((22, 22, 26))
    bw, bh = (64, 32) if kind == "brick" else (128, 128)
    for row in range(size // bh):
        off = (bw // 2) if (row % 2 and kind == "brick") else 0
        for col in range(-1, size // bw + 1):
            v = rnd.randint(70, 112)
            tone = (v, int(v * 1.02), int(v * 1.1))
            rect = pygame.Rect(col * bw + off + 2, row * bh + 2, bw - 4, bh - 4)
            pygame.draw.rect(img, tone, rect)
            for _ in range(10):                                   # chips and speckle inside each stone
                px, py = rnd.randint(rect.left, rect.right), rnd.randint(rect.top, rect.bottom)
                d = rnd.randint(-18, 14)
                pygame.draw.rect(img, (clamp(v + d, 0, 255),) * 3, (px, py, rnd.randint(2, 7), rnd.randint(2, 5)))
    img.blit(noise_surface(size, size, 8, (0, 0, 0), ((8, 8, 26), (32, 32, 18), (128, 128, 12))), (0, 0),
             special_flags=pygame.BLEND_RGB_ADD)
    return upload_texture(img)


def grid_quad(o, uv, vv, n, nu=1, nv=1, sc=3.0):
    """A flat, lit, textured rectangle cut into nu x nv pieces (smaller pieces = better torch light).
    Texture coordinates come from world position, so neighbouring stones line up."""
    c = vcross(uv, vv)
    flip = (c[0] * n[0] + c[1] * n[1] + c[2] * n[2]) < 0
    ax = max(range(3), key=lambda i: abs(n[i]))
    ia, ib = [(2, 1), (0, 2), (0, 1)][ax]
    glNormal3f(*n)
    glBegin(GL_QUADS)
    for i in range(nu):
        for j in range(nv):
            pts = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if flip:
                pts.reverse()
            for a, b in pts:
                fu, fv = a / nu, b / nv
                p = (o[0] + uv[0] * fu + vv[0] * fv, o[1] + uv[1] * fu + vv[1] * fv, o[2] + uv[2] * fu + vv[2] * fv)
                glTexCoord2f(p[ia] / sc, p[ib] / sc)
                glVertex3f(*p)
    glEnd()


def box_tex(x0, y0, z0, x1, y1, z1, sc=3.0, bottom=False, tess=1):
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    sx, sy, sz = (max(1, int(dx / tess)), max(1, int(dy / tess)), max(1, int(dz / tess))) if tess > 1 else (1, 1, 1)
    grid_quad((x0, y0, z1), (dx, 0, 0), (0, dy, 0), (0, 0, 1), sx, sy, sc)      # front
    grid_quad((x0, y0, z0), (dx, 0, 0), (0, dy, 0), (0, 0, -1), sx, sy, sc)     # back
    grid_quad((x0, y0, z0), (0, 0, dz), (0, dy, 0), (-1, 0, 0), sz, sy, sc)     # left
    grid_quad((x1, y0, z0), (0, 0, dz), (0, dy, 0), (1, 0, 0), sz, sy, sc)      # right
    grid_quad((x0, y1, z0), (dx, 0, 0), (0, 0, dz), (0, 1, 0), sx, sz, sc)      # top
    if bottom:
        grid_quad((x0, y0, z0), (dx, 0, 0), (0, 0, dz), (0, -1, 0), sx, sz, sc)


def tapered(x0, x1, r0, r1, sides=8):
    """Cylinder lying along +x (used for logs and shafts)."""
    glPushMatrix()
    glTranslatef(x0, 0, 0)
    glRotatef(90, 0, 1, 0)
    gluCylinder(QUAD, r0, r1, x1 - x0, sides, 1)
    glPopMatrix()


CELL = 6.0                       # one maze cell, metres
GRID = 9                         # 9 x 9 cells per floor
FLOOR_H = 8.0                    # height of a floor; the dungeon floor sits this far below the hall floor
WALL_T = 0.8
STAIR_X, STAIR_Z, STAIR_LEN = 4, 2, 3          # the stairwell fills cells (4,2) (4,3) (4,4), going down towards +z
STAIR_Z0, STAIR_Z1 = STAIR_Z * CELL, (STAIR_Z + STAIR_LEN) * CELL
CASTLE_SPEED = 5.2                # a little slower than the forest, the halls are narrow
STONE_TEX = FLOOR_TEX = None      # made when the castle level starts
def edge(a, b):
    return (a, b) if a < b else (b, a)


class CastleMap:
    """The maze, its walls, torches and props, compiled into one display list per floor."""

    def __init__(self, rnd=None):
        rnd = rnd or random.Random()
        self.rnd = rnd
        self.stair = {(STAIR_X, STAIR_Z + i) for i in range(STAIR_LEN)}
        self.open = [set(), set()]
        for fl, start in ((0, (0, 0)), (1, (STAIR_X, STAIR_Z + STAIR_LEN))):
            self.carve(fl, start)
        self.open[0].add(edge((STAIR_X, STAIR_Z - 1), (STAIR_X, STAIR_Z)))
        self.open[1].add(edge((STAIR_X, STAIR_Z + STAIR_LEN - 1), (STAIR_X, STAIR_Z + STAIR_LEN)))
        for i in range(STAIR_LEN - 1):
            e = edge((STAIR_X, STAIR_Z + i), (STAIR_X, STAIR_Z + i + 1))
            self.open[0].add(e)
            self.open[1].add(e)
        self.place_goals()
        self.walls = [self.wall_boxes(0), self.wall_boxes(1)]
        self.torches = [self.place_torches(0), self.place_torches(1)]
        self.lists = [self.build_floor(0), self.build_floor(1)]

    # ---- maze generation
    def carve(self, fl, start):
        rnd, seen = self.rnd, set(self.stair)
        stack = [start]
        seen.add(start)
        while stack:
            c = stack[-1]
            nxt = [(c[0] + dx, c[1] + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
                   if 0 <= c[0] + dx < GRID and 0 <= c[1] + dz < GRID and (c[0] + dx, c[1] + dz) not in seen]
            if not nxt:
                stack.pop()
                continue
            n = rnd.choice(nxt)
            seen.add(n)
            self.open[fl].add(edge(c, n))
            stack.append(n)
        for x in range(GRID):                                    # a few extra doors, so it loops a little
            for z in range(GRID):
                for dx, dz in ((1, 0), (0, 1)):
                    n = (x + dx, z + dz)
                    if n[0] < GRID and n[1] < GRID and (x, z) not in self.stair and n not in self.stair \
                            and rnd.random() < 0.05:
                        self.open[fl].add(edge((x, z), n))

    def cell_exits(self, fl, c):
        out = []
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c[0] + dx, c[1] + dz)
            if edge(c, n) in self.open[fl]:
                out.append(n)
        return out

    def nbrs(self, node):
        if node[0] == "r":
            i = node[1]
            out = [("r", i - 1)] if i > 0 else [("c", 0, STAIR_X, STAIR_Z - 1)]
            out.append(("r", i + 1) if i < STAIR_LEN - 1 else ("c", 1, STAIR_X, STAIR_Z + STAIR_LEN))
            return out
        _, fl, x, z = node
        out = []
        for n in self.cell_exits(fl, (x, z)):
            out.append(("r", n[1] - STAIR_Z) if n in self.stair else ("c", fl, n[0], n[1]))
        return out

    def bfs(self, start, goals=None):
        dist, par, q = {start: 0}, {}, [start]
        for node in q:
            if goals and node in goals:
                path = [node]
                while path[-1] != start:
                    path.append(par[path[-1]])
                return list(reversed(path)), dist
            for n in self.nbrs(node):
                if n not in dist:
                    dist[n], par[n] = dist[node] + 1, node
                    q.append(n)
        return None, dist

    def place_goals(self):
        """Three jails (one in the hall, two in the dungeon) and the throne-room door, all at the ends of dead-end corridors."""
        def ranked(fl, origin):
            _, dist = self.bfs(("c", fl, origin[0], origin[1]))
            cells = [(n[2], n[3]) for n in dist if n[0] == "c" and n[1] == fl and (n[2], n[3]) != origin]
            ends = [c for c in cells if len(self.cell_exits(fl, c)) == 1]
            rest = [c for c in cells if c not in ends]
            key = lambda c: -dist[("c", fl, c[0], c[1])]
            return sorted(ends, key=key) + sorted(rest, key=key)

        def pick(order, taken, count):
            out = []
            for c in order:
                if all(abs(c[0] - o[0]) + abs(c[1] - o[1]) >= 3 for o in taken + out):
                    out.append(c)
                if len(out) == count:
                    break
            return out

        hall = ranked(0, (0, 0))
        dung = ranked(1, (STAIR_X, STAIR_Z + STAIR_LEN))
        throne, jail_h = pick(hall, [], 2)
        jail_d = pick(dung, [], 2)
        self.throne_cell = throne
        self.jail_cells = [(0, jail_h), (1, jail_d[0]), (1, jail_d[1])]
        self.throne_dir = self.far_wall(0, throne)
        self.start_cell = (0, 0)

    def far_wall(self, fl, c):
        ex = self.cell_exits(fl, c)
        if ex:
            return (c[0] - ex[0][0], c[1] - ex[0][1])             # direction away from the corridor
        return (0, -1)

    # ---- geometry
    def wall_rect(self, kind, a, b):
        """kind 'v': wall on the vertical line x=a*CELL for cell row b. kind 'h': horizontal line z=a*CELL, column b."""
        t = WALL_T / 2
        if kind == "v":
            return (a * CELL - t, b * CELL, a * CELL + t, (b + 1) * CELL)
        return (b * CELL, a * CELL - t, (b + 1) * CELL, a * CELL + t)

    def wall_edges(self, fl):
        out = []
        for x in range(GRID + 1):
            for z in range(GRID):
                if not (0 < x < GRID and edge((x - 1, z), (x, z)) in self.open[fl]):
                    out.append(("v", x, z))
        for z in range(GRID + 1):
            for x in range(GRID):
                if not (0 < z < GRID and edge((x, z - 1), (x, z)) in self.open[fl]):
                    out.append(("h", z, x))
        return out

    def vertex_pillars(self, fl):
        touch = set()
        for kind, a, b in self.wall_edges(fl):
            if kind == "v":
                touch.update({(a, b), (a, b + 1)})
            else:
                touch.update({(b, a), (b + 1, a)})
        return touch

    def wall_boxes(self, fl):
        boxes = [self.wall_rect(k, a, b) for k, a, b in self.wall_edges(fl)]
        for vx, vz in self.vertex_pillars(fl):
            p = 0.65
            boxes.append((vx * CELL - p, vz * CELL - p, vx * CELL + p, vz * CELL + p))
        return boxes

    def place_torches(self, fl):
        rnd, out = random.Random(fl * 99 + 5), []
        for k, a, b in self.wall_edges(fl):
            if rnd.random() > (0.30 if fl == 0 else 0.22):
                continue
            x0, z0, x1, z1 = self.wall_rect(k, a, b)
            side = rnd.choice((-1, 1))
            if k == "v":
                out.append((x0 + WALL_T / 2 + side * (WALL_T / 2 + 0.12), 3.6, (z0 + z1) / 2, side, 0))
            else:
                out.append(((x0 + x1) / 2, 3.6, z0 + WALL_T / 2 + side * (WALL_T / 2 + 0.12), 0, side))
        # always light the goals: two torches on the side walls of each jail and of the great door's alcove
        goals = [(c, self.far_wall(0, c)) for c in [self.throne_cell]] if fl == 0 else []
        for jfl, c in self.jail_cells:
            if jfl == fl:
                ex = self.cell_exits(fl, c)
                goals.append((c, (c[0] - ex[0][0], c[1] - ex[0][1]) if ex else (0, -1)))
        for c, (dx, dz) in goals:
            cx, cz = (c[0] + 0.5) * CELL, (c[1] + 0.5) * CELL
            off = CELL / 2 - WALL_T / 2 - 0.12
            for sgn in (-1, 1):
                if dx:                                            # corridor runs along x: side walls are north and south
                    out.append((cx + dx * 0.6, 3.6, cz + sgn * off, 0, -sgn))
                else:
                    out.append((cx + sgn * off, 3.6, cz + dz * 0.6, -sgn, 0))
        return out

    def floor_y(self, fl):
        return 0.0 if fl == 0 else -FLOOR_H

    def build_floor(self, fl):
        rnd = random.Random(fl * 31 + 3)
        y0, y1 = self.floor_y(fl), self.floor_y(fl) + FLOOR_H
        lst = glGenLists(1)
        glNewList(lst, GL_COMPILE)
        glEnable(GL_TEXTURE_2D)
        tone = (0.78, 0.8, 0.92) if fl == 0 else (0.55, 0.6, 0.62)
        # floors and ceilings, one tile per cell, cut small so torchlight pools on them
        glBindTexture(GL_TEXTURE_2D, FLOOR_TEX)
        glColor4f(*[c * 0.9 for c in tone], 1)
        for x in range(GRID):
            for z in range(GRID):
                if (x, z) in self.stair and fl == 0:
                    continue
                grid_quad((x * CELL, y0, z * CELL), (CELL, 0, 0), (0, 0, CELL), (0, 1, 0), 4, 4, 3.0)
        glColor4f(*[c * 0.7 for c in tone], 1)
        for x in range(GRID):
            for z in range(GRID):
                if (x, z) in self.stair and fl == 1:
                    continue
                grid_quad((x * CELL, y1, z * CELL), (CELL, 0, 0), (0, 0, CELL), (0, -1, 0), 4, 4, 3.0)
        # walls
        glBindTexture(GL_TEXTURE_2D, STONE_TEX)
        glColor4f(*tone, 1)
        t = WALL_T / 2
        for k, a, b in self.wall_edges(fl):
            x0, z0, x1, z1 = self.wall_rect(k, a, b)
            if k == "v":
                grid_quad((x0, y0, z0), (0, 0, CELL), (0, FLOOR_H, 0), (-1, 0, 0), 4, 5, 3.0)
                grid_quad((x1, y0, z0), (0, 0, CELL), (0, FLOOR_H, 0), (1, 0, 0), 4, 5, 3.0)
            else:
                grid_quad((x0, y0, z0), (CELL, 0, 0), (0, FLOOR_H, 0), (0, 0, -1), 4, 5, 3.0)
                grid_quad((x0, y0, z1), (CELL, 0, 0), (0, FLOOR_H, 0), (0, 0, 1), 4, 5, 3.0)
        for vx, vz in self.vertex_pillars(fl):                   # a pillar wherever walls meet
            p = 0.65
            box_tex(vx * CELL - p, y0, vz * CELL - p, vx * CELL + p, y1, vz * CELL + p, 3.0, tess=2)
            box_tex(vx * CELL - p - 0.2, y0, vz * CELL - p - 0.2, vx * CELL + p + 0.2, y0 + 0.5, vz * CELL + p + 0.2, 3.0)
            box_tex(vx * CELL - p - 0.2, y1 - 0.6, vz * CELL - p - 0.2, vx * CELL + p + 0.2, y1, vz * CELL + p + 0.2, 3.0)
        # ceiling beams
        glBindTexture(GL_TEXTURE_2D, BARK_TEX)
        glColor4f(0.55, 0.45, 0.4, 1)
        for x in range(GRID):
            for z in range(GRID):
                if (x, z) in self.stair:
                    continue
                cz = (z + 0.5) * CELL
                box_tex(x * CELL, y1 - 0.75, cz - 0.3, (x + 1) * CELL, y1 - 0.15, cz + 0.3, 1.0, tess=2)
        if fl == 1:
            self.build_stairs_into_list(y0)
        glDisable(GL_TEXTURE_2D)
        # banners in the hall, chains and bones in the dungeon
        for k, a, b in self.wall_edges(fl):
            if k == "v" and fl == 0 and 0 < a < GRID and rnd.random() < 0.10:
                side = rnd.choice((-1, 1))
                x0, z0, x1, z1 = self.wall_rect(k, a, b)
                glColor4f(*rnd.choice(((0.30, 0.03, 0.05, 1), (0.04, 0.04, 0.07, 1))))
                xx = x0 + WALL_T / 2 + side * (WALL_T / 2 + 0.04)
                grid_quad((xx, 2.4, z0 + CELL / 2 - 0.9), (0, 0, 1.8), (0, 4.4, 0), (side, 0, 0), 2, 6)
        if fl == 1:
            for _ in range(26):
                cx, cz = rnd.uniform(1, GRID * CELL - 1), rnd.uniform(1, GRID * CELL - 1)
                if (int(cx // CELL), int(cz // CELL)) in self.stair:
                    continue
                if rnd.random() < 0.5:                           # a hanging chain
                    glColor4f(0.12, 0.12, 0.14, 1)
                    glPushMatrix()
                    glTranslatef(cx, y1 - 0.2, cz)
                    glRotatef(90, 1, 0, 0)
                    gluCylinder(QUAD, 0.04, 0.04, rnd.uniform(2.5, 5.5), 5, 1)
                    glPopMatrix()
                else:                                            # bones and a skull
                    glColor4f(0.55, 0.52, 0.44, 1)
                    glPushMatrix()
                    glTranslatef(cx, y0 + 0.14, cz)
                    gluSphere(QUAD, 0.16, 8, 6)
                    for _ in range(4):
                        glPushMatrix()
                        glTranslatef(rnd.uniform(-0.5, 0.5), -0.1, rnd.uniform(-0.5, 0.5))
                        glRotatef(rnd.uniform(0, 360), 0, 1, 0)
                        tapered(0, rnd.uniform(0.3, 0.55), 0.035, 0.035, 5)
                        glPopMatrix()
                    glPopMatrix()
        for fl2, c in self.jail_cells:                           # straw on the floor of each jail
            if fl2 != fl:
                continue
            glColor4f(0.62, 0.50, 0.22, 1)
            glNormal3f(0, 1, 0)
            glBegin(GL_TRIANGLES)
            for _ in range(160):
                sx, sz = (c[0] + 0.5) * CELL + rnd.uniform(-2.2, 2.2), (c[1] + 0.5) * CELL + rnd.uniform(-2.2, 2.2)
                a = rnd.uniform(0, 6.28)
                glVertex3f(sx, y0 + 0.02, sz)
                glVertex3f(sx + math.cos(a) * 0.7, y0 + 0.03, sz + math.sin(a) * 0.7)
                glVertex3f(sx + math.cos(a + 0.2) * 0.7, y0 + 0.03, sz + math.sin(a + 0.2) * 0.7)
            glEnd()
        # iron brackets for every torch
        glColor4f(0.08, 0.08, 0.09, 1)
        for tx, ty, tz, sx, sz in self.torches[fl]:
            glPushMatrix()
            glTranslatef(tx, ty - 0.3 + y0, tz)
            glScalef(0.09, 0.45, 0.09)
            gluSphere(QUAD, 1, 5, 4)
            glPopMatrix()
            glPushMatrix()
            glTranslatef(tx + sx * 0.08, ty - 0.05 + y0, tz + sz * 0.08)
            glRotatef(-90, 1, 0, 0)
            gluCylinder(QUAD, 0.13, 0.08, 0.3, 7, 1)
            glPopMatrix()
        glEndList()
        return lst

    def build_stairs_into_list(self, y0):
        steps = 16
        run = (STAIR_Z1 - STAIR_Z0) / steps
        drop = FLOOR_H / steps
        xa, xb = STAIR_X * CELL + WALL_T / 2, (STAIR_X + 1) * CELL - WALL_T / 2
        glBindTexture(GL_TEXTURE_2D, FLOOR_TEX)
        glColor4f(0.7, 0.72, 0.8, 1)
        for i in range(steps):
            z = STAIR_Z0 + i * run
            top = -(i + 1) * drop
            grid_quad((xa, top, z), (xb - xa, 0, 0), (0, 0, run), (0, 1, 0), 4, 1, 3.0)
            grid_quad((xa, top - drop, z + run), (xb - xa, 0, 0), (0, drop, 0), (0, 0, 1), 4, 1, 3.0)
        grid_quad((xa, -drop, STAIR_Z0), (xb - xa, 0, 0), (0, drop, 0), (0, 0, 1), 4, 1, 3.0)

    # ---- queries
    def in_stairs(self, x, z):
        return STAIR_X * CELL <= x <= (STAIR_X + 1) * CELL and STAIR_Z0 <= z <= STAIR_Z1

    def ground(self, fl, x, z):
        if self.in_stairs(x, z):
            return -FLOOR_H * (z - STAIR_Z0) / (STAIR_Z1 - STAIR_Z0)
        return self.floor_y(fl)

    def node_at(self, fl, x, z):
        cx, cz = clamp(int(x // CELL), 0, GRID - 1), clamp(int(z // CELL), 0, GRID - 1)
        if (cx, cz) in self.stair:
            return ("r", cz - STAIR_Z)
        return ("c", fl, cx, cz)

    def node_pos(self, node):
        if node[0] == "r":
            z = (STAIR_Z + node[1] + 0.5) * CELL
            return ((STAIR_X + 0.5) * CELL, self.ground(0, (STAIR_X + 0.5) * CELL, z) + 2.4, z)
        _, fl, x, z = node
        return ((x + 0.5) * CELL, self.floor_y(fl) + 2.4, (z + 0.5) * CELL)


def blocked(boxes, x, z, r):
    for x0, z0, x1, z1 in boxes:
        if x0 - r < x < x1 + r and z0 - r < z < z1 + r:
            return True
    return False


def move_in_castle(boxes, px, pz, dx, dz, r=0.9):
    nx = px + dx
    if not blocked(boxes, nx, pz, r):
        px = nx
    nz = pz + dz
    if not blocked(boxes, px, nz, r):
        pz = nz
    return px, pz


class Jail:
    def __init__(self, cm, fl, cell):
        self.fl, self.cell = fl, cell
        self.cx, self.cz = (cell[0] + 0.5) * CELL, (cell[1] + 0.5) * CELL
        ex = cm.cell_exits(fl, cell)
        n = ex[0] if ex else (cell[0], cell[1] - 1)
        self.door_dir = (n[0] - cell[0], n[1] - cell[1])         # towards the corridor
        # the bars stand across the doorway, on the boundary between the jail and the corridor
        self.bx = (cell[0] + 0.5 + self.door_dir[0] * 0.5) * CELL
        self.bz = (cell[1] + 0.5 + self.door_dir[1] * 0.5) * CELL
        self.open_amt = 0.0
        self.opening = False
        self.entered = False
        self.flame = Flame(self.cx, self.cz)
        self.flame.state = "still"
        self.flame.h = 1.5
        gy = cm.floor_y(fl)
        self.gy = gy

    def rect(self):
        if self.door_dir[0]:
            return (self.bx - 0.15, self.bz - CELL / 2, self.bx + 0.15, self.bz + CELL / 2)
        return (self.bx - CELL / 2, self.bz - 0.15, self.bx + CELL / 2, self.bz + 0.15)

    def draw_bars(self):
        glColor4f(0.10, 0.10, 0.12, 1)
        lift = self.open_amt * 6.3
        for k in range(-7, 8):
            o = k * 0.36
            glPushMatrix()
            glTranslatef(self.bx + (0 if self.door_dir[0] else o), self.gy + lift,
                         self.bz + (o if self.door_dir[0] else 0))
            glRotatef(-90, 1, 0, 0)
            gluCylinder(QUAD, 0.045, 0.045, 5.4, 5, 1)
            glPopMatrix()
        for yy in (0.5, 2.8, 5.2):
            if self.door_dir[0]:
                box_tex(self.bx - 0.06, self.gy + lift + yy, self.bz - 2.7, self.bx + 0.06, self.gy + lift + yy + 0.12, self.bz + 2.7, 1.0)
            else:
                box_tex(self.bx - 2.7, self.gy + lift + yy, self.bz - 0.06, self.bx + 2.7, self.gy + lift + yy + 0.12, self.bz + 0.06, 1.0)


def draw_throne_door(cm, all_freed, t):
    """A huge double door at the far end of a dead-end corridor in the hall."""
    c, d = cm.throne_cell, cm.throne_dir
    cx, cz = (c[0] + 0.5) * CELL, (c[1] + 0.5) * CELL
    fx, fz = cx + d[0] * (CELL / 2 - WALL_T / 2 - 0.06), cz + d[1] * (CELL / 2 - WALL_T / 2 - 0.06)
    glPushMatrix()
    glTranslatef(fx, 0, fz)
    glRotatef(math.degrees(math.atan2(-d[0], -d[1])), 0, 1, 0)   # local +z points back into the cell
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, BARK_TEX)
    glColor4f(0.55, 0.42, 0.34, 1)
    for sx in (-1, 1):
        box_tex(min(sx * 0.03, sx * 2.1), 0, 0.0, max(sx * 0.03, sx * 2.1), 5.8, 0.28, 1.5, tess=2)
    glDisable(GL_TEXTURE_2D)
    glColor4f(0.07, 0.07, 0.08, 1)
    for yy in (1.0, 2.9, 4.8):
        box_tex(-2.1, yy, 0.28, 2.1, yy + 0.22, 0.36, 1.0)
    for yy in (1.0, 2.9, 4.8):
        for sx in (-1.5, 1.5):
            glPushMatrix(); glTranslatef(sx, yy + 0.11, 0.38); gluSphere(QUAD, 0.12, 6, 4); glPopMatrix()
    glPopMatrix()
    return fx, fz


def draw_throne_glow(cm, all_freed, t, r, u, eye):
    c, d = cm.throne_cell, cm.throne_dir
    cx, cz = (c[0] + 0.5) * CELL, (c[1] + 0.5) * CELL
    fx, fz = cx + d[0] * (CELL / 2 - 0.5), cz + d[1] * (CELL / 2 - 0.5)
    col = (0.3, 0.6, 1.0) if all_freed else (0.85, 0.12, 0.1)
    near = clamp((math.hypot(eye[0] - fx, eye[2] - fz) - 1.5) / 4.0, 0, 1)      # never wash out the screen up close
    sprite((fx, 3.0, fz), 5.0, col, (0.40 + 0.08 * math.sin(t * 2.5)) * near, r, u)


def lit_castle_scene(eye, target, t, cm, fl, px, pz, gy, face, jails, glows, ghost_on=True, wisp=None, all_freed=False):
    """Draws the whole interior with torchlight."""
    glClearColor(0.008, 0.01, 0.016, 1)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(68, W / H, 0.1, 160)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    gluLookAt(eye[0], eye[1], eye[2], target[0], target[1], target[2], 0, 1, 0)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glEnable(GL_NORMALIZE)
    glEnable(GL_FOG)
    glFogi(GL_FOG_MODE, GL_EXP2)
    glFogfv(GL_FOG_COLOR, (0.008, 0.01, 0.016, 1.0))
    glFogf(GL_FOG_DENSITY, 0.032)
    f = vnorm(vsub(target, eye))
    r = vnorm(vcross(f, (0, 1, 0)))
    u = vcross(r, f)

    glEnable(GL_LIGHTING)
    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glLightModeli(GL_LIGHT_MODEL_TWO_SIDE, GL_TRUE)
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (0.085, 0.09, 0.12, 1))
    glDisable(GL_LIGHT0)
    # light 1: the ghost's own cold glow
    glEnable(GL_LIGHT1)
    glLightfv(GL_LIGHT1, GL_POSITION, (px, gy + 2.4, pz, 1))
    glLightfv(GL_LIGHT1, GL_AMBIENT, (0, 0, 0, 1))
    glLightfv(GL_LIGHT1, GL_DIFFUSE, (0.38, 0.48, 0.85, 1))
    glLightf(GL_LIGHT1, GL_CONSTANT_ATTENUATION, 1.0)
    glLightf(GL_LIGHT1, GL_LINEAR_ATTENUATION, 0.0)
    glLightf(GL_LIGHT1, GL_QUADRATIC_ATTENUATION, 0.035)
    # lights 2-5: the nearest wall torches, flickering
    near = []
    for tfl in (0, 1):
        for tx, ty, tz, sx, sz in cm.torches[tfl]:
            ty2 = ty + cm.floor_y(tfl)
            near.append(((tx - px) ** 2 + (tz - pz) ** 2 + (ty2 - gy - 2) ** 2, tx, ty2, tz, sx, sz))
    near.sort()
    for k in range(4):
        L = GL_LIGHT2 + k
        if k < len(near):
            d2, tx, ty, tz, sx, sz = near[k]
            fl_k = 0.82 + 0.18 * math.sin(t * 11 + tx * 3.1 + tz) + 0.06 * math.sin(t * 23 + tz)
            glEnable(L)
            glLightfv(L, GL_POSITION, (tx + sx * 0.5, ty + 0.3, tz + sz * 0.5, 1))
            glLightfv(L, GL_AMBIENT, (0, 0, 0, 1))
            glLightfv(L, GL_DIFFUSE, (1.5 * fl_k, 0.78 * fl_k, 0.32 * fl_k, 1))
            glLightf(L, GL_CONSTANT_ATTENUATION, 1.0)
            glLightf(L, GL_LINEAR_ATTENUATION, 0.02)
            glLightf(L, GL_QUADRATIC_ATTENUATION, 0.045)
        else:
            glDisable(L)
    # light 6: the glow of a spirit in a cell
    for jl in jails:
        if jl.flame.state not in ("gone",) and abs(jl.cx - px) < 16 and abs(jl.cz - pz) < 16 and jl.fl == fl:
            glEnable(GL_LIGHT6)
            glLightfv(GL_LIGHT6, GL_POSITION, (jl.cx, jl.gy + 2.0, jl.cz, 1))
            glLightfv(GL_LIGHT6, GL_AMBIENT, (0, 0, 0, 1))
            glLightfv(GL_LIGHT6, GL_DIFFUSE, (0.2, 0.45, 1.1, 1))
            glLightf(GL_LIGHT6, GL_CONSTANT_ATTENUATION, 1.0)
            glLightf(GL_LIGHT6, GL_LINEAR_ATTENUATION, 0.0)
            glLightf(GL_LIGHT6, GL_QUADRATIC_ATTENUATION, 0.06)
            break
    else:
        glDisable(GL_LIGHT6)

    glCallList(cm.lists[0])
    glCallList(cm.lists[1])
    glEnable(GL_TEXTURE_2D)
    for jl in jails:
        jl.draw_bars()
    glDisable(GL_TEXTURE_2D)
    draw_throne_door(cm, all_freed, t)
    if ghost_on and GHOST_MODEL:
        draw_wraith_model(px, pz, face, t, gy)
    glDisable(GL_LIGHTING)

    # glowing things: torch fire, spirits, the guiding wisp
    glDepthMask(GL_FALSE)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, GLOW_TEX)
    for tfl in (0, 1):
        for tx, ty, tz, sx, sz in cm.torches[tfl]:
            if abs(tx - px) > 40 or abs(tz - pz) > 40:
                continue
            fy = ty + cm.floor_y(tfl) + 0.45
            if abs(fy - gy) > 12:
                continue
            fk = 0.85 + 0.15 * math.sin(t * 13 + tx * 2.3 + tz * 1.7)
            ox, oz = tx + sx * 0.14, tz + sz * 0.14
            sprite((ox, fy, oz), 2.4 * fk, (1.0, 0.45, 0.12), 0.55 * fk, r, u)
            sprite((ox, fy + 0.05, oz), 0.7, (1.0, 0.85, 0.5), 0.9 * fk, r, u)
    draw_throne_glow(cm, all_freed, t, r, u, eye)
    for x, y, z, a, ph in glows:
        flick = 0.85 + 0.15 * math.sin(t * 9 + ph)
        sprite((x, y, z), 3.0, (0.25, 0.55, 1.0), a * 0.8 * flick, r, u)
        sprite((x, y, z), 0.8, (0.8, 0.93, 1.0), a * flick, r, u)
    if wisp:
        wx, wy, wz, wa = wisp
        sprite((wx, wy, wz), 2.2, (0.3, 0.7, 1.0), wa * 0.7, r, u)
        sprite((wx, wy, wz), 0.6, (0.9, 1.0, 1.0), wa, r, u)
    glDisable(GL_TEXTURE_2D)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDepthMask(GL_TRUE)




def draw_castle_map(cm, fl, visited, vstairs, px, pz, yaw, jails, freed_all, t):
    """Top-right map of the halls you have walked. M hides it."""
    cs = 15
    mw = GRID * cs
    x0, y0 = W - mw - 18, 18

    def cell(x, z):
        return x0 + x * cs, y0 + z * cs

    begin2d()
    glDisable(GL_TEXTURE_2D)
    glColor4f(0.02, 0.03, 0.06, 0.65)
    glBegin(GL_QUADS)
    glVertex2f(x0 - 4, y0 - 4); glVertex2f(x0 + mw + 4, y0 - 4); glVertex2f(x0 + mw + 4, y0 + mw + 4); glVertex2f(x0 - 4, y0 + mw + 4)
    glEnd()
    seen = set(visited[fl]) | {(STAIR_X, STAIR_Z + i) for i in vstairs}
    glBegin(GL_QUADS)
    for (x, z) in seen:
        stair = (x, z) in cm.stair
        glColor4f(*((0.42, 0.34, 0.18, 0.9) if stair else (0.09, 0.13, 0.24, 0.9)))
        ax, ay = cell(x, z)
        glVertex2f(ax, ay); glVertex2f(ax + cs, ay); glVertex2f(ax + cs, ay + cs); glVertex2f(ax, ay + cs)
    glEnd()
    glLineWidth(1.5)
    glColor4f(0.55, 0.65, 0.92, 0.9)
    glBegin(GL_LINES)
    for (x, z) in seen:
        ax, ay = cell(x, z)
        for dx, dz, p, q in ((1, 0, (ax + cs, ay), (ax + cs, ay + cs)), (-1, 0, (ax, ay), (ax, ay + cs)),
                             (0, 1, (ax, ay + cs), (ax + cs, ay + cs)), (0, -1, (ax, ay), (ax + cs, ay))):
            if edge((x, z), (x + dx, z + dz)) not in cm.open[fl]:
                glVertex2f(*p); glVertex2f(*q)
    glEnd()
    for jl in jails:                                       # a soul you are close enough to feel, or whose cell you know
        if jl.fl != fl or jl.flame.state == "gone":
            continue
        near = math.hypot(jl.cx - px, jl.cz - pz) < 22
        if near or jl.cell in visited[fl]:
            ax, ay = cell(*jl.cell)
            ax, ay, r = ax + cs / 2, ay + cs / 2, 3.2 + 1.0 * math.sin(t * 5)
            glColor4f(0.35, 0.65, 1.0, 1.0)
            glBegin(GL_QUADS)
            glVertex2f(ax, ay - r); glVertex2f(ax + r, ay); glVertex2f(ax, ay + r); glVertex2f(ax - r, ay)
            glEnd()
    if fl == 0 and cm.throne_cell in visited[0]:             # the great door
        ax, ay = cell(*cm.throne_cell)
        glColor4f(*((0.3, 0.6, 1.0, 1) if freed_all else (0.9, 0.15, 0.12, 1)))
        glBegin(GL_QUADS)
        glVertex2f(ax + 4, ay + 4); glVertex2f(ax + cs - 4, ay + 4); glVertex2f(ax + cs - 4, ay + cs - 4); glVertex2f(ax + 4, ay + cs - 4)
        glEnd()
    ux, uz = -math.sin(yaw), -math.cos(yaw)
    qx, qy = x0 + px / CELL * cs, y0 + pz / CELL * cs
    qx, qy = clamp(qx, x0, x0 + mw), clamp(qy, y0, y0 + mw)
    glColor4f(1, 1, 1, 1)
    glBegin(GL_TRIANGLES)
    glVertex2f(qx + ux * 7, qy + uz * 7)
    glVertex2f(qx - ux * 3.5 - uz * 3.5, qy - uz * 3.5 + ux * 3.5)
    glVertex2f(qx - ux * 3.5 + uz * 3.5, qy - uz * 3.5 - ux * 3.5)
    glEnd()
    glLineWidth(1.0)
    end2d()
    draw_text("MAP  (M)  -  " + ("dungeon" if fl == 1 else "castle"), F_HUD, (150, 170, 210), x0 + mw / 2, y0 + mw + 16)


def castle_level(rnd=None):
    """Level 2. Returns 'throne' when the great door is opened, or 'quit'."""
    global STONE_TEX, FLOOR_TEX
    if STONE_TEX is None:
        STONE_TEX, FLOOR_TEX = make_stone_texture("brick"), make_stone_texture("flag")
    clear_black()
    draw_text("...", F_TEXT, (140, 150, 180), W // 2, H // 2)
    pygame.display.flip()
    cm = CastleMap(rnd)
    jails = [Jail(cm, fl, c) for fl, c in cm.jail_cells]
    px, pz = (cm.start_cell[0] + 0.5) * CELL, (cm.start_cell[1] + 0.5) * CELL
    fl = 0
    t, pitch = 0.0, -0.12
    first = cm.cell_exits(0, cm.start_cell)[0]                   # start out facing the open corridor
    ddx, ddz = first[0] - cm.start_cell[0], first[1] - cm.start_cell[1]
    yaw, face = math.atan2(-ddx, -ddz), math.atan2(ddx, ddz)
    px, pz = (first[0] + 0.5) * CELL, (first[1] + 0.5) * CELL      # one cell in, so the camera has room behind him
    keys_down = set()
    speech = Speech()
    freed, idle_t, shut_cd = 0, 0.0, 0.0
    wisp_pos, fade_in, fade_t = None, 1.0, None
    visited, vstairs = [set(), set()], set()
    show_map, next_idle, sensed, said_stairs = True, 30.0, set(), False
    for line in CASTLE_START:                                  # the first thing he says in the dark
        speech.say(line, 1)

    def say(line, prio=1):
        speech.say(line, prio)

    pygame.mouse.set_visible(False)
    pygame.mouse.set_pos((W // 2, H // 2))
    pygame.mouse.get_rel()
    try:
        while True:
            dt = min(clock.tick(60) / 1000, 0.05)
            t += dt
            idle_t += dt
            shut_cd = max(0.0, shut_cd - dt)
            speech.update(dt)
            for e in pump():
                if e.type == pygame.KEYDOWN:
                    keys_down.add(e.scancode)
                    if e.key == pygame.K_ESCAPE:
                        return "quit"
                    if e.key == pygame.K_m:
                        show_map = not show_map
                elif e.type == pygame.KEYUP:
                    keys_down.discard(e.scancode)

            def held(*codes):
                return 1 if any(c in keys_down for c in codes) else 0

            mx, my = pygame.mouse.get_rel()
            if mx or my:
                pygame.mouse.set_pos((W // 2, H // 2))
                pygame.mouse.get_rel()
            yaw -= mx * 0.003 + (held(pygame.KSCAN_RIGHT) - held(pygame.KSCAN_LEFT)) * 1.8 * dt
            pitch = clamp(pitch - my * 0.003 + (held(pygame.KSCAN_UP) - held(pygame.KSCAN_DOWN)) * 1.2 * dt, -0.8, 0.35)

            fx, fz = -math.sin(yaw), -math.cos(yaw)
            rx, rz = math.cos(yaw), -math.sin(yaw)
            ahead = held(pygame.KSCAN_W) - held(pygame.KSCAN_S)
            side = held(pygame.KSCAN_D) - held(pygame.KSCAN_A)
            mvx, mvz = fx * ahead + rx * side, fz * ahead + rz * side
            n = math.hypot(mvx, mvz)
            walls = cm.walls[fl] + [jl.rect() for jl in jails if jl.fl == fl and jl.open_amt < 0.85]
            if n > 0 and fade_t is None:
                mvx, mvz = mvx / n, mvz / n
                px, pz = move_in_castle(walls, px, pz, mvx * CASTLE_SPEED * dt, mvz * CASTLE_SPEED * dt)
                face += ((math.atan2(mvx, mvz) - face + math.pi) % (2 * math.pi) - math.pi) * min(1.0, dt * 8)
            tgt = (mvx, mvz) if (n > 0 and fade_t is None) else (0.0, 0.0)
            GHOST_MOVE[0] += (tgt[0] - GHOST_MOVE[0]) * min(1.0, dt * 6)
            GHOST_MOVE[1] += (tgt[1] - GHOST_MOVE[1]) * min(1.0, dt * 6)

            gy = cm.ground(fl, px, pz)
            if cm.in_stairs(px, pz):
                fl = 0 if gy > -FLOOR_H / 2 else 1                  # which floor's walls apply on the stairs
                vstairs.add(clamp(int(pz // CELL) - STAIR_Z, 0, STAIR_LEN - 1))
                if fl == 1 and not said_stairs:
                    said_stairs = True
                    say(CASTLE_STAIRS, 3)
            node = cm.node_at(fl, px, pz)
            if node[0] == "c":                                      # remember where he has walked, for the map
                cc = (node[2], node[3])
                visited[fl].add(cc)
                for nb in cm.cell_exits(fl, cc):
                    if nb not in cm.stair:
                        visited[fl].add(nb)

            # jails: the bars lift as you come near; stepping into the cell frees the soul
            for jl in jails:
                if jl.fl != fl or jl.flame.state == "gone":
                    continue
                d = math.hypot(px - jl.bx, pz - jl.bz)
                if d < 5.5:
                    jl.opening = True
                jl.open_amt = clamp(jl.open_amt + (dt * 0.8 if jl.opening else 0), 0, 1)
                if d < 15 and id(jl) not in sensed and jl.flame.state == "still" and not speech.busy():
                    sensed.add(id(jl))
                    say(random.choice(CASTLE_SENSE), 1)
                inside = abs(px - jl.cx) < CELL / 2 - 0.6 and abs(pz - jl.cz) < CELL / 2 - 0.6
                if inside and not jl.entered:
                    jl.entered = True
                    jl.flame.state, jl.flame.timer = "caught", 0.0
                    say(JAIL_LINE, 4)
            for jl in jails:
                if jl.flame.state == "still":
                    jl.flame.t += dt
                elif jl.flame.state != "gone":
                    jl.flame.update(dt, px, pz, 99, say)
                if jl.flame.state == "gone" and not jl.flame.counted:
                    jl.flame.counted = True
                    freed += 1
                    idle_t = 0.0
                    wisp_pos = None
                    say(CASTLE_FREED[freed], 2)

            if not speech.busy() and fade_t is None and t > next_idle:   # he mutters while wandering
                next_idle = t + random.uniform(26, 40)
                say(random.choice(CASTLE_IDLE), 1)

            # the great door
            tcx, tcz = (cm.throne_cell[0] + 0.5) * CELL, (cm.throne_cell[1] + 0.5) * CELL
            dxs, dzs = cm.throne_dir
            door_x, door_z = tcx + dxs * (CELL / 2 - 0.5), tcz + dzs * (CELL / 2 - 0.5)
            if fl == 0 and fade_t is None and math.hypot(px - door_x, pz - door_z) < 3.6:
                if freed >= 3:
                    fade_t = 0.0
                    say(CASTLE_DOOR_OPEN, 4)
                elif shut_cd <= 0:
                    say(CASTLE_DOOR_SHUT, 3)
                    shut_cd = 12.0

            # the guiding wisp: one of the freed souls appears if he has wandered a long while
            wisp = None
            if idle_t > 35 and fade_t is None:
                goals = {("c", j.fl, j.cell[0], j.cell[1]) for j in jails if j.flame.state == "still"}
                if not goals:
                    goals = {("c", 0, cm.throne_cell[0], cm.throne_cell[1])}
                path, _ = cm.bfs(node, goals)
                if path and len(path) > 1:
                    tx, ty, tz = cm.node_pos(path[min(2, len(path) - 1)])
                    if wisp_pos is None:
                        wisp_pos = [px, gy + 2.4, pz]
                    for i, tv in enumerate((tx, ty, tz)):
                        wisp_pos[i] += (tv - wisp_pos[i]) * min(1.0, dt * 1.6)
                    wisp = (wisp_pos[0], wisp_pos[1] + math.sin(t * 3) * 0.2, wisp_pos[2], clamp((idle_t - 35) / 3, 0, 0.95))

            # camera: behind the ghost, pulled in so it never goes through a wall
            target = (px, gy + 1.9, pz)
            dirv = (-math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch))
            dist, s = 4.8, 0.0
            while s < dist:
                s += 0.25
                if blocked(walls, target[0] - dirv[0] * s, target[2] - dirv[2] * s, 0.45):
                    dist = max(1.4, s - 0.5)
                    break
            ey = clamp(target[1] - dirv[1] * dist, gy + 0.6, gy + FLOOR_H - 0.7)
            eye = (target[0] - dirv[0] * dist, ey, target[2] - dirv[2] * dist)

            glows = []
            for jl in jails:
                if jl.flame.state != "gone":
                    g = jl.flame.glow(px, pz, 99)
                    glows.append((g[0], g[1] + jl.gy, g[2], g[3], g[4]))
            lit_castle_scene(eye, target, t, cm, fl, px, pz, gy, face, jails, glows, True, wisp, freed >= 3)

            draw_text(f"Souls freed: {freed} / 3", F_HUD, (120, 150, 200), 100, 26)
            if show_map:
                draw_castle_map(cm, fl, visited, vstairs, px, pz, yaw, jails, freed >= 3, t)
            if t < 12:
                draw_text("WASD = move     mouse or arrows = look     M = map     Esc = leave", F_HUD, (150, 170, 210), W // 2, 60)
            if speech.left > 0 and settings["subtitles"]:
                draw_subtitle(speech.text)
            if fade_in > 0:
                fade_in = max(0.0, fade_in - dt * 0.7)
                fill_rect(0, 0, W, H, fade_in)
            if fade_t is not None:
                fade_t += dt
                fill_rect(0, 0, W, H, min(1.0, fade_t))
                if fade_t >= 1.0:
                    return "throne"
            pygame.display.flip()
    finally:
        pygame.mouse.set_visible(True)



# ----------------------------------------------------------------------------- level 3: the king's chair
# The hall of King Arthur, who is only bones now. The red wraith (the false merchant) holds the last piece of
# your soul. The ten freed merchants return as white ghosts (the same model, white) and help from the walls.
ROOM_X, ROOM_Z0, ROOM_Z1, ROOM_H = 21.0, -36.0, 24.0, 20.0      # the hall
ARENA_X, ARENA_Z0, ARENA_Z1 = 19.4, -23.5, 22.0                  # where the fight happens
PILLARS = [(sx * 13.0, z) for sx in (-1, 1) for z in (-18.0, -6.0, 6.0, 18.0)]
PILLAR_R = 1.35
BOSS_MAX_HP, PLAYER_MAX_HP = 200.0, 5
PLAYER_SPEED, DASH_SPEED = 5.4, 19.0

THRONE_LINES = [
    ("throne_1", "The king's chair... and King Arthur naught but bones upon it. Dead these many years."),
    ("throne_2", "Thou... the one who brought this upon us all."),
    ("boss_1", "Need this? Come and take it."),
    ("spirit_1", "Fear not, merchant, we came here to help."),
]
BOSS_P2 = ("boss_p2", "Thou art but a shade! I shall snuff thee out!")
BOSS_P3 = ("boss_p3", "I will not be undone by the dead!")
END_SOUL = ("end_soul", "My own soul... returned to me at last.")
END_BYE = ("end_bye", "Goodbye to this world. I am ending this.")
SPIRIT_CHEER = ["Thou canst do this, old friend.", "Strike now, he falters!", "We are with thee, merchant.",
                "Do not yield!", "His flame doth shrink!", "For every one of us!"]
SPIRIT_WARN = {"orbs": "Flames come! Take heed!", "dash": "He chargeth! Away!", "rain": "The floor burneth! Move!"}
ATTACK_BARK = "Die, you evil! Go with that king to hell!"
SPEAKER_COLORS = {"boss": (255, 120, 108), "spirit": (205, 228, 255)}

RED_GLOW, WHITE_GLOW = (0.55, 0.07, 0.04), (0.30, 0.33, 0.42)
THRONE_WINDOWS = []


def ensure_stone():
    global STONE_TEX, FLOOR_TEX
    if STONE_TEX is None:
        STONE_TEX, FLOOR_TEX = make_stone_texture("brick"), make_stone_texture("flag")


def bone(p0, p1, r, sides=6):
    """A cylinder between two points."""
    d = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    ln = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) or 1.0
    glPushMatrix()
    glTranslatef(*p0)
    ax = (-d[1], d[0], 0.0)                                  # axis = z cross d
    ang = math.degrees(math.acos(clamp(d[2] / ln, -1, 1)))
    if abs(ax[0]) + abs(ax[1]) > 1e-6:
        glRotatef(ang, *ax)
    elif d[2] < 0:
        glRotatef(180, 1, 0, 0)
    gluCylinder(QUAD, r, r, ln, sides, 1)
    glPopMatrix()


def pointed_window(x, y, z, w, h, nx):
    """A tall pointed window in a side wall (nx = +1 for the left wall, -1 for the right)."""
    pts = [(x, y, z - w / 2), (x, y, z + w / 2), (x, y + h, z + w / 2), (x, y + h + w * 0.9, z), (x, y + h, z - w / 2)]
    THRONE_WINDOWS.append([(p[0] + nx * 0.05, p[1], p[2]) for p in pts])
    glDisable(GL_TEXTURE_2D)
    glColor4f(0.01, 0.01, 0.02, 1)
    glNormal3f(nx, 0, 0)
    glBegin(GL_POLYGON)
    for p in pts:
        glVertex3f(p[0] + nx * 0.02, p[1], p[2])
    glEnd()
    glEnable(GL_TEXTURE_2D)


def build_throne_room():
    THRONE_WINDOWS.clear()
    lst = glGenLists(1)
    glNewList(lst, GL_COMPILE)
    glEnable(GL_TEXTURE_2D)
    L = ROOM_Z1 - ROOM_Z0
    nz, nx = int(L / 2.0), int(2 * ROOM_X / 2.0)
    glBindTexture(GL_TEXTURE_2D, FLOOR_TEX)                       # floor, ceiling
    glColor4f(0.60, 0.62, 0.72, 1)
    grid_quad((-ROOM_X, 0, ROOM_Z0), (2 * ROOM_X, 0, 0), (0, 0, L), (0, 1, 0), nx, nz, 3.0)
    glColor4f(0.36, 0.37, 0.44, 1)
    grid_quad((-ROOM_X, ROOM_H, ROOM_Z0), (2 * ROOM_X, 0, 0), (0, 0, L), (0, -1, 0), nx, nz, 3.0)
    glBindTexture(GL_TEXTURE_2D, STONE_TEX)                       # walls
    glColor4f(0.70, 0.72, 0.84, 1)
    grid_quad((-ROOM_X, 0, ROOM_Z0), (0, 0, L), (0, ROOM_H, 0), (1, 0, 0), nz, 10, 3.0)
    grid_quad((ROOM_X, 0, ROOM_Z0), (0, 0, L), (0, ROOM_H, 0), (-1, 0, 0), nz, 10, 3.0)
    grid_quad((-ROOM_X, 0, ROOM_Z0), (2 * ROOM_X, 0, 0), (0, ROOM_H, 0), (0, 0, 1), nx, 10, 3.0)
    grid_quad((-ROOM_X, 0, ROOM_Z1), (2 * ROOM_X, 0, 0), (0, ROOM_H, 0), (0, 0, -1), nx, 10, 3.0)
    for px_, pz_ in PILLARS:                                      # pillars
        box_tex(px_ - 1.0, 0, pz_ - 1.0, px_ + 1.0, ROOM_H, pz_ + 1.0, 3.0, tess=2)
        box_tex(px_ - 1.3, 0, pz_ - 1.3, px_ + 1.3, 0.7, pz_ + 1.3, 3.0)
        box_tex(px_ - 1.3, ROOM_H - 1.0, pz_ - 1.3, px_ + 1.3, ROOM_H, pz_ + 1.3, 3.0)
    for step, (z0, z1, y1, hx) in enumerate(((-30.0, -23.9, 0.5, 9.0), (-33.0, -30.0, 1.0, 7.0), (-36.0, -33.0, 1.5, 5.0))):
        box_tex(-hx, 0, z0, hx, y1, z1, 3.0, tess=2)              # the dais
    glBindTexture(GL_TEXTURE_2D, BARK_TEX)                        # ceiling beams
    glColor4f(0.40, 0.32, 0.28, 1)
    for z in range(-34, 24, 6):
        box_tex(-ROOM_X, ROOM_H - 1.4, z - 0.4, ROOM_X, ROOM_H - 0.6, z + 0.4, 1.0, tess=3)
    glDisable(GL_TEXTURE_2D)
    glColor4f(0.34, 0.04, 0.06, 1)                                # the long red carpet
    grid_quad((-2.0, 0.03, -23.9), (4.0, 0, 0), (0, 0, 47.5), (0, 1, 0), 2, 22)
    grid_quad((-2.0, 0.53, -29.9), (4.0, 0, 0), (0, 0, 5.8), (0, 1, 0), 2, 3)
    glColor4f(0.30, 0.04, 0.06, 1)                                # banners between the windows
    for sx in (-1, 1):
        for bz in (-12.0, 0.0, 12.0, 20.0, -22.0):
            grid_quad((sx * (ROOM_X - 0.08), 7.0, bz - 1.0), (0, 0, 2.0), (0, 7.0, 0), (-sx, 0, 0), 2, 6)
    glEnable(GL_TEXTURE_2D)
    for sx in (-1, 1):                                            # tall windows
        for wz in (-12.0, 0.0, 12.0, 20.0, -22.0):
            pointed_window(sx * (ROOM_X - 0.02), 5.0, wz, 2.4, 6.5, -sx)
    glDisable(GL_TEXTURE_2D)
    # the throne, built on the top step (y = 1.5)
    ty, tz = 1.5, -34.3
    glColor4f(0.17, 0.15, 0.2, 1)
    box_tex(-1.3, ty, tz - 1.0, 1.3, ty + 1.0, tz + 1.0, 1.0)                 # seat
    box_tex(-1.5, ty + 1.0, tz - 1.2, 1.5, ty + 7.4, tz - 0.7, 1.0)           # tall back
    for sx in (-1, 1):
        box_tex(sx * 1.1 - 0.2 + (0.0), ty + 1.0, tz - 0.8, sx * 1.1 + 0.2 + sx * 0.4, ty + 1.9, tz + 0.9, 1.0)   # arms
        glPushMatrix()
        glTranslatef(sx * 1.3, ty + 7.4, tz - 0.95)
        glRotatef(-90, 1, 0, 0)
        gluCylinder(QUAD, 0.32, 0.0, 1.8, 6, 1)
        glPopMatrix()
    glPushMatrix()
    glTranslatef(0, ty + 7.4, tz - 0.95)
    glRotatef(-90, 1, 0, 0)
    gluCylinder(QUAD, 0.45, 0.0, 2.6, 6, 1)
    glPopMatrix()
    glColor4f(0.75, 0.58, 0.16, 1)                                            # gold trim
    box_tex(-1.55, ty + 0.95, tz - 1.02, 1.55, ty + 1.08, tz + 1.02, 1.0)
    box_tex(-1.2, ty + 6.8, tz - 0.72, 1.2, ty + 6.95, tz - 0.66, 1.0)
    # King Arthur: a skeleton, crowned, sitting in his robes
    s = ty + 1.0
    glColor4f(0.80, 0.76, 0.64, 1)
    box_tex(-0.45, s, tz - 0.3, 0.45, s + 0.25, tz + 0.4, 1.0)                # pelvis
    bone((0, s + 0.2, tz + 0.0), (0, s + 1.85, tz + 0.1), 0.09)               # spine
    for i in range(6):                                                        # ribs
        glPushMatrix()
        glTranslatef(0, s + 0.75 + i * 0.17, tz + 0.08)
        glScalef(0.52 - abs(i - 2.5) * 0.04, 0.035, 0.32)
        gluSphere(QUAD, 1, 10, 6)
        glPopMatrix()
    bone((-0.6, s + 1.9, tz + 0.1), (0.6, s + 1.9, tz + 0.1), 0.06)           # collar
    for sx in (-1, 1):
        bone((sx * 0.6, s + 1.9, tz + 0.1), (sx * 0.8, s + 1.15, tz + 0.35), 0.055)   # upper arm
        bone((sx * 0.8, s + 1.15, tz + 0.35), (sx * 1.28, s + 0.95, tz + 0.75), 0.045)  # forearm on the armrest
        bone((sx * 0.3, s + 0.1, tz + 0.2), (sx * 0.34, s + 0.3, tz + 1.5), 0.075)      # thigh
        bone((sx * 0.34, s + 0.3, tz + 1.5), (sx * 0.34, s - 0.9, tz + 1.55), 0.06)     # shin
        box_tex(sx * 0.34 - 0.15, s - 1.0, tz + 1.45, sx * 0.34 + 0.15, s - 0.9, tz + 1.95, 1.0)   # foot
    glPushMatrix()                                                            # skull
    glTranslatef(0, s + 2.3, tz + 0.12)
    glScalef(0.9, 1.0, 1.0)
    gluSphere(QUAD, 0.27, 12, 8)
    glPopMatrix()
    box_tex(-0.14, s + 2.0, tz + 0.1, 0.14, s + 2.1, tz + 0.38, 1.0)          # jaw
    glColor4f(0.02, 0.02, 0.02, 1)
    for sx in (-1, 1):
        glPushMatrix(); glTranslatef(sx * 0.1, s + 2.33, tz + 0.37); gluSphere(QUAD, 0.06, 6, 4); glPopMatrix()
    glColor4f(0.85, 0.66, 0.18, 1)                                            # crown
    glPushMatrix()
    glTranslatef(0, s + 2.5, tz + 0.12)
    glRotatef(-90, 1, 0, 0)
    gluCylinder(QUAD, 0.3, 0.3, 0.17, 12, 1)
    for k in range(6):
        glPushMatrix()
        glRotatef(k * 60, 0, 0, 1)
        glTranslatef(0.3, 0, 0.17)
        gluCylinder(QUAD, 0.05, 0.0, 0.2, 5, 1)
        glPopMatrix()
    glPopMatrix()
    glColor4f(0.30, 0.04, 0.06, 1)                                            # tattered cape and lap-cloth
    glNormal3f(0, 0, 1)
    glBegin(GL_POLYGON)
    glVertex3f(-1.0, s + 2.0, tz - 0.6); glVertex3f(1.0, s + 2.0, tz - 0.6)
    glVertex3f(1.1, s + 0.2, tz - 0.6); glVertex3f(0.7, s - 0.4, tz - 0.6); glVertex3f(0.3, s + 0.1, tz - 0.6)
    glVertex3f(-0.1, s - 0.5, tz - 0.6); glVertex3f(-0.6, s + 0.05, tz - 0.6); glVertex3f(-1.1, s - 0.3, tz - 0.6)
    glEnd()
    glBegin(GL_QUADS)
    glNormal3f(0, 1, 0)
    glVertex3f(-0.45, s + 0.27, tz + 0.1); glVertex3f(0.45, s + 0.27, tz + 0.1)
    glVertex3f(0.5, s + 0.42, tz + 1.35); glVertex3f(-0.5, s + 0.42, tz + 1.35)
    glEnd()
    glColor4f(0.45, 0.42, 0.40, 1)                                            # rusted sword across the knees
    box_tex(-1.3, s + 0.55, tz + 1.15, 1.3, s + 0.6, tz + 1.25, 1.0)
    glColor4f(0.75, 0.58, 0.16, 1)
    box_tex(-1.45, s + 0.5, tz + 1.1, -1.25, s + 0.66, tz + 1.3, 1.0)
    # braziers in the four corners and beside the throne
    glColor4f(0.10, 0.10, 0.12, 1)
    for bx, bz in BRAZIERS:
        glPushMatrix()
        glTranslatef(bx, 0, bz)
        glRotatef(-90, 1, 0, 0)
        gluCylinder(QUAD, 0.3, 0.18, 2.2, 8, 1)
        glTranslatef(0, 0, 2.2)
        gluCylinder(QUAD, 0.6, 0.85, 0.7, 10, 1)
        glPopMatrix()
    glEndList()
    return lst


BRAZIERS = [(-17.5, 20.5), (17.5, 20.5), (-17.5, -21.5), (17.5, -21.5), (-8.0, -23.0), (8.0, -23.0)]


def shine_spirit(kind, x, y, z, face, t, scale=1.0, alpha=1.0, glow=0.0, phase=0.0):
    """Draws the same wraith model in red or white. The model is lit from inside so it glows."""
    if not GHOST_MODEL or kind not in GHOST_MODEL:
        return
    glPushMatrix()
    glTranslatef(x, y + GHOST_HOVER * scale + math.sin(t * 2.3 + phase) * 0.12 * scale, z)
    glRotatef(math.degrees(face), 0, 1, 0)
    glRotatef(math.sin(t * 1.3 + phase) * 2.0, 0, 0, 1)
    glScalef(scale, scale, scale)
    glEnable(GL_LIGHTING)
    glEnable(GL_COLOR_MATERIAL)
    glDisable(GL_TEXTURE_2D)
    if kind == "red":
        em = (RED_GLOW[0] + 0.25 * glow, RED_GLOW[1] + 0.05 * glow, RED_GLOW[2] + 0.03 * glow, 1)
    else:
        em = (WHITE_GLOW[0] + 0.62 * glow, WHITE_GLOW[1] + 0.62 * glow, WHITE_GLOW[2] + 0.55 * glow, 1)
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, em)
    if alpha < 0.999:
        glBlendFunc(GL_CONSTANT_ALPHA, GL_ONE_MINUS_CONSTANT_ALPHA)
        glBlendColor(0, 0, 0, alpha)
    glCallList(GHOST_MODEL[kind])
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    if kind == "red":                                              # burning eyes
        ex, ey, ez, gap = GHOST_MODEL["eye"]
        glDisable(GL_LIGHTING)
        glColor4f(1.0, 0.85, 0.45, 1)
        for sx in (-1, 1):
            glPushMatrix()
            glTranslatef(ex + sx * gap * 2.2, ey, ez)
            gluSphere(QUAD, gap * 0.9, 6, 4)
            glPopMatrix()
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0, 0, 0, 1))
    glPopMatrix()


def disc(x, z, r, y, col):
    glColor4f(*col)
    glBegin(GL_TRIANGLE_FAN)
    glVertex3f(x, y, z)
    for k in range(25):
        a = k / 24 * 6.2832
        glVertex3f(x + math.cos(a) * r, y, z + math.sin(a) * r)
    glEnd()


def draw_bar(x, y, w, h, frac, col, back=(0.05, 0.02, 0.03, 0.7)):
    begin2d()
    glDisable(GL_TEXTURE_2D)
    glColor4f(*back)
    glBegin(GL_QUADS)
    glVertex2f(x - 3, y - 3); glVertex2f(x + w + 3, y - 3); glVertex2f(x + w + 3, y + h + 3); glVertex2f(x - 3, y + h + 3)
    glEnd()
    glColor4f(*col)
    glBegin(GL_QUADS)
    glVertex2f(x, y); glVertex2f(x + w * clamp(frac, 0, 1), y); glVertex2f(x + w * clamp(frac, 0, 1), y + h); glVertex2f(x, y + h)
    glEnd()
    end2d()


class Hall:
    """Everything in the final room: the player's fight, the red wraith, the white spirits and the ending."""

    def __init__(self):
        ensure_stone()
        self.room = build_throne_room()
        self.px, self.pz, self.face = 0.0, 20.0, math.pi
        self.hp, self.inv, self.dodge_i, self.dash_t, self.dash_cd, self.atk_cd = PLAYER_MAX_HP, 0.0, 0.0, 0.0, 0.0, 0.0
        self.dash_dir = (0.0, -1.0)
        self.hurt_flash, self.shake, self.atk_count, self.bark_cd = 0.0, 0.0, 0, 0.0
        self.bolts, self.orbs, self.flames, self.sparks, self.shards = [], [], [], [], []
        self.barks = []
        # the red wraith
        self.bx, self.bz, self.bface = 0.0, -15.0, 0.0
        self.boss_hp, self.phase = BOSS_MAX_HP, 1
        self.bstate, self.btimer, self.battack, self.last_attack = "wait", 0.0, None, None
        self.dash_line, self.dash_hit, self.stagger, self.boss_flash = None, False, 0.0, 0.0
        self.orbit = 0.0
        self.fight_on, self.shake_pending = False, 0.0
        self.wait_for = 2.0
        # the ten white spirits
        self.spirits_alpha = 0.0
        self.spirit_ang = [k / 10 * 6.2832 for k in range(10)]
        self.glow, self.glow_dur, self.cheer_cd = 0.0, 0.0, 6.0
        # the ending
        self.ending, self.end_t, self.boss_alive = False, 0.0, True
        self.soul = [0.0, 2.3, -14.0]
        self.soul_free, self.soul_in, self.ghost_alive, self.dark, self.white = False, False, True, 0.0, 0.0
        self.said_soul = self.said_bye = False
        self.spirits_rise = 0.0

    # ---- helpers
    def bark(self, text, col=(215, 222, 240), dur_=1.6):
        self.barks.append([text, col, dur_])
        self.barks = self.barks[-3:]

    def push(self, x, z, r):
        for qx, qz in PILLARS:
            dx, dz = x - qx, z - qz
            d = math.hypot(dx, dz)
            if d < PILLAR_R + r:
                d = d or 0.01
                x, z = qx + dx / d * (PILLAR_R + r), qz + dz / d * (PILLAR_R + r)
        return clamp(x, -ARENA_X + r, ARENA_X - r), clamp(z, ARENA_Z0 + r, ARENA_Z1 - r)

    def start_fight(self):
        self.fight_on = True
        self.bstate, self.btimer = "move", 1.5

    def hurt_player(self, dmg=1):
        if self.inv > 0 or self.dodge_i > 0 or self.ending:
            return False
        self.hp -= dmg
        self.inv, self.hurt_flash, self.shake = 1.4, 0.5, 0.5
        return True

    def near_miss(self):
        if self.dodge_i > 0 and self.bark_cd <= 0:
            self.bark("Get away!", (215, 222, 240), 1.2)
            self.bark_cd = 3.5

    # ---- player
    def update_player(self, dt, mvx, mvz, aim, attack, dodge):
        self.inv = max(0.0, self.inv - dt)
        self.dodge_i = max(0.0, self.dodge_i - dt)
        self.atk_cd -= dt
        self.dash_cd -= dt
        self.bark_cd -= dt
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        self.shake = max(0.0, self.shake - dt * 1.4)
        if self.ending or self.hp <= 0:
            return
        n = math.hypot(mvx, mvz)
        if self.dash_t > 0:
            self.dash_t -= dt
            self.px, self.pz = self.push(self.px + self.dash_dir[0] * DASH_SPEED * dt,
                                         self.pz + self.dash_dir[1] * DASH_SPEED * dt, 0.8)
        else:
            if n > 0:
                mvx, mvz = mvx / n, mvz / n
                self.px, self.pz = self.push(self.px + mvx * PLAYER_SPEED * dt, self.pz + mvz * PLAYER_SPEED * dt, 0.8)
                self.face += ((math.atan2(mvx, mvz) - self.face + math.pi) % (2 * math.pi) - math.pi) * min(1.0, dt * 9)
            if dodge and self.dash_cd <= 0 and self.fight_on:
                self.dash_dir = (mvx, mvz) if n > 0 else (-aim[0], -aim[1])
                self.dash_t, self.dodge_i, self.dash_cd = 0.26, 0.42, 0.95
        if attack and self.atk_cd <= 0 and self.fight_on and self.boss_alive:
            self.atk_cd = 0.45
            ax, az = aim
            dx, dz = self.bx - self.px, self.bz - self.pz
            d = math.hypot(dx, dz) or 1.0
            if d < 32 and (dx * ax + dz * az) / d > 0.92:          # a little aim help
                ax, az = dx / d, dz / d
            self.bolts.append([self.px + ax * 1.2, self.pz + az * 1.2, ax * 24.0, az * 24.0, 1.3])
            self.face = math.atan2(ax, az)
            self.atk_count += 1
            if self.atk_count == 1 or self.atk_count % 14 == 0:
                self.bark(ATTACK_BARK, (215, 222, 240), 2.4)

    # ---- the red wraith
    def start_attack(self, kind):
        self.battack, self.last_attack = kind, kind
        self.bstate = "tele"
        dur_ = {"orbs": 1.0, "dash": 1.15, "rain": 1.3}[kind] * (0.85 if self.phase == 3 else 1.0)
        self.btimer = self.tele_total = dur_
        self.glow, self.glow_dur = 1.0, dur_
        self.shrink_left = 3.0
        self.bark(SPIRIT_WARN[kind], (200, 225, 255), 1.7)
        self.boss_flash = 0.3
        if kind == "rain":
            self.flames = []
            n = 5 + self.phase * 2
            spots = [(self.px, self.pz)]
            for _ in range(n):
                a, r = random.uniform(0, 6.28), random.uniform(2.5, 9.0)
                spots.append((self.px + math.cos(a) * r, self.pz + math.sin(a) * r))
            for x, z in spots:
                x, z = clamp(x, -ARENA_X + 2, ARENA_X - 2), clamp(z, ARENA_Z0 + 2, ARENA_Z1 - 2)
                self.flames.append({"x": x, "z": z, "r": 2.3, "t": 0.0, "hit": False})

    def fire_attack(self):
        self.bark("HMPH", (255, 140, 120), 0.9)
        dx, dz = self.px - self.bx, self.pz - self.bz
        d = math.hypot(dx, dz) or 1.0
        if self.battack == "orbs":
            n = {1: 3, 2: 5, 3: 7}[self.phase]
            base = math.atan2(dz, dx)
            for k in range(n):
                a = base + (k - (n - 1) / 2) * 0.24
                self.orbs.append({"x": self.bx, "z": self.bz, "vx": math.cos(a) * 9.5, "vz": math.sin(a) * 9.5,
                                  "life": 3.2, "hit": False})
            self.bstate, self.btimer = "recover", 1.0
        elif self.battack == "dash":
            self.bstate, self.btimer = "dash", 0.62
            self.dash_hit = False
            if self.dash_line is None:
                self.dash_line = (dx / d, dz / d)
        elif self.battack == "rain":
            self.bstate, self.btimer = "rain", 0.55
            for f in self.flames:
                f["t"] = 0.0
        self.glow = 0.0

    def update_boss(self, dt):
        if self.boss_flash > 0:
            self.boss_flash -= dt
        dx, dz = self.px - self.bx, self.pz - self.bz
        d = math.hypot(dx, dz) or 1.0
        if self.bstate in ("wait", "move", "recover", "tele"):
            want = math.atan2(dx, dz)
            self.bface += ((want - self.bface + math.pi) % (2 * math.pi) - math.pi) * min(1.0, dt * 6)
        if self.bstate == "wait":
            return
        self.btimer -= dt
        if self.bstate == "move":
            self.orbit += dt * 0.6
            tx = self.px + math.cos(self.orbit) * 10.5
            tz = self.pz + math.sin(self.orbit) * 10.5
            mx, mz = tx - self.bx, tz - self.bz
            m = math.hypot(mx, mz) or 1.0
            sp = 3.4 + self.phase * 0.5
            self.bx, self.bz = self.push(self.bx + mx / m * sp * dt, self.bz + mz / m * sp * dt, 1.4)
            if self.btimer <= 0:
                opts = ["orbs", "dash"] + (["rain"] if self.phase >= 2 else [])
                if self.last_attack in opts and len(opts) > 1:
                    opts.remove(self.last_attack)
                self.dash_line = None
                self.start_attack(random.choice(opts))
        elif self.bstate == "tele":
            if self.battack == "dash" and self.btimer > 0.3:       # the line follows you, then locks
                self.dash_line = (dx / d, dz / d)
            if self.shrink_left > 0:                               # the spirits' light shrinks his flame
                take = min(self.shrink_left, 3.0 * dt / self.tele_total)
                self.shrink_left -= take
                self.boss_hp -= take
            if self.btimer <= 0:
                self.fire_attack()
        elif self.bstate == "dash":
            sp = 30.0
            ux, uz = self.dash_line
            nx, nz = self.bx + ux * sp * dt, self.bz + uz * sp * dt
            cx, cz = self.push(nx, nz, 1.4)
            self.bx, self.bz = cx, cz
            if math.hypot(self.px - self.bx, self.pz - self.bz) < 2.0 and not self.dash_hit:
                self.dash_hit = True
                if not self.hurt_player():
                    self.near_miss()
            if self.btimer <= 0 or (abs(cx - nx) + abs(cz - nz)) > 0.05:
                self.bstate, self.btimer, self.stagger = "recover", 1.5, 1.5
        elif self.bstate == "rain":
            for f in self.flames:
                f["t"] += dt
                if f["t"] < 0.4 and not f["hit"] and math.hypot(self.px - f["x"], self.pz - f["z"]) < f["r"]:
                    f["hit"] = True
                    if not self.hurt_player():
                        self.near_miss()
            if self.btimer <= 0:
                self.flames = []
                self.bstate, self.btimer = "recover", 1.0
        elif self.bstate == "recover":
            self.stagger = max(self.stagger - dt, 0.0)
            if self.btimer <= 0:
                self.bstate = "move"
                self.btimer = {1: 2.2, 2: 1.6, 3: 1.0}[self.phase]
        # phases
        if self.phase == 1 and self.boss_hp < BOSS_MAX_HP * 0.66:
            self.phase, self.say_line = 2, BOSS_P2
        elif self.phase == 2 and self.boss_hp < BOSS_MAX_HP * 0.33:
            self.phase, self.say_line = 3, BOSS_P3

    say_line = None

    # ---- projectiles
    def update_shots(self, dt):
        for b in self.bolts:
            b[0] += b[2] * dt
            b[1] += b[3] * dt
            b[4] -= dt
            if self.boss_alive and math.hypot(b[0] - self.bx, b[1] - self.bz) < 1.9:
                self.boss_hp -= 2.5 * (1.6 if self.stagger > 0 else 1.0)
                self.boss_flash, b[4] = 0.25, 0
                self.sparks += [[self.bx, 2.2, self.bz, random.uniform(-4, 4), random.uniform(1, 5), random.uniform(-4, 4), 0.5]
                                for _ in range(8)]
            if any(math.hypot(b[0] - qx, b[1] - qz) < PILLAR_R for qx, qz in PILLARS) or abs(b[0]) > ARENA_X + 1:
                b[4] = 0
        self.bolts = [b for b in self.bolts if b[4] > 0]
        for o in self.orbs:
            o["x"] += o["vx"] * dt
            o["z"] += o["vz"] * dt
            o["life"] -= dt
            if any(math.hypot(o["x"] - qx, o["z"] - qz) < PILLAR_R for qx, qz in PILLARS) or abs(o["x"]) > ARENA_X + 1 \
                    or o["z"] < ARENA_Z0 - 1 or o["z"] > ARENA_Z1 + 1:
                o["life"] = 0
            if not o["hit"] and math.hypot(o["x"] - self.px, o["z"] - self.pz) < 1.1:
                if self.hurt_player():
                    o["life"], o["hit"] = 0, True
                elif self.dodge_i > 0:
                    self.near_miss()
        self.orbs = [o for o in self.orbs if o["life"] > 0]
        for s in self.sparks:
            s[0] += s[3] * dt; s[1] += s[4] * dt; s[2] += s[5] * dt; s[4] -= 9 * dt; s[6] -= dt
        self.sparks = [s for s in self.sparks if s[6] > 0]
        for sh in self.shards:
            sh[0] += sh[3] * dt; sh[1] += sh[4] * dt; sh[2] += sh[5] * dt
            sh[4] -= 7 * dt * sh[8]
            if sh[1] < 0.05:
                sh[1], sh[4] = 0.05, abs(sh[4]) * 0.3 * sh[8]
            sh[6] -= dt
        self.shards = [s for s in self.shards if s[6] > 0]

    # ---- spirits
    def update_spirits(self, dt, t):
        self.glow = max(0.0, self.glow - dt / max(self.glow_dur, 0.5) * 0.7) if self.bstate != "tele" else 1.0
        for k in range(10):
            self.spirit_ang[k] += dt * 0.07
        self.cheer_cd -= dt
        if self.fight_on and self.cheer_cd <= 0 and self.bstate in ("move", "recover") and not self.ending:
            self.cheer_cd = random.uniform(11, 17)
            self.bark(random.choice(SPIRIT_CHEER), (200, 225, 255), 2.0)

    def spirit_pos(self, k, t):
        a = self.spirit_ang[k]
        return 16.8 * math.cos(a), 0.8 + 0.25 * math.sin(t * 1.3 + k) + self.spirits_rise * 6.0, -1.0 + 20.0 * math.sin(a)

    # ---- the ending
    def begin_ending(self):
        self.ending, self.end_t = True, 0.0
        self.bolts, self.orbs, self.flames = [], [], []
        self.bstate = "dying"
        self.soul = [self.bx + math.sin(self.bface) * 1.3, 2.3, self.bz + math.cos(self.bface) * 1.3]

    def update_ending(self, dt, t):
        self.end_t += dt
        e = self.end_t
        self.dark = smooth(e / 2.2) * 0.8 if e < 2.4 else max(0.25, 0.8 - (e - 2.4) * 0.4)
        if e >= 2.4 and self.boss_alive:                           # he shatters in darkness
            self.boss_alive = False
            for _ in range(160):
                a, up = random.uniform(0, 6.28), random.uniform(1, 9)
                sp = random.uniform(2, 9)
                self.shards.append([self.bx, random.uniform(0.3, 4.3), self.bz, math.cos(a) * sp, up, math.sin(a) * sp,
                                    random.uniform(2.5, 4.5), random.choice(((0.08, 0.0, 0.0), (0.5, 0.04, 0.02))),
                                    random.uniform(0.15, 0.4), 1.0])
                self.shards[-1][8] = random.uniform(0.7, 1.3)
            self.soul_free = True
        if self.soul_free and not self.soul_in:
            if e < 3.6:
                self.soul[1] = max(1.7, self.soul[1] - dt * 0.5)
            else:                                                  # it drifts home to him
                dx, dz = self.px - self.soul[0], self.pz - self.soul[2]
                d = math.hypot(dx, dz) or 1.0
                sp = min(5.0, 1.2 + (e - 3.6) * 2.0)
                self.soul[0] += dx / d * sp * dt
                self.soul[2] += dz / d * sp * dt
                self.soul[1] += (1.9 - self.soul[1]) * min(1.0, dt * 3)
                if d < 0.8:
                    self.soul_in = True
                    self.soul_time = e
                    self.white = 0.55
        self.white = max(0.0, self.white - dt * 0.6) if e < 8.6 else self.white
        if self.soul_in and not self.said_soul and e > self.soul_time + 0.3:
            self.said_soul = True
            self.say_line = END_SOUL
        if self.soul_in and not self.said_bye and e > self.soul_time + 4.0:
            self.said_bye = True
            self.say_line = END_BYE
            self.bye_time = e
        if self.said_bye:
            k = e - self.bye_time
            if k > 3.0 and self.ghost_alive:                      # he shatters in light
                self.ghost_alive = False
                for _ in range(140):
                    a, up = random.uniform(0, 6.28), random.uniform(1, 8)
                    sp = random.uniform(1, 7)
                    self.shards.append([self.px, random.uniform(0.3, 3.0), self.pz, math.cos(a) * sp, up, math.sin(a) * sp,
                                        random.uniform(1.5, 3.5), (1.0, 1.0, 1.0), random.uniform(0.0, 0.15), 1.0])
            if k > 1.6:
                self.white = clamp((k - 1.6) / 1.9, 0, 1)
            if k > 3.0:
                self.spirits_rise += dt * 0.5
        return self.said_bye and (e - self.bye_time) > 5.4

    def tick(self, dt, t):
        self.update_shots(dt)
        self.update_spirits(dt, t)
        if self.spirits_alpha < 1.0 and self.spirits_on:
            self.spirits_alpha = min(1.0, self.spirits_alpha + dt * 0.5)
        if self.fight_on and not self.ending and self.boss_alive:
            self.update_boss(dt)
            if self.boss_hp <= 0:
                self.boss_hp = 0
                self.begin_ending()
        for b in self.barks:
            b[2] -= dt
        self.barks = [b for b in self.barks if b[2] > 0]

    spirits_on = False

    # ---- drawing
    def draw(self, eye, target, t):
        glClearColor(0.006, 0.006, 0.012, 1)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(66, W / H, 0.1, 140)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        gluLookAt(eye[0], eye[1], eye[2], target[0], target[1], target[2], 0, 1, 0)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_NORMALIZE)
        glEnable(GL_FOG)
        glFogi(GL_FOG_MODE, GL_EXP2)
        glFogfv(GL_FOG_COLOR, (0.006, 0.006, 0.012, 1.0))
        glFogf(GL_FOG_DENSITY, 0.012)
        f = vnorm(vsub(target, eye))
        r = vnorm(vcross(f, (0, 1, 0)))
        u = vcross(r, f)
        dim = 1.0 - self.dark
        glEnable(GL_LIGHTING)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glLightModeli(GL_LIGHT_MODEL_TWO_SIDE, GL_TRUE)
        a = 0.10 * dim
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (a, a * 1.05, a * 1.4, 1))
        flick = lambda k: 0.85 + 0.15 * math.sin(t * 11 + k * 2.1) + 0.05 * math.sin(t * 23 + k)
        # light 0: the red wraith; 1: you; 2-5: braziers; 6: the soul; 7: moonlight from the windows
        if self.boss_alive:
            glEnable(GL_LIGHT0)
            glLightfv(GL_LIGHT0, GL_POSITION, (self.bx, 3.0, self.bz, 1))
            k = 1.4 + 0.7 * self.boss_flash * 3
            glLightfv(GL_LIGHT0, GL_DIFFUSE, (1.5 * k * dim, 0.16 * k * dim, 0.09 * k * dim, 1))
            glLightfv(GL_LIGHT0, GL_AMBIENT, (0, 0, 0, 1))
            glLightf(GL_LIGHT0, GL_CONSTANT_ATTENUATION, 1.0)
            glLightf(GL_LIGHT0, GL_LINEAR_ATTENUATION, 0.0)
            glLightf(GL_LIGHT0, GL_QUADRATIC_ATTENUATION, 0.02)
        else:
            glDisable(GL_LIGHT0)
        glEnable(GL_LIGHT1)
        glLightfv(GL_LIGHT1, GL_POSITION, (self.px, 2.6, self.pz, 1))
        gl_ = 1.0 + (1.2 if self.soul_in else 0.0) + 2.5 * self.white
        glLightfv(GL_LIGHT1, GL_DIFFUSE, (0.38 * gl_, 0.48 * gl_, 0.85 * gl_, 1))
        glLightfv(GL_LIGHT1, GL_AMBIENT, (0, 0, 0, 1))
        glLightf(GL_LIGHT1, GL_CONSTANT_ATTENUATION, 1.0)
        glLightf(GL_LIGHT1, GL_LINEAR_ATTENUATION, 0.0)
        glLightf(GL_LIGHT1, GL_QUADRATIC_ATTENUATION, 0.03)
        near_b = sorted(range(len(BRAZIERS)), key=lambda i: (BRAZIERS[i][0] - self.px) ** 2 + (BRAZIERS[i][1] - self.pz) ** 2)[:4]
        for k in range(4):                                         # the four braziers nearest to you light the hall
            L = GL_LIGHT2 + k
            bx, bz = BRAZIERS[near_b[k]]
            glEnable(L)
            glLightfv(L, GL_POSITION, (bx, 3.4, bz, 1))
            fk = flick(near_b[k]) * dim
            glLightfv(L, GL_DIFFUSE, (1.6 * fk, 0.82 * fk, 0.34 * fk, 1))
            glLightfv(L, GL_AMBIENT, (0, 0, 0, 1))
            glLightf(L, GL_CONSTANT_ATTENUATION, 1.0)
            glLightf(L, GL_LINEAR_ATTENUATION, 0.0)
            glLightf(L, GL_QUADRATIC_ATTENUATION, 0.011)
        if self.soul_free or self.boss_alive:
            glEnable(GL_LIGHT6)
            glLightfv(GL_LIGHT6, GL_POSITION, (self.soul[0] if self.soul_free else self.bx + math.sin(self.bface) * 1.3,
                                               2.3, self.soul[2] if self.soul_free else self.bz + math.cos(self.bface) * 1.3, 1))
            glLightfv(GL_LIGHT6, GL_DIFFUSE, (0.2, 0.5, 1.3, 1))
            glLightfv(GL_LIGHT6, GL_AMBIENT, (0, 0, 0, 1))
            glLightf(GL_LIGHT6, GL_CONSTANT_ATTENUATION, 1.0)
            glLightf(GL_LIGHT6, GL_LINEAR_ATTENUATION, 0.0)
            glLightf(GL_LIGHT6, GL_QUADRATIC_ATTENUATION, 0.05)
        else:
            glDisable(GL_LIGHT6)
        glEnable(GL_LIGHT7)
        glLightfv(GL_LIGHT7, GL_POSITION, (0.2, 1.0, 0.4, 0.0))
        glLightfv(GL_LIGHT7, GL_DIFFUSE, (0.10 * dim, 0.14 * dim, 0.28 * dim, 1))
        glLightfv(GL_LIGHT7, GL_AMBIENT, (0, 0, 0, 1))

        glCallList(self.room)
        if self.boss_alive and self.spirits_alpha < 2.0:
            shine_spirit("red", self.bx, 0.0, self.bz, self.bface, t, 1.7, 1.0,
                         self.boss_flash * 2 + (0.6 if self.bstate == "tele" else 0.0))
        if self.ghost_alive:
            if not (self.inv > 0 and int(t * 14) % 2 == 0):
                draw_wraith_model(self.px, self.pz, self.face, t, 0.0)
        if self.spirits_alpha > 0:
            for k in range(10):
                x, y, z = self.spirit_pos(k, t)
                face = math.atan2(-x, -(z + 1.0))
                shine_spirit("white", x, y, z, face, t, 0.95, 0.88 * self.spirits_alpha * (1 - clamp(self.spirits_rise * 0.8, 0, 1)),
                             self.glow * (0.5 + 0.5 * math.sin(k * 1.7 + t * 6)) if self.glow > 0 else 0.0, k)
        glDisable(GL_LIGHTING)

        # floor markings: dash line, flame circles
        glDisable(GL_FOG)
        glDepthMask(GL_FALSE)
        if self.bstate == "tele" and self.battack == "dash" and self.dash_line:
            ux, uz = self.dash_line
            pulse = 0.35 + 0.25 * math.sin(t * 18)
            glColor4f(0.9, 0.1, 0.05, pulse)
            glBegin(GL_QUADS)
            glVertex3f(self.bx - uz * 1.1, 0.06, self.bz + ux * 1.1); glVertex3f(self.bx + uz * 1.1, 0.06, self.bz - ux * 1.1)
            glVertex3f(self.bx + uz * 1.1 + ux * 30, 0.06, self.bz - ux * 1.1 + uz * 30)
            glVertex3f(self.bx - uz * 1.1 + ux * 30, 0.06, self.bz + ux * 1.1 + uz * 30)
            glEnd()
        for fl_ in self.flames:
            if self.bstate == "tele":
                k = 1 - self.btimer / self.tele_total
                disc(fl_["x"], fl_["z"], fl_["r"], 0.06, (0.7, 0.05, 0.02, 0.15 + 0.4 * k))
                disc(fl_["x"], fl_["z"], fl_["r"] * k, 0.07, (1.0, 0.25, 0.05, 0.35 * k))
            else:
                disc(fl_["x"], fl_["z"], fl_["r"], 0.07, (1.0, 0.4, 0.1, 0.75 * clamp(1 - fl_["t"] / 0.55, 0, 1)))
        # shards (the shattered bodies)
        glBegin(GL_TRIANGLES)
        for sh in self.shards:
            if sh[7] == (1.0, 1.0, 1.0):
                continue
            c = sh[7]
            sz = 0.14 * sh[6] * 0.4
            glColor4f(c[0], c[1], c[2], clamp(sh[6] * 2, 0, 1))
            glVertex3f(sh[0], sh[1], sh[2]); glVertex3f(sh[0] + sz, sh[1] + sz * 0.4, sh[2]); glVertex3f(sh[0], sh[1] + sz, sh[2] + sz * 0.6)
        glEnd()
        # additive glows
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, GLOW_TEX)
        for bx, bz in BRAZIERS:
            fk = 0.85 + 0.15 * math.sin(t * 12 + bx + bz)
            sprite((bx, 3.2, bz), 3.6 * fk, (1.0, 0.45, 0.12), 0.6 * fk * (1 - 0.6 * self.dark), r, u)
            sprite((bx, 3.2, bz), 1.0, (1.0, 0.85, 0.5), 0.9 * fk, r, u)
        if self.boss_alive:                                         # the red flame above his head: the spirits shrink it
            hpf = clamp(self.boss_hp / BOSS_MAX_HP, 0.05, 1)
            fy = 4.8 + 0.2 * math.sin(t * 7)
            sprite((self.bx, fy, self.bz), 1.0 + 3.6 * hpf, (1.0, 0.12, 0.05), 0.85, r, u)
            sprite((self.bx, fy, self.bz), 0.5 + 1.6 * hpf, (1.0, 0.7, 0.3), 0.9, r, u)
            sprite((self.bx, 2.6, self.bz), 6.5, (1.0, 0.1, 0.05), 0.12 + 0.3 * self.boss_flash, r, u)
        for sx, sy, sz_, svx, svy, svz, sl in self.sparks:
            sprite((sx, sy, sz_), 0.5, (1.0, 0.6, 0.3), clamp(sl * 2, 0, 1), r, u)
        for b in self.bolts:                                        # your strikes
            sprite((b[0], 1.9, b[1]), 1.5, (0.5, 0.75, 1.0), 0.8, r, u)
            sprite((b[0], 1.9, b[1]), 0.5, (1.0, 1.0, 1.0), 1.0, r, u)
            sprite((b[0] - b[2] * 0.03, 1.9, b[1] - b[3] * 0.03), 0.9, (0.4, 0.6, 1.0), 0.5, r, u)
        for o in self.orbs:
            sprite((o["x"], 1.5, o["z"]), 2.0, (1.0, 0.15, 0.05), 0.85, r, u)
            sprite((o["x"], 1.5, o["z"]), 0.7, (1.0, 0.8, 0.4), 1.0, r, u)
        for fl_ in self.flames:                                     # flame columns
            if self.bstate == "rain":
                k = clamp(1 - fl_["t"] / 0.55, 0, 1)
                for h in (0.8, 2.0, 3.4, 5.0):
                    sprite((fl_["x"], h, fl_["z"]), fl_["r"] * 1.6 * k, (1.0, 0.3, 0.05), 0.6 * k, r, u)
        if self.glow > 0.05 and self.boss_alive and self.spirits_alpha > 0.5:   # beams of light to his flame
            glDisable(GL_TEXTURE_2D)
            glLineWidth(2.0)
            glBegin(GL_LINES)
            for k in range(10):
                x, y, z = self.spirit_pos(k, t)
                glColor4f(0.8, 0.9, 1.0, 0.45 * self.glow)
                glVertex3f(x, y + 1.2, z)
                glColor4f(1.0, 0.7, 0.6, 0.05)
                glVertex3f(self.bx, 4.8, self.bz)
            glEnd()
            glLineWidth(1.0)
            glEnable(GL_TEXTURE_2D)
        if self.spirits_alpha > 0:
            for k in range(10):                                     # halos: brighter just before an attack
                x, y, z = self.spirit_pos(k, t)
                g = self.glow * (0.5 + 0.5 * math.sin(k * 1.7 + t * 6)) if self.glow > 0 else 0.0
                sprite((x, y + 1.2, z), 4.5 + 3.0 * g, (0.75, 0.88, 1.0), (0.22 + 0.55 * g) * self.spirits_alpha, r, u)
        if self.soul_free or self.boss_alive:                       # your own soul, held by the red wraith
            if self.soul_free and not self.soul_in:
                sx, sy, sz = self.soul
            elif self.boss_alive:
                sx, sy, sz = self.bx + math.sin(self.bface) * 1.3, 2.3 + 0.12 * math.sin(t * 3), self.bz + math.cos(self.bface) * 1.3
            else:
                sx = sy = sz = None
            if sx is not None:
                sprite((sx, sy, sz), 2.6, (0.25, 0.55, 1.0), 0.9, r, u)
                sprite((sx, sy, sz), 0.8, (0.85, 0.95, 1.0), 1.0, r, u)
        for sh in self.shards:                                      # light shards
            if sh[7] == (1.0, 1.0, 1.0):
                sprite((sh[0], sh[1], sh[2]), 0.5 + 0.4 * sh[6], (1.0, 1.0, 1.0), clamp(sh[6] * 1.5, 0, 1), r, u)
        if self.ghost_alive and (self.soul_in or self.said_bye):    # he glows as his soul returns
            sprite((self.px, 1.6, self.pz), 5.0 + 3.0 * self.white, (0.6, 0.8, 1.0), 0.35 + 0.5 * self.white, r, u)
        glDisable(GL_TEXTURE_2D)
        for poly in THRONE_WINDOWS:                                  # moonlit windows
            glColor4f(0.2, 0.4, 0.9, 0.55 * (1 - 0.7 * self.dark))
            glBegin(GL_POLYGON)
            for p in poly:
                glVertex3f(*p)
            glEnd()
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_TRUE)
        glEnable(GL_FOG)


def hall_hud(h, t, fallen):
    if h.boss_alive and h.fight_on:
        draw_text("The Faithless Merchant", F_HUD, (255, 150, 140), W // 2, 24)
        draw_bar(W // 2 - 260, 40, 520, 12, h.boss_hp / BOSS_MAX_HP, (0.85, 0.12, 0.08, 1))
    if not h.ending:
        draw_text("Thy soul", F_HUD, (150, 190, 255), 70, 26)
        draw_bar(18, 42, 130, 9, h.hp / PLAYER_MAX_HP, (0.35, 0.65, 1.0, 1))
    y = H - 150
    for text, col, left in reversed(h.barks):
        draw_text(text, F_SUB, col, W // 2, y, clamp(left * 2.0, 0, 1))
        y -= 30
    if h.hurt_flash > 0:
        begin2d()
        glDisable(GL_TEXTURE_2D)
        glColor4f(0.7, 0.0, 0.0, h.hurt_flash * 0.45)
        glBegin(GL_QUADS)
        glVertex2f(0, 0); glVertex2f(W, 0); glVertex2f(W, H); glVertex2f(0, H)
        glEnd()
        end2d()
    if h.dark > 0.05 and h.ending:
        fill_rect(0, 0, W, H, clamp(h.dark * 0.35, 0, 0.5))
    if h.white > 0.01:
        begin2d()
        glDisable(GL_TEXTURE_2D)
        glColor4f(1, 1, 1, clamp(h.white, 0, 1))
        glBegin(GL_QUADS)
        glVertex2f(0, 0); glVertex2f(W, 0); glVertex2f(W, H); glVertex2f(0, H)
        glEnd()
        end2d()
    if fallen:
        fill_rect(0, 0, W, H, 0.6)
        draw_text("Thy light flickers out...", F_MENU, (190, 120, 120), W // 2, H // 2 - 20)
        draw_text("Press Enter to rise again", F_SUB, (150, 170, 210), W // 2, H // 2 + 30)


def throne_room():
    """Level 3. Returns 'won' after the ending's white flash, or 'quit'."""
    clear_black()
    draw_text("...", F_TEXT, (140, 150, 180), W // 2, H // 2)
    pygame.display.flip()
    h = Hall()
    speech = Speech()
    yaw, pitch, t = 0.0, -0.16, 0.0
    keys_down, mouse_down = set(), set()
    fade_in, intro_done, intro = 1.0, False, list(THRONE_LINES)
    for line in intro:
        speech.say(line, 1)
    pygame.mouse.set_visible(False)
    pygame.mouse.set_pos((W // 2, H // 2))
    pygame.mouse.get_rel()
    try:
        while True:
            dt = min(clock.tick(60) / 1000, 0.05)
            t += dt
            speech.update(dt)
            attack = dodge = enter = False
            for e in pump():
                if e.type == pygame.KEYDOWN:
                    keys_down.add(e.scancode)
                    if e.key == pygame.K_ESCAPE:
                        return "quit"
                    if e.key in (pygame.K_f, pygame.K_j):
                        attack = True
                    if e.key in (pygame.K_SPACE, pygame.K_LSHIFT, pygame.K_RSHIFT):
                        dodge = True
                    if e.key in (pygame.K_RETURN,):
                        enter = True
                elif e.type == pygame.KEYUP:
                    keys_down.discard(e.scancode)
                elif e.type == pygame.MOUSEBUTTONDOWN:
                    attack = attack or e.button == 1
                    dodge = dodge or e.button == 3

            def held(*codes):
                return 1 if any(c in keys_down for c in codes) else 0

            mx, my = pygame.mouse.get_rel()
            if mx or my:
                pygame.mouse.set_pos((W // 2, H // 2))
                pygame.mouse.get_rel()
            yaw -= mx * 0.003 + (held(pygame.KSCAN_RIGHT) - held(pygame.KSCAN_LEFT)) * 1.8 * dt
            pitch = clamp(pitch - my * 0.003 + (held(pygame.KSCAN_UP) - held(pygame.KSCAN_DOWN)) * 1.2 * dt, -0.7, 0.3)
            fx, fz = -math.sin(yaw), -math.cos(yaw)
            rx, rz = math.cos(yaw), -math.sin(yaw)
            ahead = held(pygame.KSCAN_W) - held(pygame.KSCAN_S)
            side = held(pygame.KSCAN_D) - held(pygame.KSCAN_A)
            mvx, mvz = fx * ahead + rx * side, fz * ahead + rz * side

            fallen = h.hp <= 0 and not h.ending
            if fallen and enter:                                     # rise again: the red wraith keeps what you took from him
                h.hp, h.inv, h.px, h.pz, h.face = PLAYER_MAX_HP, 2.0, 0.0, 20.0, math.pi
                h.orbs, h.flames, h.bolts = [], [], []
                h.bx, h.bz, h.bstate, h.btimer = 0.0, -15.0, "move", 2.0     # the red wraith keeps what you took from him
                fallen = False
            # the opening: he speaks, the red wraith answers, the white spirits arrive
            if speech.key == "spirit_1":
                h.spirits_on = True
            if not intro_done and not speech.busy() and t > 1.0:
                intro_done = True
                h.start_fight()
            h.update_player(dt, mvx, mvz, (fx, fz), attack, dodge)
            h.tick(dt, t)
            if h.say_line:                                           # phase cries and the ending's words
                speech.say(h.say_line, 3)
                h.say_line = None
            if h.ending and h.update_ending(dt, t):
                return "won"

            target = (h.px, 1.9, h.pz)
            dirv = (-math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch))
            dist = 7.0
            ex = clamp(target[0] - dirv[0] * dist, -ROOM_X + 0.6, ROOM_X - 0.6)
            ez = clamp(target[2] - dirv[2] * dist, ROOM_Z0 + 0.8, ROOM_Z1 - 0.6)
            ey = clamp(target[1] - dirv[1] * dist, 0.8, ROOM_H - 1.5)
            if h.shake > 0:
                ex += random.uniform(-1, 1) * h.shake * 0.25
                ey += random.uniform(-1, 1) * h.shake * 0.25
            h.draw((ex, ey, ez), target, t)

            hall_hud(h, t, fallen)
            if t < 14 and intro_done:
                draw_text("WASD = move    Click / F = strike    Space / Shift / right-click = dodge    Esc = leave",
                          F_HUD, (150, 170, 210), W // 2, H - 14)
            if speech.left > 0 and settings["subtitles"]:
                draw_subtitle(speech.text, SPEAKER_COLORS.get(speech.key.split("_")[0], (215, 222, 240)))
            if fade_in > 0:
                fade_in = max(0.0, fade_in - dt * 0.7)
                fill_rect(0, 0, W, H, fade_in)
            pygame.display.flip()
    finally:
        pygame.mouse.set_visible(True)


# ----------------------------------------------------------------------------- the ending: the sun comes back
def dawn_ending():
    """The whole kingdom becomes bright. The white spirits rise into the sky. The End."""
    stop_rain(4000)
    t, white_in = 0.0, 1.0
    DAWN[0] = 0.0
    done = False
    while True:
        dt = min(clock.tick(60) / 1000, 0.05)
        t += dt
        for e in pump():
            if e.type == pygame.KEYDOWN and (e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE)) and t > 9:
                return
        DAWN[0] = smooth(t / 11.0)
        eye = (0.0, 3.2 + t * 0.35, -22.0 + t * 0.9)
        target = (0.0, 12.0 + t * 0.2, -100.0)
        render_scene(eye, target, 7, t, dt, [], None, 7)
        for k in range(10):                                          # the freed merchants drift up into the light
            a = k / 10 * 6.2832
            x, z = math.cos(a) * 9.0, -45.0 + math.sin(a) * 9.0
            rise = clamp((t - 1.0) / 9.0, 0, 1)
            shine_spirit("white", x, 1.0 + rise * 38.0, z, a + math.pi, t, 1.0,
                         0.85 * (1 - rise ** 2), 0.5 + rise, k)
        white_in = max(0.0, white_in - dt * 0.8)
        if white_in > 0:
            begin2d()
            glDisable(GL_TEXTURE_2D)
            glColor4f(1, 1, 1, white_in)
            glBegin(GL_QUADS)
            glVertex2f(0, 0); glVertex2f(W, 0); glVertex2f(W, H); glVertex2f(0, H)
            glEnd()
            end2d()
        if t > 6:
            draw_text("The End.", F_TITLE, (60, 50, 45), W // 2, 110, clamp((t - 6) / 2.5, 0, 1))
        if t > 9:
            draw_text("Press Enter", F_SUB, (60, 50, 45), W // 2, 170, 0.6 + 0.4 * math.sin(t * 3))
        pygame.display.flip()


# ----------------------------------------------------------------------------- menus
def menu_background(t, dt):
    yaw = 0.2 * math.sin(t * 0.2)
    eye, target = (0, 2.2, 0), (-math.sin(yaw) * 10, 2.0, -math.cos(yaw) * 10)
    flame = (5 * math.sin(t * 0.3), 1.6 + 0.3 * math.sin(t * 0.9), -11, 0.8, t)
    render_scene(eye, target, 1, t, dt, [flame], None, 0)


def menu():
    items, sel, t = ["Start", "Options", "Exit"], 0, 0.0
    while True:
        dt = clock.tick(60) / 1000
        t += dt
        for e in pump():
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_UP, pygame.K_w):
                    sel = (sel - 1) % 3
                elif e.key in (pygame.K_DOWN, pygame.K_s):
                    sel = (sel + 1) % 3
                elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    return sel
        menu_background(t, dt)
        draw_text("The Merchant's Revenge", F_TITLE, (150, 185, 235), W // 2, 150, min(1, t / 3))
        for i, name in enumerate(items):
            col = (130, 190, 255) if i == sel else (90, 100, 120)
            draw_text(("> " if i == sel else "") + name, F_MENU, col, W // 2, 340 + i * 65)
        pygame.display.flip()


def options():
    t = 0.0
    while True:
        dt = clock.tick(60) / 1000
        t += dt
        for e in pump():
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    return
                if e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    settings["subtitles"] = not settings["subtitles"]
        menu_background(t, dt)
        draw_text("Subtitles: " + ("On" if settings["subtitles"] else "Off"), F_MENU, (130, 190, 255), W // 2, 330)
        draw_text("Enter = toggle     Esc = back", F_SUB, (90, 100, 120), W // 2, 420)
        pygame.display.flip()


def main():
    start_rain()
    narration(INTRO)
    wait_enter("Press Enter")
    while True:
        choice = menu()
        if choice == 0:
            break
        if choice == 1:
            options()
        else:
            pygame.quit()
            sys.exit()
    narration(START)
    if forest() == "castle":
        narration(CASTLE_LINES)
        if castle_level() == "throne":
            if throne_room() == "won":
                dawn_ending()
    stop_rain()
    pygame.time.wait(1500)
    pygame.quit()


if __name__ == "__main__":
    main()

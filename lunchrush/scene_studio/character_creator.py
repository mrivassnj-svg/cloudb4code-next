"""
character_creator.py -- RPG-style 8-bit character builder for the shop story app.

WHAT IT DOES
  1. Lets the player build their own pixel character BEFORE any scene is drawn:
     gender, body type, skin tone (8 presets + any hex), hair, eyes, clothing, shoes, accessory.
  2. Saves the result as character.json (and embeds it in profile.json).
  3. Draws that same character into every one of the 34 scenes, in a pose/expression that
     fits the scene (worried at the bill, cheering when the bottleneck is fixed, ...).

NO DEPENDENCIES. Pure standard library, so it runs inside Blender's bundled Python as well as
in a normal terminal / Colab. (Gradio is only needed for the optional --gradio screen.)

QUICK START
  python character_creator.py                       # interactive RPG-style wizard -> character.json
  python character_creator.py --random              # roll a random hero
  python character_creator.py --load character.json --sheet sheet.png    # pose sheet PNG
  python character_creator.py --gradio              # point-and-click creator (needs: pip install gradio)

USE IN THE SCENE RENDERER  (see INTEGRATION NOTES at the bottom of this file)
  from character_creator import stamp_character, array_setter
  stamp_character(set_px, profile["character"], scene_id, x=48, ground_y=128)
"""
from __future__ import annotations

import argparse
import json
import os
import random
import struct
import sys
import zlib
from dataclasses import asdict, dataclass, fields

# ----------------------------------------------------------------------------------------------
# 1. CHOICES (the "character select" menus)
# ----------------------------------------------------------------------------------------------
SKIN_TONES = {  # light -> deep; any "#RRGGBB" is also accepted
    "porcelain": "#FBE3D0", "light": "#F1C9A5", "tan": "#D9A66F", "golden": "#C68642",
    "caramel": "#A8693A", "brown": "#8D5524", "deep": "#5C3A21", "ebony": "#3B2417",
}
HAIR_COLORS = {
    "black": "#1B1B1F", "brown": "#4A2F1D", "auburn": "#7A3B1E", "blonde": "#D8B25A",
    "ginger": "#B5481F", "gray": "#9A9AA5", "white": "#E8E8EE", "blue": "#3B6FD8",
    "pink": "#E26BA5", "green": "#3FAE6A", "purple": "#7A4BC4",
}
EYE_COLORS = {"brown": "#5B3A1E", "hazel": "#8A6A2F", "green": "#3F8F4F", "blue": "#3B6FD8",
              "gray": "#7C8794", "violet": "#7A4BC4"}
CLOTH_COLORS = {
    "red": "#D63A3A", "orange": "#E8803A", "yellow": "#F0C93A", "green": "#3FAE6A",
    "teal": "#2FA8A0", "blue": "#3B6FD8", "navy": "#27346B", "purple": "#7A4BC4",
    "pink": "#E26BA5", "white": "#F2F2F2", "gray": "#8C8C99", "black": "#2A2A33",
    "brown": "#7A4B2A", "khaki": "#B9A672",
}
GENDERS = ["female", "male", "nonbinary"]           # free text is also accepted ("other")
BODY_TYPES = ["slim", "average", "broad", "stocky"]
HAIR_STYLES = ["short", "buzz", "long", "ponytail", "bun", "curly", "bald"]
TOPS = ["tee", "hoodie", "buttonup", "apron", "tank", "dress"]
BOTTOMS = ["jeans", "shorts", "skirt", "slacks"]
SHOES = ["sneakers", "boots", "sandals"]
ACCESSORIES = ["none", "glasses", "cap", "scarf", "headband"]
EXPRESSIONS = ["neutral", "happy", "worried", "surprised"]
POSES = ["idle", "point", "wave", "cheer", "worry", "carry", "shrug", "hips"]

OUTLINE = (26, 20, 35)


def hex_to_rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def resolve(value, table, default):
    """name -> rgb; '#rrggbb' -> rgb; anything unknown -> default."""
    v = str(value or "").strip().lower()
    if v in table:
        return hex_to_rgb(table[v])
    if len(v) == 7 and v.startswith("#"):
        try:
            return hex_to_rgb(v)
        except ValueError:
            pass
    return hex_to_rgb(table[default])


# ----------------------------------------------------------------------------------------------
# 2. THE CHARACTER PROFILE (this is what gets saved and handed to the renderer)
# ----------------------------------------------------------------------------------------------
@dataclass
class CharacterProfile:
    name: str = "Shopkeeper"
    gender: str = "nonbinary"
    silhouette: str = "auto"      # auto | feminine | masculine | neutral  (auto follows gender)
    body_type: str = "average"
    skin_tone: str = "tan"
    hair_style: str = "short"
    hair_color: str = "brown"
    eye_color: str = "brown"
    top: str = "tee"
    top_color: str = "blue"
    apron_color: str = ""         # empty = use the business brand colour
    bottom: str = "jeans"
    bottom_color: str = "navy"
    shoes: str = "sneakers"
    shoe_color: str = "white"
    accessory: str = "none"
    accessory_color: str = "red"

    # -- helpers -----------------------------------------------------------------------------
    @classmethod
    def from_dict(cls, d):
        names = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in (d or {}).items() if k in names}).cleaned()

    @classmethod
    def load(cls, path):
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return cls.from_dict(data.get("character", data))

    def save(self, path):
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(asdict(self), fh, indent=2)

    def cleaned(self):
        """Replace any unknown choice with a safe default so the renderer never crashes."""
        def pick(val, options, default):
            return val if val in options else default
        self.name = (str(self.name or "Shopkeeper").strip() or "Shopkeeper")[:24]
        self.gender = (str(self.gender or "nonbinary").strip().lower() or "nonbinary")[:24]
        self.silhouette = pick(self.silhouette, ["auto", "feminine", "masculine", "neutral"], "auto")
        self.body_type = pick(self.body_type, BODY_TYPES, "average")
        self.hair_style = pick(self.hair_style, HAIR_STYLES, "short")
        self.top = pick(self.top, TOPS, "tee")
        self.bottom = pick(self.bottom, BOTTOMS, "jeans")
        self.shoes = pick(self.shoes, SHOES, "sneakers")
        self.accessory = pick(self.accessory, ACCESSORIES, "none")
        return self

    def effective_silhouette(self):
        if self.silhouette != "auto":
            return self.silhouette
        return {"female": "feminine", "male": "masculine"}.get(self.gender, "neutral")

    @classmethod
    def randomized(cls, rng=None):
        r = rng or random
        gender = r.choice(GENDERS)
        return cls(
            gender=gender, body_type=r.choice(BODY_TYPES), skin_tone=r.choice(list(SKIN_TONES)),
            hair_style=r.choice(HAIR_STYLES), hair_color=r.choice(list(HAIR_COLORS)),
            eye_color=r.choice(list(EYE_COLORS)), top=r.choice(TOPS),
            top_color=r.choice(list(CLOTH_COLORS)), bottom=r.choice(BOTTOMS),
            bottom_color=r.choice(list(CLOTH_COLORS)), shoes=r.choice(SHOES),
            shoe_color=r.choice(list(CLOTH_COLORS)), accessory=r.choice(ACCESSORIES),
            accessory_color=r.choice(list(CLOTH_COLORS)),
        ).cleaned()


# ----------------------------------------------------------------------------------------------
# 3. THE SPRITE (a small dict of pixels; 24 x 32 frame so every pose lines up on the same feet)
# ----------------------------------------------------------------------------------------------
FRAME_X0, FRAME_Y0, FRAME_W, FRAME_H = -4, -1, 24, 32


class Sprite:
    """pixels: {(x, y): (r, g, b)} in frame coordinates, origin top-left, 24 x 32."""
    w, h = FRAME_W, FRAME_H

    def __init__(self, pixels=None):
        self.pixels = pixels or {}

    def flipped(self):
        return Sprite({(FRAME_W - 1 - x, y): c for (x, y), c in self.pixels.items()})

    def stamp(self, set_px, left, top, scale=1):
        """Call set_px(x, y, (r, g, b)) for every pixel. `scale` makes each pixel NxN."""
        for (x, y), c in self.pixels.items():
            for dy in range(scale):
                for dx in range(scale):
                    set_px(left + x * scale + dx, top + y * scale + dy, c)


class _Draft:
    """Scratch canvas in 'design coordinates' (body centred on x = 7.5, rows 0..29)."""

    def __init__(self):
        self.p = {}

    def set(self, x, y, c):
        if c is not None:
            self.p[(x, y)] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, c)

    def finish(self):
        """Add the dark 8-bit outline and convert to frame coordinates."""
        out = {}
        for (x, y), c in self.p.items():
            out[(x, y)] = c
        for (x, y) in list(self.p):
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (nx, ny) not in self.p:
                    out[(nx, ny)] = OUTLINE
        framed = {}
        for (x, y), c in out.items():
            fx, fy = x - FRAME_X0, y - FRAME_Y0
            if 0 <= fx < FRAME_W and 0 <= fy < FRAME_H:
                framed[(fx, fy)] = c
        return Sprite(framed)


# arm segments: (outward steps, rows down from shoulder, part)  part: u=upper l=lower h=hand
_ARMS = {
    "down":  [(0, 0, "u"), (0, 1, "u"), (0, 2, "u"), (0, 3, "l"), (0, 4, "l"), (0, 5, "l"), (0, 6, "h"), (0, 7, "h")],
    "out":   [(0, 0, "u"), (1, 1, "u"), (2, 1, "l"), (3, 1, "l"), (4, 1, "h"), (5, 1, "h")],
    "up":    [(0, 0, "u"), (1, -1, "u"), (1, -2, "l"), (1, -3, "l"), (1, -4, "h")],
    "worry": [(0, 0, "u"), (1, -1, "u"), (1, -2, "l"), (0, -3, "l"), (-1, -3, "h")],
    "carry": [(0, 0, "u"), (0, 1, "u"), (0, 2, "l"), (-1, 3, "l"), (-2, 3, "h")],
    "shrug": [(0, 0, "u"), (0, 1, "u"), (1, 2, "l"), (2, 2, "l"), (3, 1, "h")],
    "hip":   [(0, 0, "u"), (1, 1, "u"), (1, 2, "l"), (0, 3, "l"), (-1, 3, "h")],
}
_POSE_ARMS = {  # pose -> (left arm, right arm)  [left/right as seen on screen before any flip]
    "idle": ("down", "down"), "point": ("down", "out"), "wave": ("down", "up"),
    "cheer": ("up", "up"), "worry": ("worry", "worry"), "carry": ("carry", "carry"),
    "shrug": ("shrug", "shrug"), "hips": ("hip", "hip"),
}
_BODY_X = {"slim": (5, 10), "average": (4, 11), "broad": (3, 12), "stocky": (3, 12)}
_LEG_W = {"slim": 2, "average": 3, "broad": 4, "stocky": 4}
_SLEEVE = {"tee": "short", "hoodie": "long", "buttonup": "long", "apron": "short", "tank": "none", "dress": "none"}


def _torso_span(body, sil, row):
    x0, x1 = _BODY_X[body]
    if body == "stocky" and row <= 12:
        x0, x1 = 4, 11
    if sil == "masculine" and row <= 12 and x0 >= 4:
        x0, x1 = x0 - 1, x1 + 1                       # broader shoulders
    if sil == "feminine":
        if x1 - x0 >= 7 and 14 <= row <= 15:
            x0, x1 = x0 + 1, x1 - 1                   # waist
        if body in ("slim", "average") and row >= 18:
            x0, x1 = x0 - 1, x1 + 1                   # hips
    return x0, x1


def build_sprite(character, pose="idle", expression="neutral", flip=False, held=None, brand_color=None):
    """
    Returns a Sprite for this character.
      pose        one of POSES
      expression  one of EXPRESSIONS
      flip        mirror left/right (face the other way)
      held        optional {(dx, dy): (r,g,b)} pixels drawn in front of the torso for the 'carry' pose
                  (the scene renderer can pass a small inventory item here; default is a shipping box)
      brand_color optional rgb or '#hex' -- used for the apron when the player did not pick one
    """
    ch = character if isinstance(character, CharacterProfile) else CharacterProfile.from_dict(character)
    sil, body = ch.effective_silhouette(), ch.body_type
    skin = resolve(ch.skin_tone, SKIN_TONES, "tan")
    skin_d = shade(skin, 0.82)
    hair = resolve(ch.hair_color, HAIR_COLORS, "brown")
    hair_d = shade(hair, 0.72)
    eye = shade(resolve(ch.eye_color, EYE_COLORS, "brown"), 0.8)
    top_c = resolve(ch.top_color, CLOTH_COLORS, "blue")
    top_d = shade(top_c, 0.78)
    bot_c = resolve(ch.bottom_color, CLOTH_COLORS, "navy")
    shoe_c = resolve(ch.shoe_color, CLOTH_COLORS, "white")
    acc_c = resolve(ch.accessory_color, CLOTH_COLORS, "red")
    if ch.apron_color:
        apron_c = resolve(ch.apron_color, CLOTH_COLORS, "red")
    elif brand_color:
        apron_c = hex_to_rgb(brand_color) if isinstance(brand_color, str) else tuple(brand_color)
    else:
        apron_c = resolve("red", CLOTH_COLORS, "red")
    apron_d = shade(apron_c, 0.78)
    s = _Draft()

    x0, x1 = _BODY_X[body]
    lw = _LEG_W[body]
    lx = (x0, x0 + lw - 1)            # left leg columns
    rx = (x1 - lw + 1, x1)            # right leg columns

    # ---- legs (skin first, clothing over it) ----
    for y in range(20, 28):
        s.rect(lx[0], y, lx[1], y, skin)
        s.rect(rx[0], y, rx[1], y, skin)
    if ch.top == "dress":
        a, b = _torso_span(body, sil, 19)
        s.rect(a, 20, b, 21, top_c)
        s.rect(a - 1, 22, b + 1, 23, top_c)
        s.rect(a - 1, 23, b + 1, 23, top_d)
    elif ch.bottom in ("jeans", "slacks"):
        s.rect(x0, 20, x1, 21, bot_c)
        s.rect(lx[0], 22, lx[1], 27, bot_c)
        s.rect(rx[0], 22, rx[1], 27, bot_c)
        s.rect(x0, 20, x1, 20, shade(bot_c, 0.8))        # waistband
    elif ch.bottom == "shorts":
        s.rect(x0, 20, x1, 21, bot_c)
        s.rect(lx[0], 22, lx[1], 23, bot_c)
        s.rect(rx[0], 22, rx[1], 23, bot_c)
        s.rect(x0, 20, x1, 20, shade(bot_c, 0.8))
    elif ch.bottom == "skirt":
        s.rect(x0, 20, x1, 21, bot_c)
        s.rect(x0 - 1, 22, x1 + 1, 23, bot_c)
        s.rect(x0 - 1, 23, x1 + 1, 23, shade(bot_c, 0.8))

    # ---- shoes ----
    if ch.shoes == "sneakers":
        s.rect(lx[0] - 1, 28, lx[1], 28, shoe_c)
        s.rect(rx[0], 28, rx[1] + 1, 28, shoe_c)
        s.rect(lx[0] - 1, 29, lx[1], 29, (238, 238, 238))
        s.rect(rx[0], 29, rx[1] + 1, 29, (238, 238, 238))
    elif ch.shoes == "boots":
        boot_d = shade(shoe_c, 0.7)
        for (a, b), ext in ((lx, (-1, 0)), (rx, (0, 1))):
            s.rect(a, 26, b, 27, shoe_c)
            s.rect(a + ext[0], 28, b + ext[1], 28, shoe_c)
            s.rect(a + ext[0], 29, b + ext[1], 29, boot_d)
    else:  # sandals
        s.rect(lx[0] - 1, 28, lx[1], 28, skin)
        s.rect(rx[0], 28, rx[1] + 1, 28, skin)
        s.rect(lx[0] - 1, 29, lx[1], 29, shoe_c)
        s.rect(rx[0], 29, rx[1] + 1, 29, shoe_c)

    # ---- hair that hangs BEHIND the body (so arms and clothes stay visible) ----
    if ch.hair_style == "long":
        la, rb = _torso_span(body, sil, 11)
        s.rect(3, 4, 4, 10, hair); s.rect(11, 4, 12, 10, hair)
        s.rect(la - 2, 10, la - 2, 14, hair_d); s.rect(rb + 2, 10, rb + 2, 14, hair_d)   # strands outside the arms

    # ---- torso + top ----
    for row in range(11, 20):
        a, b = _torso_span(body, sil, row)
        s.rect(a, row, b, row, top_c)
    mid = (7, 8)
    if ch.top == "hoodie":
        a, b = _torso_span(body, sil, 17)
        s.rect(a + 2, 17, b - 2, 18, top_d)                # kangaroo pocket
        s.rect(6, 11, 9, 11, top_d)                        # hood collar
    elif ch.top == "buttonup":
        s.rect(7, 12, 7, 19, top_d)
        s.rect(7, 11, 8, 11, (240, 240, 240))
    elif ch.top == "tank":
        s.rect(*(_torso_span(body, sil, 11)[0], 11, _torso_span(body, sil, 11)[0] + 1, 11), skin)
        s.rect(_torso_span(body, sil, 11)[1] - 1, 11, _torso_span(body, sil, 11)[1], 11, skin)
    elif ch.top == "apron":
        for row in range(13, 20):
            a, b = _torso_span(body, sil, row)
            s.rect(a + 1, row, b - 1, row, apron_c)
        a, b = _torso_span(body, sil, 12)
        s.rect(a + 2, 11, a + 2, 12, apron_c)
        s.rect(b - 2, 11, b - 2, 12, apron_c)
        s.rect(6, 17, 9, 18, apron_d)                      # pocket
    elif ch.top == "dress":
        s.rect(7, 11, 8, 11, top_d)
    # neck
    s.rect(7, 10, 8, 10, skin_d)

    # ---- arms ----
    sleeve = _SLEEVE[ch.top]
    left_arm, right_arm = (_ARMS[n] for n in _POSE_ARMS.get(pose, _POSE_ARMS["idle"]))
    a11, b11 = _torso_span(body, sil, 11)
    sleeve_c = apron_c if False else top_c
    for side, segs, ax in ((-1, left_arm, a11 - 1), (1, right_arm, b11 + 1)):
        for out, dy, part in segs:
            x, y = ax + side * out, 11 + dy
            use = skin
            if part == "u" and sleeve in ("short", "long"):
                use = sleeve_c
            elif part == "l" and sleeve == "long":
                use = sleeve_c
            s.set(x, y, use)

    # ---- held item (carry pose, or whenever `held` is given) ----
    if held or pose == "carry":
        if held:
            for (dx, dy), c in held.items():
                s.set(dx, dy, c)
        else:
            box, box_d, box_l = (176, 124, 70), (132, 90, 50), (206, 158, 98)
            s.rect(6, 14, 9, 18, box)
            s.rect(6, 14, 9, 14, box_l)
            s.rect(6, 18, 9, 18, box_d)
            s.rect(7, 15, 8, 15, (240, 232, 214))

    # ---- head ----
    s.rect(5, 2, 10, 2, skin)
    s.rect(4, 3, 11, 8, skin)
    s.rect(5, 9, 10, 9, skin_d)
    _draw_face(s, expression, skin, eye, hair)
    _draw_hair(s, ch.hair_style, hair, hair_d)
    _draw_accessory(s, ch.accessory, acc_c, hair)
    if ch.accessory == "scarf":
        pass  # drawn in _draw_accessory (needs to sit over the neck/torso)

    sprite = s.finish()
    return sprite.flipped() if flip else sprite


def _draw_face(s, expr, skin, eye, hair):
    white = (245, 245, 245)
    mouth = mix(skin, (140, 45, 58), 0.7)
    # eyes: white outer pixel + coloured iris
    s.set(5, 6, white); s.set(6, 6, eye)
    s.set(10, 6, white); s.set(9, 6, eye)
    if expr == "surprised":
        s.set(6, 5, eye); s.set(9, 5, eye)
        s.rect(7, 8, 8, 9, mouth)
    elif expr == "worried":
        s.set(5, 5, hair); s.set(6, 4, hair)
        s.set(10, 5, hair); s.set(9, 4, hair)
        s.rect(7, 8, 8, 8, mouth)
        s.set(6, 9, mouth); s.set(9, 9, mouth)
    elif expr == "happy":
        s.set(6, 7, mouth); s.set(9, 7, mouth)
        s.rect(7, 8, 8, 8, mouth)
        s.set(5, 7, mix(skin, (230, 110, 120), 0.45)); s.set(10, 7, mix(skin, (230, 110, 120), 0.45))
    else:
        s.rect(7, 8, 8, 8, mouth)


def _draw_hair(s, style, h, hd):
    if style == "bald":
        return
    if style == "buzz":
        s.rect(5, 2, 10, 2, hd); s.rect(4, 3, 11, 3, hd)
        return
    # base cap of hair for every other style
    s.rect(5, 1, 10, 1, h)
    s.rect(4, 2, 11, 3, h)
    s.rect(4, 3, 5, 3, hd); s.rect(10, 3, 11, 3, hd)
    s.set(4, 4, h); s.set(11, 4, h)
    if style == "short":
        s.set(4, 5, h); s.set(11, 5, h)
    elif style == "long":
        s.set(4, 5, h); s.set(11, 5, h); s.set(4, 6, h); s.set(11, 6, h)
    elif style == "ponytail":
        s.set(4, 5, h); s.set(11, 5, h)
        s.rect(12, 3, 12, 10, h); s.rect(13, 5, 13, 11, hd)
    elif style == "bun":
        s.rect(7, -1, 8, 0, h); s.rect(6, 0, 9, 0, hd)
        s.set(4, 5, h); s.set(11, 5, h)
    elif style == "curly":
        s.rect(5, 0, 10, 0, h); s.rect(3, 1, 12, 3, h)
        s.rect(3, 4, 3, 7, h); s.rect(12, 4, 12, 7, h)
        s.set(2, 3, hd); s.set(13, 3, hd); s.set(6, 0, hd); s.set(9, 0, hd)


def _draw_accessory(s, acc, c, hair):
    d = shade(c, 0.75)
    if acc == "glasses":
        fr = (36, 36, 44)
        for x, y in ((5, 5), (6, 5), (7, 5), (5, 6), (7, 6), (8, 5), (9, 5), (10, 5), (8, 6), (10, 6)):
            s.set(x, y, fr)
    elif acc == "cap":
        s.rect(5, 0, 10, 0, c); s.rect(4, 1, 11, 3, c)
        s.rect(4, 3, 11, 3, d); s.rect(11, 3, 13, 3, d)     # brim
    elif acc == "scarf":
        s.rect(6, 10, 9, 11, c); s.rect(6, 11, 9, 11, d); s.rect(9, 12, 10, 14, c)
    elif acc == "headband":
        s.rect(4, 3, 11, 3, c)


# ----------------------------------------------------------------------------------------------
# 4. SCENE CASTING -- which pose + expression the hero uses in each of the 34 scenes
# ----------------------------------------------------------------------------------------------
SCENE_CASTING = {
    # Stage 1
    "day_one": ("hips", "neutral"), "getting_online": ("point", "happy"),
    "catalog_first": ("point", "neutral"), "budget_check": ("shrug", "worried"),
    # Stage 2 - storage
    "first_customer": ("carry", "happy"), "storage_decision": ("shrug", "neutral"),
    "storage_mistake": ("worry", "worried"), "storage_explain": ("point", "neutral"),
    "storage_right": ("cheer", "happy"), "iam_foreshadow": ("shrug", "surprised"),
    "handoff": ("hips", "happy"),
    # Stage 3 - compute
    "compute_decision": ("shrug", "neutral"), "compute_bill": ("worry", "surprised"),
    "compute_right": ("hips", "happy"),
    # Stage 4 - networking
    "request_journey": ("point", "neutral"), "request_wrong_name": ("shrug", "worried"),
    "request_hops": ("point", "happy"),
    # Stage 5 - scaling
    "rush": ("worry", "surprised"), "rush_bottleneck": ("point", "worried"),
    "rush_more_instances": ("worry", "worried"), "rush_wrong_guess": ("shrug", "worried"),
    "rush_fixed": ("cheer", "happy"),
    # Stage 6 - IAM
    "iam_decision": ("point", "neutral"), "iam_mistake": ("worry", "surprised"),
    "iam_right": ("hips", "happy"),
    # Stage 7 - CI/CD
    "release": ("shrug", "neutral"), "release_fail": ("worry", "worried"),
    "release_gate": ("hips", "neutral"),
    # Stage 8 - monitoring
    "slowdown": ("worry", "worried"), "slowdown_wrong_guess": ("shrug", "worried"),
    "slowdown_evidence": ("point", "happy"), "slowdown_wrong_cause": ("shrug", "worried"),
    # Capstone
    "capstone_tradeoff": ("hips", "neutral"), "finale": ("cheer", "happy"),
}
ALL_SCENE_IDS = list(SCENE_CASTING)
assert len(ALL_SCENE_IDS) == 34


def pose_for_scene(scene_id):
    return SCENE_CASTING.get(scene_id, ("idle", "neutral"))


# ----------------------------------------------------------------------------------------------
# 5. DRAWING THE HERO INTO A SCENE
# ----------------------------------------------------------------------------------------------
_cache = {}


def stamp_character(set_px, character, scene_id, x, ground_y, scale=1, flip=False,
                    held=None, brand_color=None, pose=None, expression=None):
    """
    Draw the player's character into a scene.
      set_px     function(x, y, (r, g, b)) that paints ONE pixel of your 256x144 canvas
      character  CharacterProfile | dict (profile["character"]) | path to character.json
      scene_id   one of the 34 scene ids (picks pose + expression); `pose` / `expression` override
      x          horizontal CENTRE of the character on the canvas
      ground_y   canvas row where the feet end (bottom outline row)
      held       optional inventory-item pixels for the carry pose (see build_sprite)
    """
    if isinstance(character, str):
        character = CharacterProfile.load(character)
    cp, ce = pose_for_scene(scene_id)
    pose, expression = pose or cp, expression or ce
    key = (json.dumps(asdict(character) if isinstance(character, CharacterProfile) else character, sort_keys=True),
           pose, expression, flip, str(brand_color), bool(held))
    sprite = _cache.get(key) if not held else None
    if sprite is None:
        sprite = build_sprite(character, pose, expression, flip, held, brand_color)
        if not held:
            _cache[key] = sprite
    left = int(x - (FRAME_W * scale) // 2)
    top = int(ground_y - (FRAME_H - 1) * scale)
    sprite.stamp(set_px, left, top, scale)
    return sprite


def array_setter(arr, flip_y=False, alpha=255):
    """
    Adapter for a numpy canvas shaped (H, W, 3 or 4).  Works with the scene renderer if it paints
    into an array.  Blender image buffers are bottom-up, so pass flip_y=True for those.
    """
    h, w = arr.shape[0], arr.shape[1]
    ch = arr.shape[2]

    def _set(x, y, c):
        if 0 <= x < w and 0 <= y < h:
            yy = h - 1 - y if flip_y else y
            arr[yy, x, 0], arr[yy, x, 1], arr[yy, x, 2] = c
            if ch == 4:
                arr[yy, x, 3] = alpha
    return _set


# ----------------------------------------------------------------------------------------------
# 6. PNG OUTPUT / PREVIEWS (no Pillow needed)
# ----------------------------------------------------------------------------------------------
def write_png(path, width, height, rgba_rows):
    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + bytes(r) for r in rgba_rows)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def render_sheet(character, path, poses=None, scale=6, bg="#EAD9B0", brand_color=None):
    """Save a PNG showing the character in several poses/expressions side by side."""
    ch = character if isinstance(character, CharacterProfile) else CharacterProfile.from_dict(character)
    combos = poses or [("idle", "neutral"), ("point", "happy"), ("wave", "happy"), ("cheer", "happy"),
                       ("worry", "worried"), ("shrug", "surprised"), ("hips", "neutral"), ("carry", "happy")]
    pad = 2
    W = (FRAME_W + pad) * len(combos) * scale + pad * scale
    H = (FRAME_H + 2 * pad) * scale
    bgc = hex_to_rgb(bg)
    rows = [bytearray(bytes(bgc + (255,)) * W) for _ in range(H)]

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            rows[y][x * 4:x * 4 + 4] = bytes(c + (255,))
    for i, (p, e) in enumerate(combos):
        spr = build_sprite(ch, p, e, brand_color=brand_color)
        spr.stamp(put, pad * scale + i * (FRAME_W + pad) * scale, pad * scale, scale)
    write_png(path, W, H, rows)
    return path


def ansi_preview(sprite):
    """Terminal preview using half-block characters (needs a 24-bit-colour terminal; Colab is fine)."""
    lines = []
    for y in range(0, FRAME_H, 2):
        line = ""
        for x in range(FRAME_W):
            t, b = sprite.pixels.get((x, y)), sprite.pixels.get((x, y + 1))
            if t is None and b is None:
                line += " "
            elif t is not None and b is not None:
                line += "\x1b[38;2;%d;%d;%dm\x1b[48;2;%d;%d;%dm\u2580\x1b[0m" % (*t, *b)
            elif t is not None:
                line += "\x1b[38;2;%d;%d;%dm\u2580\x1b[0m" % t
            else:
                line += "\x1b[38;2;%d;%d;%dm\u2584\x1b[0m" % b
        lines.append(line)
    return "\n".join(lines)


# ----------------------------------------------------------------------------------------------
# 7. THE CREATOR SCREENS
# ----------------------------------------------------------------------------------------------
_MENU = [  # (field, title, options)
    ("gender", "GENDER", GENDERS + ["(type your own)"]),
    ("body_type", "BODY TYPE", BODY_TYPES),
    ("skin_tone", "SKIN TONE  (or type a #hex)", list(SKIN_TONES)),
    ("hair_style", "HAIR STYLE", HAIR_STYLES),
    ("hair_color", "HAIR COLOUR (or #hex)", list(HAIR_COLORS)),
    ("eye_color", "EYE COLOUR", list(EYE_COLORS)),
    ("top", "TOP", TOPS),
    ("top_color", "TOP COLOUR (or #hex)", list(CLOTH_COLORS)),
    ("bottom", "BOTTOM  (ignored when the top is a dress)", BOTTOMS),
    ("bottom_color", "BOTTOM COLOUR (or #hex)", list(CLOTH_COLORS)),
    ("shoes", "SHOES", SHOES),
    ("shoe_color", "SHOE COLOUR (or #hex)", list(CLOTH_COLORS)),
    ("accessory", "ACCESSORY", ACCESSORIES),
    ("accessory_color", "ACCESSORY COLOUR (or #hex)", list(CLOTH_COLORS)),
]


def run_wizard(existing=None, brand_color=None):
    ch = existing or CharacterProfile()
    print("\n=== CREATE YOUR SHOPKEEPER ===")
    print("Enter = keep the current choice, a number = pick it, r = random for this step.\n")
    name = input("Name your character [%s]: " % ch.name).strip()
    if name:
        ch.name = name
    for field, title, options in _MENU:
        print("\n" + ansi_preview(build_sprite(ch, "idle", "happy", brand_color=brand_color)))
        print("\n-- %s  (now: %s)" % (title, getattr(ch, field)))
        print("   " + "   ".join("%d) %s" % (i + 1, o) for i, o in enumerate(options)))
        ans = input("   > ").strip()
        if not ans:
            continue
        if ans.lower() == "r":
            setattr(ch, field, random.choice([o for o in options if not o.startswith("(")]))
        elif ans.isdigit() and 1 <= int(ans) <= len(options):
            val = options[int(ans) - 1]
            if val.startswith("("):
                val = input("   type it: ").strip() or getattr(ch, field)
            setattr(ch, field, val)
        else:
            setattr(ch, field, ans.lower())
        ch.cleaned()
    print("\n" + ansi_preview(build_sprite(ch, "cheer", "happy", brand_color=brand_color)))
    print("\nMeet %s!" % ch.name)
    return ch


def launch_gradio(out_path="character.json", brand_color=None):
    import gradio as gr
    import numpy as np

    def render(*vals):
        ch = CharacterProfile.from_dict(dict(zip([m[0] for m in _MENU], vals)))
        tiles = []
        for p, e in (("idle", "neutral"), ("point", "happy"), ("cheer", "happy"), ("worry", "worried")):
            spr = build_sprite(ch, p, e, brand_color=brand_color)
            img = np.full((FRAME_H, FRAME_W, 3), (234, 217, 176), dtype=np.uint8)
            for (x, y), c in spr.pixels.items():
                img[y, x] = c
            tiles.append(img)
        sheet = np.concatenate(tiles, axis=1).repeat(8, axis=0).repeat(8, axis=1)
        return sheet

    def save(name, *vals):
        d = dict(zip([m[0] for m in _MENU], vals))
        d["name"] = name
        ch = CharacterProfile.from_dict(d)
        ch.save(out_path)
        return out_path

    with gr.Blocks(title="Create your shopkeeper") as ui:
        gr.Markdown("## Create your shopkeeper")
        name = gr.Textbox(label="Name", value="Shopkeeper")
        controls = []
        for field, title, options in _MENU:
            opts = [o for o in options if not o.startswith("(")]
            controls.append(gr.Dropdown(opts, value=getattr(CharacterProfile(), field),
                                        label=title.split("(")[0].strip().title(), allow_custom_value=True))
        view = gr.Image(label="Preview", interactive=False)
        btn = gr.Button("Save character")
        out = gr.File(label="character.json")
        for c in controls:
            c.change(render, controls, view)
        ui.load(render, controls, view)
        btn.click(save, [name] + controls, out)
    ui.launch()


def merge_into_profile(profile_json_path, character_json_path, out_path=None):
    """Embed character.json under the key "character" in profile.json (so one file drives the render)."""
    with open(profile_json_path, "r", encoding="utf-8") as fh:
        profile = json.load(fh)
    profile["character"] = asdict(CharacterProfile.load(character_json_path))
    with open(out_path or profile_json_path, "w", encoding="utf-8") as fh:
        json.dump(profile, fh, indent=2)
    return profile


def main(argv=None):
    ap = argparse.ArgumentParser(description="RPG-style 8-bit character creator")
    ap.add_argument("--out", default="character.json", help="where to save the character")
    ap.add_argument("--load", help="start from an existing character.json")
    ap.add_argument("--random", action="store_true", help="roll a random character (no questions)")
    ap.add_argument("--sheet", help="also write a pose-sheet PNG here")
    ap.add_argument("--brand", help="brand colour #hex (default apron colour)")
    ap.add_argument("--gradio", action="store_true", help="point-and-click creator")
    ap.add_argument("--merge", metavar="PROFILE_JSON", help="embed the character into this profile.json")
    a = ap.parse_args(argv)
    if a.gradio:
        return launch_gradio(a.out, a.brand)
    ch = CharacterProfile.load(a.load) if a.load else CharacterProfile()
    if a.random:
        ch = CharacterProfile.randomized()
    elif not a.load or sys.stdin.isatty():
        ch = run_wizard(ch, a.brand)
    ch.save(a.out)
    print("saved", a.out)
    if a.sheet:
        print("sheet", render_sheet(ch, a.sheet, brand_color=a.brand))
    if a.merge:
        merge_into_profile(a.merge, a.out)
        print("merged into", a.merge)


# ----------------------------------------------------------------------------------------------
# INTEGRATION NOTES
# ----------------------------------------------------------------------------------------------
# A) business_profile.py -- add one flag and one line:
#       ap.add_argument("--character", help="path to character.json from character_creator.py")
#       ...
#       if args.character:
#           from character_creator import CharacterProfile
#           profile["character"] = asdict(CharacterProfile.load(args.character))
#       profile["brand_color"] = profile.get("brand_color") or <your existing brand/accent colour>
#    (or skip the edit and run:  python character_creator.py --load character.json --merge profile.json)
#
# B) scene_renderer.py -- wherever the shopkeeper is currently drawn, replace that call with:
#       from character_creator import stamp_character
#       char = profile.get("character")
#       if char:
#           stamp_character(set_px, char, scene_id, x=SHOPKEEPER_X, ground_y=SHOPKEEPER_GROUND_Y,
#                           brand_color=profile.get("brand_color"), held=<optional item pixels>)
#       else:
#           ... existing default shopkeeper ...
#    `set_px(x, y, (r, g, b))` is whatever single-pixel painter the renderer already uses at its
#    256x144 resolution. For a numpy canvas use:  set_px = array_setter(canvas)  (flip_y=True if the
#    buffer is bottom-up, as Blender images are). The character is 24x32 px, so it fits the existing
#    x5 upscale (24*5 = 120 px wide in the final 1280x720 image) with no changes to the scaling step.
#
# C) Order of operations for the player (this is the new "RPG start screen"):
#       python character_creator.py --out character.json --brand "#C0392B"
#       python business_profile.py --name "..." --type "..." --items "..." --character character.json --out profile.json
#       blender -b -P scene_renderer.py -- --profile profile.json --out <scenes-dir> --previews <previews-dir>
#
# D) Inventory in the hero's hands: in `first_customer` (carry pose) pass `held=` pixels shaped like the
#    FIRST inventory item the renderer already knows how to draw (coordinates in design space: the hands
#    meet around x 6..9, y 14..18), otherwise a plain shipping box is shown.

if __name__ == "__main__":
    main()

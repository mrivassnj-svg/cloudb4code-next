"""
scene_renderer.py - builds the 34 story scenes in Blender and renders them as 8-bit pixel art.

Every scene is made of flat-coloured blocks from one warm palette, seen from the side through an
orthographic camera. Blender renders each one at low resolution with anti-aliasing off and object
outlines on, then the script blows it up with nearest-neighbour scaling, so pixels stay chunky.
No text anywhere, matching the prompt rules.

ADAPTS TO EACH BUSINESS: pass --profile profile.json (made by business_profile.py or the
scene_studio.py app). The profile sets the inventory (drawn as pixel items on shelves, in photos,
on the sign and counter), brand colours (facade, awning, roof), the owner's look, per-scene sky
overrides, and how the shelves fill up as the story moves on. With no profile a generic shop is used.

If the profile carries a "character" (from the character creator), the player's own
shopkeeper is stamped into every scene instead of the default owner.

Run (tested on Blender 5.0.1; should work on 4.2+):
  blender -b -P scene_renderer.py                                   # all 34 scenes
  blender -b -P scene_renderer.py -- --only day_one,rush            # just some
  blender -b -P scene_renderer.py -- --out /path/to/project/assets/scenes --scale 6
  blender -b -P scene_renderer.py -- --keep day_one                 # also save day_one.blend to tweak
  blender -b -P scene_renderer.py -- --profile profiles/my-shop/profile.json
  blender -b -P scene_renderer.py -- --profile profile.json --inventory   # just the inventory preview

Output: <out>/<scene_id>.png for every scene (nothing else goes in there).
Preview grid and any --keep .blend files go to ./scene_previews (override with --previews DIR).
Default --out is ./assets/scenes next to this script.
"""
import bpy, bmesh, math, os, sys, random
import numpy as np

# Character creator (the player's own shopkeeper). The creator lives next
# to this script; when the business profile carries a "character", the 3D
# owner is not drawn and the player's sprite is stamped into the pixel
# buffer instead (see _stamp_hero). Without a character nothing changes.
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
try:
    from character_creator import SCENE_CASTING, build_sprite
except Exception:  # creator missing — renders fall back to the default owner
    SCENE_CASTING, build_sprite = {}, None

HERO = None            # the player's character dict, or None (default owner)
HERO_MODE = os.environ.get("SCENE_HERO_MODE", "stretch")  # "stretch" | "native"

# ------------------------------------------------------------------ settings
BASE_W, BASE_H = 256, 144          # the "pixel" resolution
SCALE = 5                          # upscale factor -> 1280 x 720
CAM_Z, ORTHO = 2.9, 12.0           # frame: x -6..6, z about -0.5..6.3

# ------------------------------------------------------------------ palette (sRGB hex)
HEX = dict(
    ink="1d1420", wood_dk="5a3221", wood="8b5a34", wood_lt="c48a52",
    wall="f1d6a8", wall_dk="d9b07e", floor="8a5a3c",
    paper="fbf3dd", cream="f6e2b3", white="ffffff",
    red="c8402e", red_dk="8a2a22", orange="ec8a2e", gold="f7c948", yellow="ffe27a",
    green="5ea044", green_dk="2f6a35", green_lt="9bd46a", teal="2f8a85",
    blue="4a74b4", navy="2a3358", sky_day="8fd0ea", sky_dawn="f7b679",
    sky_dusk="e2725b", night="1e2142", moon="fff4c8",
    skin1="f2b98c", skin2="b87a52", skin3="7a4a30",
    hair1="3b2418", hair2="1a1214", hair3="c08030",
    gray="8c8c94", gray_dk="4a4a55", gray_lt="cfcfd4", glass="bfe6ef", screen="6fd6c4",
    pink="e8869a", purple="7a5aa0", brown="a0663a", apron="3f7a62",
)

def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def C(col):
    h = HEX.get(col, col)
    return tuple(_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)

# ------------------------------------------------------------------ primitive meshes (shared)
_MESH = {}

def _mesh(kind):
    if kind in _MESH:
        return _MESH[kind]
    me = bpy.data.meshes.new("_" + kind)
    if kind == "tri":                                   # triangle prism, apex up
        v = [(-.5, -.5, -.5), (.5, -.5, -.5), (0, -.5, .5), (-.5, .5, -.5), (.5, .5, -.5), (0, .5, .5)]
        f = [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
        me.from_pydata(v, [], f)
    else:
        bm = bmesh.new()
        if kind == "box":
            bmesh.ops.create_cube(bm, size=1.0)
        else:                                           # cylinder
            bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.5, radius2=0.5, depth=1.0)
        bm.to_mesh(me)
        bm.free()
    _MESH[kind] = me
    return me

def _obj(kind, loc, scale, col, rot=(0, 0, 0)):
    ob = bpy.data.objects.new(kind, _mesh(kind))
    ob.location, ob.scale, ob.rotation_euler = loc, scale, rot
    ob.color = C(col)
    bpy.context.scene.collection.objects.link(ob)
    return ob

# Camera looks along +Y: x is right, z is up, smaller y is closer to the viewer.
def rect(cx, cz, w, h, col, y=0.0, d=0.4, rot=0.0):
    """Block centred at (cx, y, cz). rot = degrees counter-clockwise as the viewer sees it."""
    return _obj("box", (cx, y, cz), (w, d, h), col, (0, -math.radians(rot), 0))

def span(x0, z0, x1, z1, col, y=0.0, d=0.4):
    return rect((x0 + x1) / 2, (z0 + z1) / 2, abs(x1 - x0), abs(z1 - z0), col, y, d)

def disc(cx, cz, r, col, y=0.0, d=0.1):
    return _obj("cyl", (cx, y, cz), (2 * r, 2 * r, d), col, (math.radians(90), 0, 0))

def tri(cx, cz, w, h, col, y=0.0, d=0.4, rot=0.0):
    """Triangle, apex up before rotation (rot=180 points down, -90 points right)."""
    return _obj("tri", (cx, y, cz), (w, d, h), col, (0, -math.radians(rot), 0))

def bar(x0, z0, x1, z1, col, t=0.08, y=0.0, d=0.1):
    """Straight stroke between two points."""
    L = math.hypot(x1 - x0, z1 - z0)
    a = math.degrees(math.atan2(z1 - z0, x1 - x0))
    return rect((x0 + x1) / 2, (z0 + z1) / 2, L, t, col, y, d, a)

def dotted(pts, col, y=0.0, gap=0.32, size=0.12):
    """Dots along a polyline (list of (x, z))."""
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, z1 - z0) / gap))
        for i in range(n):
            t = i / n
            rect(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, size, size, col, y, 0.05)

def curve(p0, p1, p2, n=24):
    """Quadratic Bezier as a point list."""
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in (i / n for i in range(n + 1))]

# ------------------------------------------------------------------ business profile
DEFAULT_PROFILE = {
    "business": {"name": "Small Shop", "type": "general"}, "seed": 1,
    "brand": {"primary": "c8402e", "secondary": "8a2a22", "facade": "f6e2b3"},
    "owner": {"skin": "skin2", "hair": "hair1", "shirt": "f6e2b3", "apron": "3f7a62", "hat": None},
    "inventory": [
        {"name": "gift box", "archetype": "box", "main": "ec8a2e", "accent": "f6e2b3"},
        {"name": "bottle", "archetype": "bottle", "main": "2f8a85", "accent": "f6e2b3"},
        {"name": "honey jar", "archetype": "jar", "main": "f7c948", "accent": "c8402e"},
        {"name": "t-shirt", "archetype": "garment", "main": "4a74b4", "accent": "ffffff"},
        {"name": "plant", "archetype": "plant", "main": "5ea044", "accent": "a0663a"},
        {"name": "book", "archetype": "book", "main": "7a5aa0", "accent": "fbf3dd"}],
    "hero": 0, "stock_grows": True, "scene_overrides": {},
}
PROFILE = DEFAULT_PROFILE
STOCK = 1.0          # 0..1, how full shelves are in the current scene
OVERRIDE = {}        # per-scene overrides from the profile

def load_profile(path):
    import json
    global PROFILE, HERO
    with open(path) as f:
        p = json.load(f)
    merged = {**DEFAULT_PROFILE, **p}
    for k in ("brand", "owner"):
        merged[k] = {**DEFAULT_PROFILE[k], **(p.get(k) or {})}
    if not merged.get("inventory"):
        merged["inventory"] = DEFAULT_PROFILE["inventory"]
    PROFILE = merged
    ch = merged.get("character")
    HERO = ch if isinstance(ch, dict) else None
    for it in PROFILE["inventory"]:                     # make every profile colour part of the palette
        for k in ("main", "accent"):
            it[k] = str(it.get(k, "c8402e")).lstrip("#").lower()
            HEX.setdefault("p_" + it[k], it[k])
    for d in (PROFILE["brand"], PROFILE["owner"]):
        for k, v in d.items():
            if isinstance(v, str) and len(v.lstrip("#")) == 6 and v not in HEX:
                d[k] = v.lstrip("#").lower()
                HEX.setdefault("p_" + d[k], d[k])
    _PAL_CACHE.clear()

def inv():
    return PROFILE["inventory"]

def hero():
    return inv()[PROFILE.get("hero", 0) % len(inv())]

def brand(k):
    return PROFILE["brand"][k]

def sky_for(default):
    names = {"dawn": "sky_dawn", "day": "sky_day", "dusk": "sky_dusk", "night": "night"}
    s = OVERRIDE.get("sky")
    return names.get(s, s) if s else default

ITEM_W = {"bike": 1.25, "wheel": 0.75, "fruit": 0.8, "shoe": 0.8, "bread": 0.85}

def item(spec, cx, z0, s=0.6, y=0.0):
    """Draw one inventory item, base centred at (cx, z0), about s units tall. No text."""
    a, m, c = spec.get("archetype", "box"), spec.get("main", "ec8a2e"), spec.get("accent", "f6e2b3")
    v = int(spec.get("variant", 0)) % 3
    sx, sz = ((1.0, 1.0), (0.8, 1.22), (1.25, 0.78))[v]       # silhouette variant
    if a in ("bike", "wheel", "cookie", "fruit", "gem"):          # these keep their proportions
        sx = sz = 1.0
    sx, sz = sx * spec.get("size", 1.0), sz * spec.get("size", 1.0)
    d = 0.3 * s

    def P(x, z, w, h, col, dy=0.0, rot=0.0):
        if rot:
            return rect(cx + x * s * sx, z0 + z * s * sz, w * s * (sx + sz) / 2, h * s * (sx + sz) / 2, col, y + dy, d, rot)
        return rect(cx + x * s * sx, z0 + z * s * sz, w * s * sx, h * s * sz, col, y + dy, d, rot)

    def D(x, z, r, col, dy=0.0):
        return disc(cx + x * s * sx, z0 + z * s * sz, r * s * min(sx, sz), col, y + dy, 0.05)

    if a == "bottle":
        P(0, .3, .34, .6, m); P(0, .68, .14, .18, m); P(0, .8, .17, .08, c); P(0, .3, .34, .18, c, -.02)
    elif a == "jar":
        P(0, .24, .5, .48, m); P(0, .52, .54, .1, c); P(0, .24, .5, .16, "fbf3dd", -.02)
    elif a == "candle":
        P(0, .27, .36, .54, m); P(0, .1, .4, .08, c, -.02); P(0, .58, .04, .08, "1d1420")
        D(0, .7, .07, "f7c948", -.03); D(0, .68, .035, "ec8a2e", -.05)
    elif a == "cake" and v == 1:                               # cupcake: liner + swirl
        P(0, .18, .46, .36, c); P(-.12, .18, .04, .3, m, -.02); P(.12, .18, .04, .3, m, -.02)
        P(0, .44, .56, .16, m); P(0, .56, .38, .12, m); D(0, .7, .07, "c8402e", -.03)
    elif a == "bread" and v == 2:                              # croissant / crescent
        P(0, .2, .5, .3, m); P(-.32, .14, .22, .18, m, 0, 25); P(.32, .14, .22, .18, m, 0, -25)
        for i in (-.12, .12):
            P(i, .22, .05, .26, c, -.02)
    elif a == "cake":
        P(0, .16, .62, .3, m); P(0, .4, .5, .18, m); P(0, .33, .64, .07, c, -.02)
        P(0, .51, .52, .07, c, -.02); D(0, .62, .07, "c8402e", -.03)
    elif a == "bread":
        P(0, .16, .8, .3, m); P(0, .34, .62, .14, m)
        for i in (-.2, 0, .2):
            P(i, .32, .05, .14, c, -.02, 30)
    elif a == "cookie":
        D(0, .32, .32, m)
        for x, z in ((-.1, .4), (.12, .3), (-.05, .18), (.1, .48)):
            P(x, z, .07, .07, c, -.04)
    elif a == "cup":
        P(-.05, .22, .42, .44, m); D(.22, .26, .11, c, .01); D(.22, .26, .05, "f1d6a8", -.01)
        P(-.05, .42, .42, .06, c, -.02)
        for i, x in enumerate((-.12, .04)):
            P(x, .6 + i * .05, .04, .12, "cfcfd4", -.02)
    elif a == "plant":
        P(0, .14, .36, .28, c); P(0, .3, .42, .06, c)
        for x, z, r in ((0, .62, 0), (-.16, .52, 30), (.16, .52, -30)):
            P(x, z, .12, .38, m, -.01, r)
    elif a == "garment":
        P(0, .32, .5, .5, m); P(-.32, .46, .16, .3, m, 0, -35); P(.32, .46, .16, .3, m, 0, 35)
        P(0, .55, .16, .06, c, -.02); P(0, .7, .03, .16, "4a4a55", .02)
    elif a == "shoe":
        P(0, .05, .8, .1, c); P(-.2, .23, .38, .3, m); P(.12, .16, .5, .16, m)
        P(-.05, .3, .14, .04, c, -.02)
    elif a == "book":
        P(-.14, .34, .26, .68, m); P(-.14, .34, .26, .1, c, -.02); P(.16, .3, .24, .6, c)
        P(.16, .3, .24, .1, m, -.02)
    elif a == "bike":
        for x in (-.38, .38):
            D(x, .22, .22, "1d1420"); D(x, .22, .15, "f1d6a8", -.01); D(x, .22, .04, "8c8c94", -.02)
        bar(cx - .38 * s, z0 + .22 * s, cx, z0 + .22 * s, m, .06 * s, y - .04, d)
        bar(cx, z0 + .22 * s, cx - .1 * s, z0 + .55 * s, m, .06 * s, y - .04, d)
        bar(cx - .1 * s, z0 + .55 * s, cx + .3 * s, z0 + .55 * s, m, .06 * s, y - .04, d)
        bar(cx + .3 * s, z0 + .55 * s, cx + .38 * s, z0 + .22 * s, m, .06 * s, y - .04, d)
        bar(cx, z0 + .22 * s, cx + .3 * s, z0 + .55 * s, m, .05 * s, y - .04, d)
        P(-.12, .62, .2, .06, "1d1420", -.05); P(.32, .66, .16, .05, "1d1420", -.05)
    elif a == "wheel":
        D(0, .35, .35, m); D(0, .35, .24, c, -.01); D(0, .35, .08, "1d1420", -.02)
    elif a == "gadget":
        P(0, .33, .36, .66, m); P(0, .36, .26, .46, c, -.02); P(0, .08, .06, .04, "cfcfd4", -.02)
    elif a == "gem":
        P(0, .08, .5, .16, "4a4a55"); P(0, .42, .3, .3, m, 0, 45); P(0, .42, .14, .14, c, -.02, 45)
        P(.12, .62, .05, .05, "ffffff", -.04)
    elif a == "bag":
        P(0, .24, .56, .48, m); P(-.14, .56, .05, .22, c, -.01, -20); P(.14, .56, .05, .22, c, -.01, 20)
        P(0, .65, .3, .05, c, -.01); P(0, .38, .1, .08, "f7c948", -.02)
    elif a == "fruit":
        for x, z in ((-.2, .18), (.2, .18), (0, .48)):
            D(x, z, .18, m); P(x + .03, z + .2, .04, .08, "5a3221", -.02); P(x + .1, z + .2, .1, .05, c, -.02, 20)
    elif a == "tool":
        P(.05, .32, .1, .64, c, 0, -20); P(-.06, .64, .42, .16, m, -.01, -20)
    elif a == "hat":
        P(0, .28, .46, .36, m); P(0, .44, .38, .1, m); P(0, .06, .8, .08, m); P(0, .18, .48, .06, c, -.02)
    else:                                                  # box: packaged product
        P(0, .3, .56, .6, m); P(0, .34, .56, .14, c, -.02); P(0, .62, .2, .06, c, -.02)
    return ITEM_W.get(a, 0.6) * s * sx / 0.6

# ------------------------------------------------------------------ people
def person(x, face=1, shirt="blue", pants="navy", skin="skin1", hair="hair1", apron=None,
           arms=("down", "down"), mood="calm", y=-0.6, s=1.0, hat=None, pencil=False):
    """Side-view character. face=+1 looks right, -1 looks left.
    Arm poses: down, forward, low, up, head, chin, reach. Returns list of hand positions (x, z, y)."""
    f = face

    def R(cx, cz, w, h, col, dy=0.0, d=0.35, rot=0.0):
        return rect(x + cx * s, cz * s, w * s, h * s, col, y + dy, d * s, rot)

    R(-0.14, 0.42, 0.22, 0.8, pants, 0.05); R(0.14, 0.42, 0.22, 0.8, pants, -0.05)
    R(-0.14 + f * 0.06, 0.06, 0.32, 0.12, "ink", 0.05); R(0.14 + f * 0.06, 0.06, 0.32, 0.12, "ink", -0.05)
    R(0, 1.24, 0.72, 0.86, shirt)
    if apron:
        R(f * 0.05, 1.15, 0.62, 0.74, apron, -0.2, 0.05)
        R(f * 0.05, 1.58, 0.36, 0.14, apron, -0.2, 0.05)
    R(f * 0.04, 1.98, 0.58, 0.58, skin)
    R(f * 0.34, 1.95, 0.09, 0.12, skin)                              # nose
    R(-f * 0.02, 2.31, 0.64, 0.14, hair); R(-f * 0.25, 2.12, 0.16, 0.42, hair, 0.01)
    R(f * 0.2, 2.05, 0.09, 0.11, "ink", -0.2, 0.05)                  # eye
    mouths = dict(smile=(0.17, 1.83, 0.18, 0.05), shock=(0.19, 1.82, 0.11, 0.14),
                  frown=(0.17, 1.81, 0.15, 0.05), think=(0.2, 1.83, 0.08, 0.05))
    if mood in mouths:
        mx, mz, mw, mh = mouths[mood]
        R(f * mx, mz, mw, mh, "red_dk" if mood == "frown" else "ink", -0.2, 0.05)
        if mood == "smile":
            R(f * 0.27, 1.86, 0.05, 0.06, "ink", -0.2, 0.05)
    if mood in ("frown", "think", "shock"):
        R(f * 0.19, 2.17, 0.15, 0.04, "ink", -0.2, 0.05, (-f * 18) if mood == "frown" else 0)
    if hat:
        R(f * 0.02, 2.4, 0.66, 0.14, hat); R(f * 0.4, 2.34, 0.3, 0.06, hat)
    if pencil:
        R(-f * 0.1, 2.22, 0.07, 0.4, "gold", -0.22, 0.05, f * 35)

    hands = []
    for i, pose in enumerate(arms):
        dy = -0.25 if i == 0 else 0.25
        if pose == "down":
            R(f * 0.03, 1.22, 0.2, 0.72, shirt, dy); h = (f * 0.03, 0.8)
        elif pose == "forward":
            R(f * 0.42, 1.5, 0.72, 0.2, shirt, dy); h = (f * 0.84, 1.5)
        elif pose == "low":
            R(f * 0.03, 1.38, 0.2, 0.4, shirt, dy); R(f * 0.27, 1.14, 0.52, 0.18, shirt, dy); h = (f * 0.58, 1.14)
        elif pose == "up":
            R(f * 0.22, 1.95, 0.2, 0.76, shirt, dy); h = (f * 0.22, 2.4)
        elif pose == "head":
            R(-f * 0.33, 1.86, 0.2, 0.6, shirt, dy); h = (-f * 0.2, 2.24)
        elif pose == "chin":
            R(f * 0.05, 1.38, 0.2, 0.4, shirt, dy); R(f * 0.24, 1.48, 0.18, 0.42, shirt, dy, rot=-f * 25); h = (f * 0.38, 1.76)
        elif pose == "reach":
            R(f * 0.36, 1.84, 0.72, 0.2, shirt, dy, rot=f * 38); h = (f * 0.66, 2.08)
        else:
            continue
        R(h[0], h[1], 0.19, 0.19, skin, dy)
        hands.append((x + h[0] * s, h[1] * s, y + dy - 0.2))
    return hands

def head_only(x, z, skin="skin1", hair="hair1", face=1, y=2.0):
    rect(x, z, 0.5, 0.5, skin, y, 0.2)
    rect(x - face * 0.02, z + 0.28, 0.56, 0.12, hair, y, 0.2)
    rect(x + face * 0.15, z + 0.05, 0.08, 0.1, "ink", y - 0.12, 0.05)

CROWD = [("red", "skin2", "hair2"), ("teal", "skin1", "hair3"), ("purple", "skin3", "hair2"),
         ("orange", "skin1", "hair1"), ("green", "skin2", "hair1"), ("pink", "skin3", "hair2"),
         ("gold", "skin1", "hair2"), ("blue", "skin2", "hair3")]

def customer(x, i=0, face=1, **kw):
    sh, sk, hr = CROWD[i % len(CROWD)]
    kw.setdefault("y", -0.6)
    return person(x, face, shirt=sh, skin=sk, hair=hr, pants=kw.pop("pants", "navy"), **kw)

# Where the hero stands in each scene: the (world_x, face) the 3D owner
# used, read straight out of the scene code below. The ten scenes with no
# owner() call use a hand-picked spot that is clear of the scene's props
# (storage_explain, compute_decision, request_journey, request_wrong_name,
# request_hops, rush_bottleneck, iam_mistake, iam_right, slowdown,
# release_gate). The sprite is 24 px wide; the 3D owner is ~23 px wide,
# so the same centre works for both.
HERO_SPOTS = {
    "day_one": (-2.4, 1), "getting_online": (0.9, -1), "catalog_first": (1.4, -1),
    "budget_check": (-1.2, 1), "first_customer": (1.7, -1), "storage_decision": (0.0, -1),
    "storage_mistake": (2.6, -1), "storage_explain": (0.0, 1), "storage_right": (0.6, -1),
    "iam_foreshadow": (0.9, -1), "handoff": (4.0, -1), "compute_decision": (-5.0, 1),
    "compute_bill": (1.0, 1), "compute_right": (-4.2, 1), "request_journey": (3.4, -1),
    "request_wrong_name": (-0.5, 1), "request_hops": (1.8, 1), "rush": (4.6, -1),
    "rush_bottleneck": (-5.2, 1), "rush_more_instances": (-5.2, 1), "rush_wrong_guess": (-0.7, 1),
    "rush_fixed": (-4.6, 1), "iam_decision": (0.8, -1), "iam_mistake": (0.2, 1),
    "iam_right": (1.6, 1), "release": (-3.4, 1), "release_fail": (2.6, 1),
    "release_gate": (-1.6, 1), "slowdown": (1.0, -1), "slowdown_wrong_guess": (-1.8, 1),
    "slowdown_evidence": (-3.4, 1), "slowdown_wrong_cause": (-1.8, -1),
    "name_the_cause": (-3.4, 1), "investigation_writeup": (5.0, -1),
    "rollback": (-3.0, 1), "verify_live": (0.2, -1),
    "capstone_tradeoff": (-0.4, 1), "finale": (1.4, -1),
}

def _stamp_hero(px, scene_id):
    """Stamp the player's character sprite into the low-res buffer ``px``
    (h, w, 4, rows bottom-up, sRGB values as floats — the same convention
    snap_to_palette uses). Called from upscale() after the palette snap
    and before the x5 nearest-neighbour repeat, so the hero gets the same
    chunky pixels as the rest of the scene and lands in the contact sheet
    too. No character, or an unknown scene: the buffer is untouched."""
    if not HERO or build_sprite is None:
        return px
    spot = HERO_SPOTS.get(scene_id)
    if spot is None:
        return px
    world_x, face = spot
    pose, expression = SCENE_CASTING.get(scene_id, ("idle", "neutral"))
    sprite = build_sprite(HERO, pose, expression, flip=(face == -1),
                          brand_color=PROFILE["brand"]["primary"])
    # Sprite frame: 24 x 32 px, origin top-left, {(fx, fy): (r, g, b)}.
    # The 3D owner is ~51 px tall at this resolution. "stretch" resamples
    # the sprite vertically to that height so the hero stands eye-to-eye
    # with the other people; "native" stamps the 32 px sprite as-is.
    h, w = px.shape[0], px.shape[1]
    target_h = 51 if HERO_MODE == "stretch" else 32
    grid = np.zeros((target_h, 24, 3), dtype=np.float32)
    mask = np.zeros((target_h, 24), dtype=bool)
    for ny in range(target_h):
        fy = int(round(ny * 31.0 / (target_h - 1)))
        for fx in range(24):
            c = sprite.pixels.get((fx, fy))
            if c is None:
                continue
            grid[ny, fx] = (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0)
            mask[ny, fx] = True
    # World -> pixel column: the frame spans x -6..6 across 256 px.
    centre = int(round((world_x + 6.0) * 256.0 / 12.0))
    left = centre - 12
    # Feet: the 3D owner's feet sit at z=0, which is top-down row 134 of
    # 144 — bottom-up row 9. The sprite's bottom row lands on that row.
    bottom = 9
    for ny in range(target_h):
        row = bottom + (target_h - 1 - ny)   # sprite rows are top-down
        if row < 0 or row >= h:
            continue
        for fx in range(24):
            if not mask[ny, fx]:
                continue
            col = left + fx
            if col < 0 or col >= w:
                continue
            px[row, col, :3] = grid[ny, fx]
            px[row, col, 3] = 1.0
    return px

def owner(x, face=1, **kw):
    if HERO:
        # The player's character is stamped in later (see _stamp_hero);
        # nothing is drawn here, and the hand-prop sites below skip their
        # props because they get an empty hands list.
        return []
    o = PROFILE["owner"]
    kw.setdefault("hat", o.get("hat"))
    return person(x, face, shirt=kw.pop("shirt", o["shirt"]), apron=kw.pop("apron", o["apron"]),
                  skin=o["skin"], hair=o["hair"], **kw)

# ------------------------------------------------------------------ backgrounds
def set_sky(col):
    bpy.context.scene.world.color = C(col)[:3]

def outdoors(sky="sky_day", sun=None, hills=True, clouds=True, stars=False):
    sky = sky_for(sky)
    stars = stars or sky == "night"
    if sky == "night" and sun:
        sun = (sun[0], max(sun[1], 4.5), "moon")
    set_sky(sky)
    if sun:
        disc(sun[0], sun[1], 0.7, sun[2] if len(sun) > 2 else "yellow", y=12)
    if stars:
        rnd = random.Random(3)
        for _ in range(20):
            rect(rnd.uniform(-6, 6), rnd.uniform(3.5, 6.2), 0.08, 0.08, "moon", 12, 0.05)
    if hills:
        hc = "green_dk" if sky != "night" else "navy"
        for hx, r in ((-5, 2.4), (-1, 1.8), (3.5, 2.8)):
            disc(hx, -0.6, r, hc, y=10)
    if clouds and sky in ("sky_day", "sky_dawn"):
        for cx, cz in ((-4, 5.5), (3, 5.9)):
            span(cx - 0.7, cz, cx + 0.7, cz + 0.3, "white", 11); span(cx - 0.35, cz + 0.3, cx + 0.35, cz + 0.55, "white", 11)
    span(-8, -1, 8, 0, "green", y=5, d=10)              # grass
    span(-8, -1, 8, 0.02, "gray_lt", y=0.0, d=3)         # pavement in front

def room(wall="wall", window=None, sky="sky_day", moon=False, sun=None):
    sky = sky_for(sky)
    moon = moon or sky == "night"
    set_sky("wall_dk")
    span(-8, 0, 8, 8, wall, y=3.0, d=0.2)
    span(-8, -1, 8, 0, "floor", y=0.5, d=6)
    span(-8, 0, 8, 0.3, "wood", y=2.85, d=0.1)
    if window:
        win(*window, sky=sky, moon=moon, sun=sun)

def win(x0, z0, x1, z1, sky="sky_day", moon=False, sun=None, y=2.8):
    span(x0, z0, x1, z1, sky, y, 0.05)
    if moon:
        disc(x0 + (x1 - x0) * 0.7, z0 + (z1 - z0) * 0.68, 0.3, "moon", y - 0.04, 0.02)
        for sx, sz in ((0.2, 0.8), (0.4, 0.4), (0.85, 0.25)):
            rect(x0 + (x1 - x0) * sx, z0 + (z1 - z0) * sz, 0.07, 0.07, "moon", y - 0.04, 0.02)
    if sun:
        disc(x0 + (x1 - x0) * 0.3, z0 + (z1 - z0) * 0.35, 0.28, sun, y - 0.04, 0.02)
    t = 0.12
    for a, b, c, d in ((x0 - t, z0 - t, x1 + t, z0), (x0 - t, z1, x1 + t, z1 + t),
                       (x0 - t, z0, x0, z1), (x1, z0, x1 + t, z1)):
        span(a, b, c, d, "wood_dk", y - 0.08, 0.1)
    span((x0 + x1) / 2 - 0.04, z0, (x0 + x1) / 2 + 0.04, z1, "wood_dk", y - 0.08, 0.1)
    span(x0, (z0 + z1) / 2 - 0.04, x1, (z0 + z1) / 2 + 0.04, "wood_dk", y - 0.08, 0.1)

def shopfront(x0, x1, h=4.4, openings=(), col=None, y=1.0, awning=True, inside="wall_dk", lit=False):
    """Facade at depth y with rectangular holes (ox0, ox1, oz0, oz1). Interior shows behind the holes."""
    col = col or brand("facade")
    cur = x0
    for a, b, z0, z1 in sorted(openings):
        if a > cur:
            span(cur, 0, a, h, col, y)
        if z0 > 0:
            span(a, 0, b, z0, col, y)
        if z1 < h:
            span(a, z1, b, h, col, y)
        cur = b
        for p, q, r, s_ in ((a - .1, z0 - .1 if z0 > 0 else 0, b + .1, z0), (a - .1, z1, b + .1, z1 + .1),
                            (a - .1, z0, a, z1), (b, z0, b + .1, z1)):
            if s_ > q:
                span(p, q, r, s_, "wood_dk", y - 0.25, 0.1)
    if cur < x1:
        span(cur, 0, x1, h, col, y)
    span(x0, 0, x1, h, "gold" if lit else inside, y + 2.2, 0.1)        # interior back wall
    span(x0 - 0.3, h, x1 + 0.3, h + 0.4, brand("secondary"), y - 0.1, 0.9)   # roof cap
    span(x0 - 0.15, 0, x1 + 0.15, 0.2, "wood_dk", y - 0.3, 0.1)        # base trim
    if awning:
        wins = [o for o in openings if o[2] > 0]
        for a, b, z0, z1 in wins:
            n = max(3, int((b - a + 0.4) / 0.4))
            w = (b - a + 0.4) / n
            for i in range(n):
                cx = a - 0.2 + w * (i + 0.5)
                c = brand("primary") if i % 2 == 0 else "cream"
                span(cx - w / 2, z1 + 0.25, cx + w / 2, z1 + 0.75, c, y - 0.7, 0.2)
                tri(cx, z1 + 0.15, w, 0.2, c, y - 0.7, 0.2, 180)

def sign_blank(cx, cz, y=0.4, w=1.3, h=0.7, icon=False):
    rect(cx - w / 3, cz + h / 2 + 0.25, 0.04, 0.5, "ink", y + 0.05, 0.05)
    rect(cx + w / 3, cz + h / 2 + 0.25, 0.04, 0.5, "ink", y + 0.05, 0.05)
    rect(cx, cz, w, h, "wood_lt", y, 0.12)
    rect(cx, cz, w - 0.2, h - 0.2, "cream", y - 0.07, 0.02)
    if icon:
        item(hero(), cx, cz - h / 2 + 0.12, s=h - 0.3, y=y - 0.12)

# ------------------------------------------------------------------ furniture & props
def counter(x0, x1, h=1.15, y=0.0, col="wood"):
    span(x0, 0, x1, h - 0.12, col, y, 0.9)
    span(x0 - 0.1, h - 0.12, x1 + 0.1, h, "wood_lt", y, 1.0)
    span(x0 + 0.15, 0.25, x1 - 0.15, h - 0.35, "wood_dk", y - 0.46, 0.02)

def table(x0, x1, h=1.0, y=0.0):
    span(x0, h - 0.14, x1, h, "wood_lt", y, 1.0)
    span(x0 + 0.1, 0, x0 + 0.25, h - 0.14, "wood_dk", y - 0.3, 0.15)
    span(x1 - 0.25, 0, x1 - 0.1, h - 0.14, "wood_dk", y - 0.3, 0.15)

def shelf(x0, x1, z0=0.0, z1=3.2, levels=3, items=True, y=2.4, seed=1):
    rnd = random.Random(seed)
    span(x0, z0, x0 + 0.12, z1, "wood_dk", y); span(x1 - 0.12, z0, x1, z1, "wood_dk", y)
    span(x0, z0, x1, z1, "wall_dk", y + 0.25, 0.05)
    cols = ["red", "teal", "gold", "blue", "orange", "green", "purple", "pink"]
    for i in range(levels):
        z = z0 + 0.3 + i * (z1 - z0 - 0.3) / levels
        span(x0, z, x1, z + 0.1, "wood", y - 0.05)
        if items:
            gap = (z1 - z0 - 0.3) / levels
            sz = min(0.62, gap - 0.25)
            x = x0 + 0.2
            k = (seed + i) * 3 + PROFILE.get("seed", 0)
            while True:
                spec = inv()[k % len(inv())]
                vx = (1.0, 0.8, 1.25)[int(spec.get("variant", 0)) % 3]
                w = ITEM_W.get(spec.get("archetype"), 0.6) * vx * sz / 0.6 + 0.08
                if x + w > x1 - 0.15:
                    break
                if rnd.random() < STOCK:
                    item(spec, x + w / 2, z + 0.1, sz, y - 0.15)
                x += w
                k += 1

def pic(cx, cz, w=0.7, h=0.55, y=0.0, k=1, rot=0.0):
    """Photo print: white border with a small picture (landscape or product). No text."""
    rect(cx, cz, w, h, "white", y, 0.04, rot)
    bgs = ["sky_day", "cream", "pink", "glass", "sky_dawn"]
    rect(cx, cz + 0.03, w - 0.14, h - 0.2, bgs[k % len(bgs)], y - 0.03, 0.02, rot)
    if rot == 0:
        if k % 2 == 0:
            tri(cx - w * 0.12, cz - h * 0.08, w * 0.5, h * 0.3, "green", y - 0.05, 0.02)
            disc(cx + w * 0.2, cz + h * 0.15, h * 0.1, "gold", y - 0.05, 0.02)
        else:
            item(inv()[(k // 2) % len(inv())], cx, cz - h * 0.3, min(h * 0.55, w * 0.5), y - 0.06)

def notebook(cx, z, y=-0.2, w=0.8, open_=True):
    rect(cx, z + 0.03, w, 0.06, "red_dk", y, 0.5)
    if open_:
        rect(cx, z + 0.08, w - 0.06, 0.05, "paper", y - 0.02, 0.5)

def paper_sheet(cx, cz, w=0.8, h=1.0, y=0.0, lines=4, rot=0.0, line_col="gray"):
    rect(cx, cz, w, h, "paper", y, 0.04, rot)
    if rot == 0:
        for i in range(lines):
            lz = cz + h / 2 - 0.2 - i * (h - 0.3) / max(1, lines)
            rect(cx - w * 0.05, lz, w * (0.6 if i % 2 else 0.75), 0.05, line_col, y - 0.03, 0.02)

def coin(cx, cz, y=-0.4, r=0.13):
    disc(cx, cz, r, "gold", y, 0.06)
    disc(cx, cz, r * 0.55, "orange", y - 0.04, 0.02)

def coin_stack(cx, z0, n, y=-0.2):
    for i in range(n):
        rect(cx, z0 + 0.05 + i * 0.1, 0.34, 0.09, "gold" if i % 2 == 0 else "orange", y, 0.3)

def jar(cx, z0, y=-0.1, coins=2, tipped=False):
    if tipped:
        rect(cx, z0 + 0.25, 0.8, 0.5, "glass", y, 0.5)
        rect(cx + 0.45, z0 + 0.25, 0.1, 0.42, "gray", y, 0.5)
        return
    rect(cx, z0 + 0.4, 0.55, 0.8, "glass", y, 0.5)
    rect(cx, z0 + 0.85, 0.42, 0.1, "gray", y, 0.5)
    for i in range(coins):
        rect(cx - 0.1 + i * 0.12, z0 + 0.1 + i * 0.08, 0.22, 0.08, "gold", y - 0.26, 0.02)

def clock(cx, cz, r=0.5, y=2.6, hour=10, minute=10):
    disc(cx, cz, r + 0.08, "wood_dk", y + 0.03, 0.06)
    disc(cx, cz, r, "paper", y, 0.06)
    for a in (0, 90, 180, 270):
        rect(cx + math.sin(math.radians(a)) * r * 0.8, cz + math.cos(math.radians(a)) * r * 0.8, 0.07, 0.07, "ink", y - 0.05, 0.02)
    for ang, L, t in ((hour % 12 * 30 + minute * 0.5, r * 0.5, 0.09), (minute * 6, r * 0.78, 0.06)):
        a = math.radians(ang)
        rect(cx + math.sin(a) * L / 2, cz + math.cos(a) * L / 2, t, L, "ink", y - 0.06, 0.02, -ang)

def card_catalog(cx, z0, w=1.4, h=1.7, y=0.6, cols=2, rows=3):
    span(cx - w / 2, z0, cx + w / 2, z0 + h, "wood", y, 0.7)
    dw, dh = (w - 0.2) / cols, (h - 0.2) / rows
    for i in range(cols):
        for j in range(rows):
            x = cx - w / 2 + 0.1 + dw * (i + 0.5)
            z = z0 + 0.1 + dh * (j + 0.5)
            rect(x, z, dw - 0.1, dh - 0.1, "wood_lt", y - 0.36, 0.04)
            rect(x, z + dh * 0.15, dw * 0.35, 0.08, "paper", y - 0.39, 0.02)
            rect(x, z - dh * 0.15, 0.12, 0.08, "gold", y - 0.4, 0.04)

def card_file(cx, z0, y=-0.1):
    span(cx - 0.55, z0, cx + 0.55, z0 + 0.45, "teal", y, 0.6)
    for i, hh in enumerate((0.25, 0.3, 0.22, 0.32, 0.26)):
        rect(cx - 0.4 + i * 0.2, z0 + 0.45 + hh / 2, 0.15, hh, "paper", y + 0.05, 0.4)

def photo_pile(cx, z0, n=5, y=-0.1):
    for i in range(n):
        rect(cx + (0.04 if i % 2 else -0.04), z0 + 0.04 + i * 0.07, 0.9, 0.06, "white" if i % 2 else "sky_day", y, 0.6)
    pic(cx, z0 + n * 0.07 + 0.32, y=y - 0.35, k=2)

def photo_shelf(cx, z0, w=2.2, y=0.6):
    span(cx - w / 2, z0, cx + w / 2, z0 + 2.4, "wood_dk", y + 0.1, 0.1)
    for i in range(3):
        z = z0 + 0.15 + i * 0.8
        span(cx - w / 2, z, cx + w / 2, z + 0.1, "wood", y - 0.1)
        for j in range(3):
            pic(cx - w / 2 + 0.4 + j * 0.7, z + 0.42, 0.6, 0.5, y - 0.2, k=i * 3 + j)

def cabinet(x0, z0, w=1.6, h=2.2, y=0.6, locked=True, opened=False):
    span(x0, z0, x0 + w, z0 + h, "wood_dk", y, 0.7)
    if opened:
        span(x0 + 0.1, z0 + 0.1, x0 + w - 0.1, z0 + h - 0.1, "ink", y - 0.36, 0.02)
        for i in range(2):
            z = z0 + 0.2 + i * (h - 0.2) / 2
            span(x0 + 0.1, z, x0 + w - 0.1, z + 0.06, "wood", y - 0.38, 0.02)
            for j, c in enumerate(("gold", "teal", "pink", "blue", "orange")):
                rect(x0 + 0.3 + j * (w - 0.5) / 5, z + 0.4, 0.16, 0.62, c, y - 0.4, 0.02)
        span(x0 - 0.5, z0 + 0.1, x0, z0 + h - 0.1, "wood", y - 0.4, 0.06)
        span(x0 + w, z0 + 0.1, x0 + w + 0.5, z0 + h - 0.1, "wood", y - 0.4, 0.06)
        return
    span(x0 + 0.1, z0 + 0.1, x0 + w / 2 - 0.03, z0 + h - 0.1, "wood", y - 0.36, 0.04)
    span(x0 + w / 2 + 0.03, z0 + 0.1, x0 + w - 0.1, z0 + h - 0.1, "wood", y - 0.36, 0.04)
    if locked:
        rect(x0 + w / 2, z0 + h * 0.55, 0.3, 0.34, "gold", y - 0.42, 0.06)
        rect(x0 + w / 2, z0 + h * 0.55 + 0.22, 0.2, 0.16, "gray", y - 0.41, 0.06)
        rect(x0 + w / 2, z0 + h * 0.53, 0.07, 0.12, "ink", y - 0.46, 0.02)

def key(cx, cz, col="gold", y=0.0, s=1.0):
    disc(cx, cz, 0.14 * s, col, y, 0.05)
    disc(cx, cz, 0.06 * s, "wood_dk", y - 0.03, 0.02)
    rect(cx, cz - 0.3 * s, 0.07 * s, 0.4 * s, col, y, 0.05)
    rect(cx + 0.07 * s, cz - 0.44 * s, 0.1 * s, 0.06 * s, col, y, 0.05)
    rect(cx + 0.07 * s, cz - 0.32 * s, 0.08 * s, 0.06 * s, col, y, 0.05)

def key_rack(x0, cz, n=4, y=2.5):
    span(x0, cz - 0.2, x0 + n * 0.55 + 0.2, cz + 0.2, "wood", y, 0.1)
    for i, c in enumerate(["gold", "gray_lt", "orange", "teal", "pink"][:n]):
        x = x0 + 0.38 + i * 0.55
        rect(x, cz, 0.08, 0.08, "ink", y - 0.08, 0.06)
        key(x, cz - 0.25, c, y - 0.1, 0.9)

def server_box(cx, z0, w=1.4, h=2.4, y=0.2, hum=True, dim=False):
    span(cx - w / 2, z0, cx + w / 2, z0 + h, "gray" if dim else "gray_dk", y, 0.8)
    for i in range(5):
        z = z0 + 0.3 + i * (h - 0.5) / 5
        span(cx - w / 2 + 0.15, z, cx + w / 2 - 0.15, z + 0.22, "ink", y - 0.42, 0.02)
        rect(cx + w / 2 - 0.3, z + 0.11, 0.08, 0.08, "green_lt" if i % 2 else "gold", y - 0.45, 0.02)
    if hum:
        for side in (-1, 1):
            for k in range(2):
                hx = cx + side * (w / 2 + 0.25 + k * 0.22)
                for j in range(3):
                    rect(hx + (0.05 if j % 2 else -0.05), z0 + h * 0.6 + j * 0.15, 0.07, 0.15, "gray_lt", y - 0.4, 0.02)

def lightning_box(cx, z0, y=0.2, s=1.0, dim=False):
    span(cx - 0.55 * s, z0, cx + 0.55 * s, z0 + 0.9 * s, "gray_lt" if not dim else "gray", y, 0.6)
    yb = y - 0.32
    rect(cx + 0.05 * s, z0 + 0.62 * s, 0.14 * s, 0.38 * s, "gold", yb, 0.02, -25)
    rect(cx, z0 + 0.45 * s, 0.32 * s, 0.1 * s, "gold", yb, 0.02)
    rect(cx - 0.05 * s, z0 + 0.27 * s, 0.14 * s, 0.38 * s, "gold", yb, 0.02, -25)

def container(cx, z0, w=2.0, h=1.2, y=0.2, col="orange", dim=False):
    span(cx - w / 2, z0, cx + w / 2, z0 + h, "gray" if dim else col, y, 0.8)
    n = int(w / 0.2)
    for i in range(1, n):
        rect(cx - w / 2 + i * w / n, z0 + h / 2, 0.04, h - 0.16, "red_dk" if not dim else "gray_dk", y - 0.42, 0.02)
    span(cx - w / 2, z0 + h - 0.08, cx + w / 2, z0 + h, "red_dk", y - 0.42, 0.02)

def big_bill(cx, ztop, w=1.2, length=3.2, y=-0.9):
    span(cx - w / 2, ztop - length, cx + w / 2, ztop, "paper", y, 0.04)
    for i in range(int(length / 0.3) - 2):
        z = ztop - 0.3 - i * 0.3
        rect(cx - 0.15, z, w * 0.5, 0.06, "gray", y - 0.03, 0.02)
        rect(cx + w * 0.32, z, w * 0.18, 0.06, "gray_dk", y - 0.03, 0.02)
    rect(cx, ztop - length + 0.3, w - 0.2, 0.12, "red", y - 0.03, 0.02)
    rect(cx + 0.1, ztop - length - 0.08, w - 0.2, 0.16, "paper", y - 0.05, 0.1)

def envelope(cx, cz, w=0.9, y=-0.5, rot=0.0, col="paper"):
    h = w * 0.62
    rect(cx, cz, w, h, col, y, 0.05, rot)
    tri(cx, cz + h * 0.22, w, h * 0.55, "cream", y - 0.03, 0.02, 180 + rot)

def red_cross(cx, cz, s=1.0, y=-0.8):
    rect(cx, cz, 0.2 * s, 1.0 * s, "red", y, 0.05, 45)
    rect(cx, cz, 0.2 * s, 1.0 * s, "red", y, 0.05, -45)

def parcel(cx, z0, w=0.8, h=0.6, y=-0.3):
    span(cx - w / 2, z0, cx + w / 2, z0 + h, "brown", y, 0.6)
    rect(cx, z0 + h / 2, 0.06, h, "cream", y - 0.31, 0.02)
    rect(cx, z0 + h * 0.62, w, 0.06, "cream", y - 0.31, 0.02)

def book_open(cx, cz, w=1.6, h=1.0, y=0.0, cover="green_dk", code=False, rot=0.0, seed=2):
    rect(cx, cz, w + 0.12, h + 0.12, cover, y, 0.06, rot)
    rect(cx - w / 4, cz, w / 2 - 0.04, h, "paper", y - 0.04, 0.02, rot)
    rect(cx + w / 4, cz, w / 2 - 0.04, h, "paper", y - 0.04, 0.02, rot)
    if rot:
        return
    rnd = random.Random(seed)
    n = max(3, int(h / 0.16))
    for side in (-1, 1):
        for i in range(n - 1):
            z = cz + h / 2 - 0.14 - i * (h - 0.2) / (n - 1)
            x = cx + side * w / 4 - w / 4 + 0.1
            ll = rnd.uniform(0.3, 0.85) * (w / 2 - 0.2)
            if code:
                ind = rnd.choice((0, 0.08, 0.16))
                rect(x + ind + ll / 2, z, ll, 0.05, rnd.choice(("teal", "purple", "red", "gray")), y - 0.06, 0.02)
            else:
                rect(x + ll / 2, z, ll, 0.05, "gray", y - 0.06, 0.02)

def server_rack(cx, z0, w=1.0, h=2.2, y=0.4, glow=False):
    if glow:
        span(cx - w / 2 - 0.3, z0, cx + w / 2 + 0.3, z0 + h + 0.3, "green_lt", y + 0.4, 0.05)
    span(cx - w / 2, z0, cx + w / 2, z0 + h, "ink", y, 0.6)
    for i in range(5):
        z = z0 + 0.2 + i * (h - 0.3) / 5
        span(cx - w / 2 + 0.08, z, cx + w / 2 - 0.08, z + 0.3, "gray_dk", y - 0.31, 0.02)
        rect(cx + w / 2 - 0.2, z + 0.15, 0.08, 0.08, "green_lt" if glow or i % 2 else "gold", y - 0.33, 0.02)

def signpost(cx, z0, y=0.3):
    span(cx - 0.08, z0, cx + 0.08, z0 + 2.4, "wood_dk", y)
    rect(cx + 0.35, z0 + 2.05, 0.8, 0.3, "wood_lt", y - 0.22, 0.06)
    tri(cx + 0.88, z0 + 2.05, 0.3, 0.26, "wood_lt", y - 0.22, 0.06, -90)
    rect(cx - 0.3, z0 + 1.6, 0.7, 0.28, "wood", y - 0.22, 0.06)
    tri(cx - 0.78, z0 + 1.6, 0.28, 0.26, "wood", y - 0.22, 0.06, 90)

def map_pin(cx, z_tip, s=1.0, y=0.3, col="red"):
    tri(cx, z_tip + 0.35 * s, 0.5 * s, 0.7 * s, col, y, 0.1, 180)
    disc(cx, z_tip + 0.8 * s, 0.33 * s, col, y, 0.1)
    disc(cx, z_tip + 0.8 * s, 0.13 * s, "white", y - 0.06, 0.02)
    rect(cx, z_tip - 0.03, 0.5 * s, 0.06, "gray_dk", y + 0.1, 0.3)

def order_machine(cx, z0, y=0.0, s=1.0, puffs=False, col="teal", slip=True):
    span(cx - 0.5 * s, z0, cx + 0.5 * s, z0 + 0.7 * s, col, y, 0.6)
    span(cx - 0.35 * s, z0 + 0.7 * s, cx + 0.35 * s, z0 + 1.05 * s, col, y + 0.1, 0.4)
    rect(cx, z0 + 0.88 * s, 0.5 * s, 0.2 * s, "screen", y - 0.12, 0.02)
    for i in range(3):
        rect(cx - 0.25 * s + i * 0.25 * s, z0 + 0.42 * s, 0.14 * s, 0.1 * s, "cream", y - 0.32, 0.02)
    if slip:
        rect(cx + 0.15 * s, z0 + 1.2 * s, 0.3 * s, 0.35 * s, "paper", y + 0.05, 0.04)
    if puffs:
        for i, (dx, dz, r) in enumerate(((0.3, 1.5, 0.16), (0.5, 1.8, 0.2), (0.35, 2.15, 0.24))):
            disc(cx + dx * s, z0 + dz * s, r * s, "gray_lt", y - 0.2, 0.04)

def filing_cabinet(cx, z0, w=1.1, h=2.0, y=0.3, col="gray", drawers=4):
    span(cx - w / 2, z0, cx + w / 2, z0 + h, col, y, 0.7)
    dh = (h - 0.1) / drawers
    for i in range(drawers):
        z = z0 + 0.05 + dh * (i + 0.5)
        rect(cx, z, w - 0.16, dh - 0.08, "gray_lt", y - 0.36, 0.03)
        rect(cx, z + dh * 0.15, 0.3, 0.07, "gray_dk", y - 0.39, 0.03)

def slip(cx, cz, y=-0.4, rot=0.0):
    rect(cx, cz, 0.4, 0.52, "paper", y, 0.04, rot)
    if rot == 0:
        rect(cx, cz + 0.1, 0.26, 0.04, "gray", y - 0.03, 0.02)
        rect(cx - 0.03, cz - 0.02, 0.2, 0.04, "gray", y - 0.03, 0.02)

def narrow_door(cx, gap=0.7, h=4.2, y=0.8, w=3.0):
    span(cx - w / 2, 0, cx - gap / 2, h, "wall_dk", y)
    span(cx + gap / 2, 0, cx + w / 2, h, "wall_dk", y)
    span(cx - gap / 2, 2.6, cx + gap / 2, h, "wall_dk", y)
    span(cx - gap / 2, 0, cx + gap / 2, 2.6, "ink", y + 0.15, 0.05)
    span(cx - gap / 2 - 0.12, 0, cx - gap / 2, 2.7, "wood_dk", y - 0.22, 0.05)
    span(cx + gap / 2, 0, cx + gap / 2 + 0.12, 2.7, "wood_dk", y - 0.22, 0.05)
    span(cx - gap / 2 - 0.12, 2.6, cx + gap / 2 + 0.12, 2.72, "wood_dk", y - 0.22, 0.05)

def magnifier(cx, cz, r=0.4, y=-1.0, ang=-40):
    a = math.radians(ang)
    bar(cx, cz, cx + math.cos(a) * 0.8, cz + math.sin(a) * 0.8, "wood_dk", 0.14, y + 0.05)
    disc(cx, cz, r + 0.07, "ink", y, 0.05)
    disc(cx, cz, r, "glass", y - 0.03, 0.02)
    rect(cx - r * 0.35, cz + r * 0.35, 0.1, 0.1, "white", y - 0.05, 0.01)

def badge(cx, cz, col, y=0.0):
    rect(cx, cz + 0.55, 0.06, 0.4, col, y + 0.02, 0.03)
    rect(cx, cz, 0.55, 0.75, "white", y, 0.05)
    rect(cx, cz + 0.25, 0.55, 0.22, col, y - 0.03, 0.02)
    rect(cx, cz - 0.05, 0.22, 0.24, "gray_lt", y - 0.03, 0.02)
    rect(cx, cz - 0.07, 0.12, 0.12, "skin2", y - 0.04, 0.02)
    rect(cx, cz - 0.27, 0.34, 0.05, "gray", y - 0.03, 0.02)

def checklist(cx, cz, marks=("ok", "ok", "bad", "ok"), y=-0.3, w=0.9):
    h = 0.4 + 0.3 * len(marks)
    rect(cx, cz, w, h, "paper", y, 0.04)
    rect(cx, cz + h / 2 + 0.03, w * 0.4, 0.12, "gray_dk", y - 0.02, 0.04)
    for i, m in enumerate(marks):
        z = cz + h / 2 - 0.3 - i * 0.3
        rect(cx - w / 2 + 0.2, z, 0.16, 0.16, "white", y - 0.03, 0.02)
        rect(cx + 0.1, z, w * 0.45, 0.05, "gray", y - 0.03, 0.02)
        bx = cx - w / 2 + 0.2
        if m == "ok":
            rect(bx - 0.04, z - 0.02, 0.05, 0.12, "green", y - 0.05, 0.02, 40)
            rect(bx + 0.05, z + 0.02, 0.05, 0.22, "green", y - 0.05, 0.02, -30)
        else:
            rect(bx, z, 0.05, 0.22, "red", y - 0.05, 0.02, 45)
            rect(bx, z, 0.05, 0.22, "red", y - 0.05, 0.02, -45)

def lamp(cx, cz, y=0.5, on=True):
    if on:
        disc(cx, cz, 0.85, "pink", y + 0.2, 0.02)
        disc(cx, cz, 0.6, "orange", y + 0.15, 0.02)
    rect(cx, cz + 0.6, 0.06, 0.8, "ink", y + 0.1, 0.05)
    disc(cx, cz, 0.3, "red" if on else "red_dk", y, 0.1)
    span(cx - 0.36, cz - 0.3, cx + 0.36, cz - 0.15, "gray_dk", y - 0.02, 0.2)

def lever(cx, z0, y=-0.3, ang=60):
    span(cx - 0.45, z0, cx + 0.45, z0 + 0.45, "gray_dk", y, 0.5)
    a = math.radians(ang)
    ex, ez = cx + math.cos(a) * 1.2, z0 + 0.35 + math.sin(a) * 1.2
    bar(cx, z0 + 0.35, ex, ez, "gray_lt", 0.14, y - 0.2)
    disc(ex, ez, 0.2, "red", y - 0.3, 0.1)
    return ex, ez

def gate(cx, z0, w=2.4, h=1.8, y=0.0):
    for sx in (-1, 1):
        span(cx + sx * w / 2 - 0.15, z0, cx + sx * w / 2 + 0.15, z0 + h + 0.4, "wood_dk", y)
        rect(cx + sx * w / 2, z0 + h + 0.48, 0.38, 0.16, "wood_dk", y)
    for i in range(5):
        x = cx - w / 2 + 0.35 + i * (w - 0.7) / 4
        span(x - 0.1, z0 + 0.1, x + 0.1, z0 + h, "wood_lt", y + 0.05, 0.1)
    span(cx - w / 2, z0 + 0.4, cx + w / 2, z0 + 0.55, "wood", y - 0.08, 0.06)
    span(cx - w / 2, z0 + h - 0.45, cx + w / 2, z0 + h - 0.3, "wood", y - 0.08, 0.06)
    bar(cx - w / 2 + 0.2, z0 + 0.5, cx + w / 2 - 0.2, z0 + h - 0.38, "wood", 0.14, y - 0.1, 0.06)

def gauge(cx, cz, r=0.9, needle=160, y=2.4):
    """needle: 0 = far left (green) ... 180 = far right (red)."""
    rect(cx, cz - r * 0.45, 0.25, r * 0.9, "gray_dk", y + 0.05, 0.1)
    disc(cx, cz, r + 0.08, "ink", y + 0.02, 0.06)
    disc(cx, cz, r, "paper", y, 0.06)
    for k in range(13):
        t = k / 12
        ang = math.radians(180 - t * 180)
        col = "green" if t < 0.45 else ("gold" if t < 0.7 else "red")
        rect(cx + math.cos(ang) * r * 0.78, cz + math.sin(ang) * r * 0.78, r * 0.2, r * 0.13, col, y - 0.04, 0.02, math.degrees(ang) - 90)
    th = math.radians(180 - needle)
    L = r * 0.72
    rect(cx + math.cos(th) * L / 2, cz + math.sin(th) * L / 2, L, 0.08, "ink", y - 0.06, 0.02, math.degrees(th))
    disc(cx, cz, 0.1, "ink", y - 0.07, 0.02)

def balance(cx, z0, y=-0.2, tilt=0.0):
    span(cx - 0.7, z0, cx + 0.7, z0 + 0.2, "wood_dk", y)
    span(cx - 0.1, z0 + 0.2, cx + 0.1, z0 + 2.4, "gold", y)
    a = math.radians(tilt)
    L = 1.5
    ends = [(cx - math.cos(a) * L, z0 + 2.4 - math.sin(a) * L), (cx + math.cos(a) * L, z0 + 2.4 + math.sin(a) * L)]
    bar(ends[0][0], ends[0][1], ends[1][0], ends[1][1], "gold", 0.14, y - 0.1)
    disc(cx, z0 + 2.4, 0.15, "orange", y - 0.15, 0.05)
    pans = []
    for ex, ez in ends:
        bar(ex, ez, ex - 0.4, ez - 1.0, "gray_dk", 0.04, y - 0.12, 0.03)
        bar(ex, ez, ex + 0.4, ez - 1.0, "gray_dk", 0.04, y - 0.12, 0.03)
        span(ex - 0.55, ez - 1.1, ex + 0.55, ez - 1.0, "gold", y - 0.12, 0.5)
        pans.append((ex, ez - 1.0))
    return pans

def flag(cx, z0, col="green", y=-0.3):
    span(cx - 0.04, z0, cx + 0.04, z0 + 1.6, "wood_dk", y, 0.08)
    tri(cx + 0.32, z0 + 1.35, 0.5, 0.6, col, y, 0.06, -90)

def thought(cx, cz, toward, r=0.6, y=-0.9):
    tx, tz = toward
    for t, rr in ((0.25, 0.07), (0.55, 0.12)):
        disc(tx + (cx - tx) * t, tz + (cz - tz) * t, rr, "white", y, 0.04)
    disc(cx, cz, r, "white", y, 0.04)

def hammer(cx, cz, y=-0.9, rot=0.0):
    rect(cx, cz, 0.1, 0.8, "wood_lt", y, 0.06, rot)
    a = math.radians(rot + 90)
    rect(cx + math.cos(a) * 0.4, cz + math.sin(a) * 0.4, 0.45, 0.18, "gray_dk", y - 0.02, 0.08, rot)

def bucket(cx, z0, y=0.0, col="blue", s=1.0):
    span(cx - 0.4 * s, z0, cx + 0.4 * s, z0 + 0.75 * s, col, y, 0.6)
    span(cx - 0.46 * s, z0 + 0.68 * s, cx + 0.46 * s, z0 + 0.8 * s, "gray_lt", y - 0.02, 0.62)
    for i in range(7):
        a = math.radians(180 - i * 30)
        rect(cx + math.cos(a) * 0.36 * s, z0 + 0.8 * s + math.sin(a) * 0.3 * s, 0.06, 0.06, "gray_dk", y - 0.32, 0.02)

def ledger(cx, z0, y=-0.1, col="green_dk"):
    span(cx - 0.45, z0, cx + 0.45, z0 + 0.28, col, y, 0.6)
    span(cx - 0.4, z0 + 0.06, cx + 0.45, z0 + 0.22, "paper", y - 0.02, 0.55)
    rect(cx - 0.42, z0 + 0.14, 0.08, 0.28, "gold", y - 0.31, 0.02)

def workbench(x0, x1, y=0.2):
    span(x0 - 0.2, 1.6, x1 + 0.2, 4.0, "wood_lt", 2.7, 0.1)
    for i in range(int((x1 - x0) / 0.3)):
        for j in range(7):
            rect(x0 + 0.1 + i * 0.3, 1.8 + j * 0.3, 0.04, 0.04, "wood", 2.63, 0.02)
    rect(x0 + 0.6, 3.1, 0.1, 0.9, "wood_dk", 2.6, 0.05)            # tool silhouettes, no text
    rect(x0 + 0.6, 3.55, 0.35, 0.16, "gray_dk", 2.58, 0.05)
    rect(x0 + 1.4, 3.0, 0.6, 0.45, "gray", 2.6, 0.05, 15)
    rect(x0 + 2.2, 3.1, 0.08, 0.8, "gray_dk", 2.6, 0.05)
    span(x0, 0.9, x1, 1.15, "wood", y, 1.1)
    span(x0 + 0.1, 0, x0 + 0.3, 0.9, "wood_dk", y - 0.3, 0.2)
    span(x1 - 0.3, 0, x1 - 0.1, 0.9, "wood_dk", y - 0.3, 0.2)
    span(x0 + 0.1, 0.25, x1 - 0.1, 0.35, "wood_dk", y - 0.3, 0.1)

def computer(cx, z0, y=0.0, broken=False, w=1.2):
    span(cx - 0.08, z0, cx + 0.08, z0 + 0.25, "gray_dk", y + 0.1, 0.15)
    span(cx - 0.4, z0, cx + 0.4, z0 + 0.06, "gray_dk", y + 0.1, 0.4)
    h = w * 0.7
    span(cx - w / 2, z0 + 0.25, cx + w / 2, z0 + 0.25 + h, "gray_dk", y, 0.15)
    sz = z0 + 0.25 + h / 2
    rect(cx, sz, w - 0.16, h - 0.16, "night" if broken else "screen", y - 0.09, 0.02)
    if broken:
        rnd = random.Random(7)
        for i in range(7):
            rect(cx + rnd.uniform(-w / 3, w / 3), sz + rnd.uniform(-h / 3, h / 3), rnd.uniform(0.12, 0.35), 0.08,
                 rnd.choice(("red", "pink", "gold")), y - 0.11, 0.02, rnd.choice((0, 15, -20)))
    else:
        rect(cx, sz + h * 0.22, w * 0.6, 0.08, "white", y - 0.11, 0.02)
        for i in range(3):
            rect(cx - w * 0.25 + i * w * 0.25, sz - h * 0.08, w * 0.18, h * 0.22, ("red", "gold", "blue")[i], y - 0.11, 0.02)

def hand_point(cx, cz, direction=-1, y=-1.2, sleeve="cream", s=1.0):
    d = direction
    rect(cx - d * 0.6 * s, cz, 0.7 * s, 0.4 * s, sleeve, y, 0.2)
    rect(cx, cz, 0.5 * s, 0.42 * s, "skin2", y, 0.2)
    rect(cx + d * 0.45 * s, cz + 0.1 * s, 0.5 * s, 0.14 * s, "skin2", y, 0.2)
    rect(cx + d * 0.05 * s, cz + 0.24 * s, 0.16 * s, 0.16 * s, "skin2", y - 0.02, 0.2)

def price_tag(cx, cz, col="gold", y=1.9, rot=0.0):
    rect(cx, cz, 0.36, 0.26, col, y, 0.04, rot)
    disc(cx - 0.11, cz + 0.05, 0.03, "ink", y - 0.03, 0.02)

def ruler(x0, z0, x1, z1, y=-1.0):
    bar(x0, z0, x1, z1, "wood_lt", 0.12, y, 0.05)

def cable(pts, y=-0.9):
    dotted(pts, "gray_dk", y, gap=0.1, size=0.1)
    ex, ez = pts[-1]
    rect(ex + 0.12, ez, 0.25, 0.18, "ink", y, 0.1)
    rect(ex + 0.3, ez + 0.04, 0.12, 0.03, "gold", y, 0.05)
    rect(ex + 0.3, ez - 0.04, 0.12, 0.03, "gold", y, 0.05)

def arrow(x0, z0, x1, z1, col="red", t=0.22, y=-0.8):
    a = math.degrees(math.atan2(z1 - z0, x1 - x0))
    ar = math.radians(a)
    bx, bz = x1 - math.cos(ar) * 0.35, z1 - math.sin(ar) * 0.35
    bar(x0, z0, bx, bz, col, t, y)
    tri(x1 - math.cos(ar) * 0.18, z1 - math.sin(ar) * 0.18, 0.6, 0.4, col, y, 0.1, a - 90)

# ------------------------------------------------------------------ the 34 scenes
def day_one():
    outdoors("sky_dawn", sun=(-4.6, 1.4, "yellow"))
    shopfront(-2.5, 4.5, openings=[(-1.4, -0.2, 0, 2.6), (0.6, 3.8, 1.1, 3.1)])
    shelf(0.9, 3.5, 1.0, 3.0, levels=2, items=False, y=2.6)
    shelf(-1.3, -0.3, 0.0, 2.4, levels=2, items=False, y=2.6)
    span(-0.2, 0, 0.35, 2.6, "wood", 0.6, 0.1)                  # door swung open
    sign_blank(-1.95, 3.2, y=0.3, icon=True)
    hands = owner(-2.4, 1, arms=("forward", "down"), mood="smile")
    if hands:
        hx, hz, hy = hands[0]
        key(hx + 0.12, hz + 0.12, "gold", hy - 0.05, 0.7)

def getting_online():
    outdoors("sky_day", sun=(4.8, 5.4))
    shopfront(-2.0, 5.5, openings=[(-1.6, -0.6, 0, 2.6), (0.0, 4.2, 0.9, 3.3)])
    counter(1.8, 4.0, h=1.15, y=2.0)
    computer(3.2, 1.15, y=1.95, w=0.9)
    hands = owner(0.9, -1, arms=("up", "down"), y=2.4)
    paper_sheet(0.45, 2.55, 0.6, 0.75, y=1.0, lines=0)
    rect(0.45, 2.85, 0.08, 0.08, "red", 0.95, 0.02)
    rect(0.45, 2.55, 0.32, 0.32, "teal", 0.97, 0.02)            # a picture, not words
    hands = customer(-4.0, 0, 1, arms=("low", "down"))
    hx, hz, hy = hands[0]
    rect(hx + 0.08, hz + 0.18, 0.22, 0.38, "gray_dk", hy - 0.05, 0.06)
    rect(hx + 0.08, hz + 0.2, 0.15, 0.28, "screen", hy - 0.09, 0.02)

def catalog_first():
    outdoors("sky_day", sun=(-4.8, 5.3))
    for sx in (-2.6, 2.6):
        span(sx - 0.07, 0, sx + 0.07, 3.8, "wood_dk", 0.3)
    for i in range(8):
        c = brand("primary") if i % 2 == 0 else "cream"
        span(-2.9 + i * 0.725, 3.6, -2.9 + (i + 1) * 0.725, 4.2, c, -0.2, 0.3)
        tri(-2.9 + (i + 0.5) * 0.725, 3.5, 0.725, 0.2, c, -0.2, 0.3, 180)
    span(-2.2, 1.6, 2.2, 3.4, "wood_lt", 1.4, 0.1)
    for i in range(3):
        for j in range(2):
            pic(-1.4 + i * 1.4, 2.05 + j * 0.85, 0.95, 0.7, 1.3, k=i + j * 3)
    table(-2.6, 2.6, h=1.05, y=0.2)
    span(-2.5, 0.2, 2.5, 0.91, brand("primary"), 0.0, 0.05)
    for i in range(3):
        item(inv()[i % len(inv())], -1.6 + i * 0.9, 1.05, 0.55, -0.4)
    hands = owner(1.4, -1, arms=("up", "down"), y=0.9)
    if hands:
        hx, hz, hy = hands[0]
        pic(hx, hz + 0.45, 0.8, 0.62, -0.8, k=PROFILE.get("hero", 0) * 2 + 1)
    customer(-4.0, 1, 1, arms=("chin", "down"), mood="think")

def budget_check():
    room(window=(2.4, 2.2, 4.8, 4.4))
    hands = owner(-1.2, 1, arms=("chin", "down"), mood="think", y=0.6)
    table(-2.6, 2.4, h=1.15, y=-0.2)
    coin_stack(-0.4, 1.15, 5, y=-0.4)
    coin_stack(0.0, 1.15, 3, y=-0.5)
    for cx in (-0.85, 0.35, 0.6):
        rect(cx, 1.2, 0.3, 0.08, "gold", -0.55, 0.3)
    notebook(1.3, 1.15, y=-0.3)
    jar(-2.0, 1.15, y=-0.3, coins=3)
    thought(-0.3, 3.7, (-0.9, 2.5), r=0.65)
    coin(-0.3, 3.7, y=-0.95, r=0.32)

def first_customer():
    room(window=(-5.2, 2.2, -3.4, 4.4))
    shelf(1.0, 4.5, 0.0, 3.6, levels=3, seed=4)
    hands = owner(1.7, -1, arms=("low", "down"), pencil=True, y=0.7)
    counter(-0.3, 2.6, y=0.0)
    notebook(0.9, 1.15, y=-0.3)
    rect(0.7, 1.32, 0.5, 0.06, "gold", -0.5, 0.05, 30)
    item(hero(), -0.0, 1.15, 0.7, -0.3)
    customer(-1.6, 2, 1, arms=("forward", "down"), mood="smile")

def storage_decision():
    room()
    shelf(-5.5, -3.0, 0.0, 3.6, levels=3, items=False, seed=5)
    owner(0.0, -1, arms=("down", "down"), mood="think", y=0.7)
    counter(-2.4, 2.4, y=0.0)
    photo_pile(-1.4, 1.15, n=6, y=-0.3)
    card_file(1.4, 1.15, y=-0.3)
    dotted([(-0.55, 2.7), (-0.95, 2.95)], "gray_dk", -0.9, 0.12, 0.08)
    dotted([(0.55, 2.7), (0.95, 2.95)], "gray_dk", -0.9, 0.12, 0.08)

def storage_mistake():
    room(window=(2.6, 2.4, 4.6, 4.4))
    clock(-3.8, 4.6, 0.5, hour=4, minute=50)
    rnd = random.Random(11)
    for i in range(26):
        x, z = rnd.uniform(-1.6, 1.6), abs(rnd.gauss(0, 0.35)) + 0.05
        if rnd.random() < 0.5:
            pic(x, z, 0.6, 0.45, -0.5 - i * 0.01, k=i, rot=rnd.uniform(-35, 35))
        else:
            rect(x, z, 0.5, 0.36, rnd.choice(("paper", "cream", "white")), -0.5 - i * 0.01, 0.03, rnd.uniform(-40, 40))
    owner(2.6, -1, arms=("head", "forward"), mood="frown", y=0.0)
    for i in range(3):
        rect(1.95 - i * 0.25, 3.0 + (i % 2) * 0.2, 0.07, 0.25, "ink", -0.9, 0.03, 20 - i * 20)

def storage_explain():
    room()
    span(-0.08, 0, 0.08, 6.5, "wood_dk", 2.7, 0.1)
    photo_shelf(-3.0, 0.3, 2.4, y=0.6)
    card_catalog(3.0, 0.3, w=2.0, h=2.4, y=0.6, cols=3, rows=4)
    hand_point(-1.1, 4.0, -1, y=-1.2, s=1.3)
    hand_point(1.1, 4.0, 1, y=-1.2, s=1.3)
    dotted([(-1.9, 3.7), (-2.4, 3.1)], "ink", -1.2, 0.18, 0.1)
    dotted([(1.9, 3.7), (2.4, 3.1)], "ink", -1.2, 0.18, 0.1)

def storage_right():
    room(window=(-1.0, 2.6, 1.0, 4.6), sun="yellow")
    photo_shelf(-3.6, 0.0, 2.4, y=0.6)
    card_catalog(3.4, 0.0, w=1.8, h=2.2, y=0.6, cols=2, rows=4)
    hands = owner(0.6, -1, arms=("low", "low"), mood="smile", y=-0.3)
    for hx, hz, hy in hands:
        rect(hx, hz - 0.15, 0.3, 0.3, "white", hy - 0.05, 0.05)

def iam_foreshadow():
    room()
    cabinet(-4.8, 0.0, 2.0, 2.8, y=0.6, locked=True)
    for i, c in enumerate(("gold", "teal", "pink")):
        rect(-4.4 + i * 0.4, 3.1, 0.3, 0.6, c, 0.6, 0.6)
    key_rack(-0.6, 4.2, n=5, y=2.6)
    hands = owner(0.9, -1, arms=("up", "down"), mood="think", y=0.3)
    if hands:
        hx, hz, hy = hands[0]
        key(hx, hz + 0.35, "gold", hy - 0.1, 1.0)
    thought(2.6, 4.4, (1.5, 2.8), r=0.6)
    rect(2.6, 4.25, 0.5, 0.42, "gold", -0.95, 0.05)
    rect(2.6, 4.6, 0.32, 0.3, "gray", -0.96, 0.05)
    rect(2.6, 4.6, 0.16, 0.16, "white", -0.97, 0.05)

def handoff():
    room()
    workbench(-2.6, 2.6, y=0.3)
    bucket(-1.4, 1.15, y=0.0, col="blue")
    ledger(0.6, 1.15, y=0.0)
    hammer(1.9, 1.24, y=-0.2, rot=-90)
    rect(-0.4, 1.2, 0.5, 0.1, "gray_dk", -0.2, 0.2)
    hands = owner(4.0, -1, arms=("up", "down"), mood="smile", y=-0.3)
    if hands:
        hx, hz, hy = hands[0]
        hammer(hx, hz + 0.15, hy - 0.1, rot=0)

def compute_decision():
    room()
    table(-5.4, 5.4, h=1.0, y=0.4)
    server_box(-3.4, 1.0, 1.5, 2.6, y=0.2)
    lightning_box(0.0, 1.0, y=0.2, s=1.4)
    container(3.4, 1.0, 2.4, 1.4, y=0.2)

def compute_bill():
    room(window=(-5.4, 2.4, -3.4, 4.6), sky="night", moon=True)
    span(-8, 0, 8, 8, "navy", 3.0, 0.2)                          # wall in the dark
    win(-5.4, 2.4, -3.4, 4.6, sky="night", moon=True)
    server_box(-1.8, 0.0, 1.3, 2.4, y=0.6)
    table(1.6, 4.4, h=1.0, y=0.6)
    jar(3.6, 1.0, y=0.4, tipped=True)
    for cx, cz in ((4.2, 1.06), (4.5, 1.06), (4.7, 0.4), (4.9, 0.08), (5.3, 0.08)):
        coin(cx, cz, 0.0, 0.12)
    hands = owner(1.0, 1, arms=("forward", "up"), mood="shock", y=-0.6)
    big_bill(2.1, 2.6, w=1.0, length=2.4, y=-1.2)

def compute_right():
    room()
    shelf(-5.6, -3.2, 0.0, 3.6, levels=3, seed=8)
    table(-2.8, 5.6, h=1.0, y=0.4)
    server_box(-1.6, 1.0, 1.1, 1.9, y=0.2, hum=False, dim=True)
    lightning_box(1.1, 1.0, y=0.2, s=1.3)
    container(4.0, 1.0, 1.8, 1.1, y=0.2, dim=True)
    flag(2.2, 1.0, "green", y=-0.2)
    owner(-4.2, 1, arms=("forward", "down"), mood="smile", y=-0.8)

def request_journey():
    outdoors("sky_day", sun=(4.5, 5.5))
    customer(-5.0, 3, 1, arms=("forward", "down"), mood="smile")
    pts = curve((-4.0, 1.5), (-1.0, 5.2), (3.4, 1.6))
    dotted(pts, "ink", -0.3)
    rect(-0.2, 0.55, 0.15, 1.1, "wood_dk", 0.1)
    book_open(-0.2, 1.7, 2.0, 1.2, y=-0.0, cover="blue")
    envelope(-2.4, 3.35, 0.9, y=-0.5, rot=20)
    server_rack(4.6, 0.0, 1.2, 2.6, y=0.3)

def request_wrong_name():
    room(window=(2.5, 2.4, 4.7, 4.4))
    counter(-1.0, 2.0, y=0.3)
    item(hero(), 1.65, 1.15, 0.55, 0.0)
    customer(-2.4, 4, 1, arms=("head", "down"), mood="frown", y=-0.2)
    parcel(-3.7, 0.0, 1.0, 0.8, y=-0.6)
    envelope(0.7, 1.75, 1.2, y=-0.3, rot=-8)
    red_cross(0.7, 1.75, s=1.0, y=-0.5)
    rect(-3.7, 1.0, 0.5, 0.3, "paper", -0.95, 0.03, 10)
    rect(-3.7, 1.0, 0.25, 0.15, "red", -0.98, 0.02, 10)

def request_hops():
    outdoors("sky_day", sun=(-4.8, 5.4))
    dotted([(-4.6, 0.5), (-0.6, 0.5), (3.4, 0.5)], "ink", -0.6, 0.3, 0.14)
    signpost(-4.2, 0.0, y=0.3)
    map_pin(0.0, 0.5, s=1.3, y=0.3)
    server_rack(4.3, 0.0, 1.1, 2.4, y=0.4, glow=True)
    slip(-2.2, 1.1, y=-0.7, rot=-10)
    dotted([(-3.2, 0.9), (-2.7, 1.0)], "gray_dk", -0.7, 0.18, 0.08)
    for i, x in enumerate((-4.2, 0.0)):
        rect(x, -0.25, 0.3, 0.3, "green", -1.0, 0.05)

def rush():
    room(window=(-5.6, 2.6, -4.0, 4.4))
    clock(-0.6, 4.9, 0.5, hour=12, minute=0)
    counter(1.4, 4.4, y=0.3)
    order_machine(2.6, 1.15, y=0.1, puffs=True)
    owner(4.6, -1, arms=("forward", "down"), mood="shock", y=0.9)
    for i, x in enumerate((-5.0, -4.0, -3.1, -2.2, -1.3, -0.3)):
        customer(x, i, 1, arms=("forward" if i > 3 else "up", "down"), y=-0.6 - (i % 2) * 0.4,
                 mood="frown" if i % 2 else "shock", s=0.95 if i % 2 else 1.0)

def _bottleneck(n_rows, n_cols, x_start, with_owner=False):
    room()
    narrow_door(2.4, gap=0.55, y=1.2)
    filing_cabinet(4.6, 0.0, 1.2, 2.2, y=1.4)
    for r in range(n_rows):
        for c in range(n_cols):
            order_machine(x_start + c * 1.15, r * 1.25, y=0.2 - r * 0.02, s=0.95, slip=(r == n_rows - 1))
    rnd = random.Random(5)
    for i in range(9):
        slip(1.7 + rnd.uniform(-0.3, 0.2), 0.2 + i * 0.2, y=-0.3 - i * 0.01, rot=rnd.uniform(-35, 35))
    if with_owner:
        owner(-5.2, 1, arms=("head", "down"), mood="frown", y=-1.0)

def rush_bottleneck():
    _bottleneck(1, 4, -3.6)

def rush_more_instances():
    _bottleneck(3, 5, -3.9, with_owner=True)

def rush_wrong_guess():
    room()
    span(-0.3, 1.0, 3.7, 3.8, "wood_lt", 1.0, 0.1)
    for sx in (-0.1, 3.5):
        bar(sx, 0.0, sx + (0.3 if sx < 0 else -0.3), 3.9, "wood_dk", 0.14, 0.8)
    pic(0.75, 2.4, 1.6, 1.3, 0.9, k=0)
    pic(2.6, 2.4, 1.6, 1.3, 0.9, k=1)
    hands = owner(-0.7, 1, arms=("forward", "down"), mood="think", y=-0.5)
    if hands:
        hx, hz, hy = hands[0]
        magnifier(hx + 0.45, hz + 0.35, 0.42, -1.1, ang=-140)
    for i, x in enumerate((-5.4, -4.4, -3.4)):
        hh = customer(x, i + 2, 1, arms=("low", "down"), mood="frown", y=0.4, s=0.9)
        hx, hz, hy = hh[0]
        slip(hx + 0.1, hz + 0.2, y=hy - 0.05)

def rush_fixed():
    room(window=(-1.0, 3.0, 1.0, 4.8), sun="yellow")
    span(1.4, 0, 2.2, 4.4, "wall_dk", 1.2); span(3.8, 0, 4.6, 4.4, "wall_dk", 1.2); span(1.4, 3.4, 4.6, 4.4, "wall_dk", 1.2)
    span(2.2, 0, 3.8, 3.4, "gold", 1.4, 0.05)
    filing_cabinet(3.0, 0.0, 1.3, 2.6, y=1.3, col="blue")
    for i in range(6):
        slip(-2.8 + i * 0.8, 1.6, y=-0.2)
    dotted([(-3.4, 1.15), (2.0, 1.15)], "gray_dk", -0.2, 0.25, 0.08)
    owner(-4.6, 1, arms=("down", "down"), mood="smile", y=-0.6)
    for k in range(3):
        rect(-4.25 + k * 0.08, 2.55 + k * 0.12, 0.06, 0.06, "white", -1.0, 0.02)

def iam_decision():
    room()
    span(-5.6, 3.2, -1.6, 3.35, "wood", 2.6, 0.2)
    for i, c in enumerate(("red", "teal", "gold", "purple")):
        rect(-5.1 + i * 1.0, 3.1, 0.08, 0.15, "ink", 2.4, 0.1)
        badge(-5.1 + i * 1.0, 2.35, c, y=2.3)
    cabinet(2.8, 0.0, 2.0, 2.6, y=0.6, locked=True)
    hands = owner(0.8, -1, arms=("low", "down"), mood="think", y=-0.5)
    if hands:
        hx, hz, hy = hands[0]
        checklist(hx - 0.2, hz + 0.45, marks=("ok", "ok", "ok", "ok"), y=hy - 0.2, w=0.8)

def iam_mistake():
    room()
    shelf(-5.6, -1.8, 0.0, 3.4, levels=3, seed=9)
    for i in range(4):
        price_tag(-5.1 + i * 0.95, 0.95, "gold", y=1.9)
    price_tag(-3.2, 2.0, "red", y=1.85, rot=28)
    customer(-1.0, 5, -1, arms=("chin", "down"), mood="frown", y=-0.6)
    cabinet(2.4, 0.0, 2.0, 2.6, y=0.9, opened=True)
    customer(1.6, 6, 1, arms=("reach", "down"), y=-0.2, s=0.95)
    customer(5.2, 7, -1, arms=("forward", "down"), y=-0.2, s=0.95)

def iam_right():
    room()
    span(-5.6, 1.4, -1.0, 4.4, "wood_lt", 2.6, 0.1)
    for j in range(2):
        for i in range(4):
            x = -5.0 + i * 1.1
            if j == 0:
                rect(x, 3.95, 0.08, 0.08, "ink", 2.5, 0.06)
                key(x, 3.7, ("gold", "gray_lt", "orange", "teal")[i], 2.45, 0.9)
            else:
                badge(x, 2.2, ("red", "teal", "gold", "purple")[i], y=2.45)
    cabinet(0.2, 0.0, 1.8, 2.4, y=0.6, locked=True)
    table(2.8, 5.4, h=1.1, y=0.3)
    rect(4.1, 1.5, 0.12, 0.8, "wood_dk", 0.0, 0.1, 70)
    book_open(4.1, 1.75, 1.6, 0.9, y=-0.2, cover="red_dk")
    rect(4.8, 1.85, 0.06, 0.55, "ink", -0.35, 0.03, -40)

def release():
    room()
    workbench(1.6, 5.6, y=0.4)
    lamp(3.6, 4.7, y=1.4, on=True)
    table(-4.4, 0.8, h=1.1, y=0.0)
    paper_sheet(-1.6, 1.55, 0.9, 0.85, y=-0.55, lines=0)
    for i in range(3):
        rect(-1.85 + (i % 2) * 0.45, 1.75 - (i // 2) * 0.35, 0.32, 0.22, ("red", "teal", "gold")[i], -0.6, 0.02)
    checklist(-0.4, 1.7, marks=("ok", "ok", "bad"), y=-0.55, w=0.8)
    owner(-3.4, 1, arms=("chin", "low"), mood="think", y=0.4)

def release_fail():
    room()
    win(-5.6, 1.6, -2.2, 4.4, sky="sky_day", y=2.8)
    for i, x in enumerate((-5.0, -4.2, -3.3, -2.6)):       # customers waiting outside the window
        sh, sk, hr = CROWD[i]
        head_only(x, 2.3 + (i % 2) * 0.15, sk, hr, 1, y=2.62)
        rect(x, 1.85 + (i % 2) * 0.15, 0.6, 0.4, sh, 2.64, 0.1)
    table(-1.2, 1.8, h=1.1, y=0.4)
    computer(0.3, 1.1, y=0.3, broken=True, w=1.6)
    ex, ez = lever(4.6, 0.0, y=-0.3, ang=125)
    owner(2.6, 1, arms=("reach", "forward"), mood="shock", y=-0.4)

def release_gate():
    outdoors("sky_dusk", sun=(5.0, 4.6, "gold"))
    shopfront(2.4, 6.4, openings=[(3.0, 4.0, 0, 2.6), (4.5, 6.0, 1.2, 2.8)], lit=True)
    rnd = random.Random(4)
    for i in range(12):
        x = 0.6 + i * 0.22
        rect(x, 0.04, 0.14, 0.08, "gold", -0.4 - rnd.random() * 0.4, 0.05)
    gate(-0.5, 0.0, 2.0, 1.8, y=0.0)
    hands = person(-3.0, 1, shirt="navy", pants="ink", skin="skin3", hair="hair2", hat="navy",
                   arms=("low", "down"), mood="think", y=-0.6)
    hx, hz, hy = hands[0]
    paper_sheet(hx + 0.15, hz + 0.25, 0.5, 0.65, y=hy - 0.08, lines=3)
    rect(-3.8, 0.45, 0.5, 0.9, "gray_lt", 0.4, 0.4)              # little guard booth
    rect(-3.8, 1.0, 0.7, 0.2, "red_dk", 0.4, 0.5)

def slowdown():
    room(window=(2.8, 2.6, 5.0, 4.6))
    clock(-3.2, 4.8, 0.5, hour=2, minute=40)
    counter(0.6, 3.6, y=0.3)
    order_machine(2.0, 1.15, y=0.1, puffs=True, col="gray")
    customer(-1.0, 1, 1, arms=("down", "down"), mood="frown", y=-0.6)
    rect(-0.55, 2.35, 0.1, 0.16, "sky_day", -1.0, 0.03)
    for k in range(3):
        rect(-0.55 + k * 0.14, 0.15 + (k % 2) * 0.06, 0.08, 0.04, "gray_dk", -1.0, 0.02, 20)

def slowdown_wrong_guess():
    room()
    gauge(3.4, 3.6, 1.1, needle=168, y=2.4)
    hands = owner(-1.8, 1, arms=("forward", "forward"), mood="think", y=-0.2)
    book_open(-0.3, 1.9, 2.4, 1.8, y=-1.0, cover="purple", code=True)

def slowdown_evidence():
    room()
    span(-1.6, 0.8, 5.2, 5.4, "paper", 2.6, 0.1)
    span(-1.6, 0.8, 5.2, 0.9, "wood_dk", 2.55, 0.1)
    span(-1.0, 1.5, -0.92, 5.0, "ink", 2.5, 0.03)
    span(-1.0, 1.5, 4.8, 1.58, "ink", 2.5, 0.03)
    bars = [(0.8, "teal"), (1.0, "teal"), (0.7, "teal"), (3.0, "red"), (0.9, "teal")]
    for i, (h, c) in enumerate(bars):
        x = -0.2 + i * 1.05
        span(x - 0.3, 1.58, x + 0.3, 1.58 + h, c, 2.45, 0.05)
    ic = 1.15
    rect(-0.2, ic, 0.2, 0.32, "gray_dk", 2.45, 0.03)                # phone
    rect(0.85, ic, 0.4, 0.26, "cream", 2.45, 0.03)                 # envelope
    tri(0.85, ic + 0.06, 0.4, 0.14, "wall_dk", 2.43, 0.02, 180)
    disc(1.9, ic, 0.15, "red", 2.45, 0.03)                         # map pin dot
    rect(2.95, ic, 0.42, 0.34, "wood", 2.45, 0.03)                 # card catalog drawer
    rect(2.95, ic, 0.1, 0.06, "gold", 2.42, 0.02)
    rect(4.0, ic, 0.4, 0.3, "screen", 2.45, 0.03)                  # screen
    owner(-3.4, 1, arms=("reach", "down"), mood="smile", y=-0.4)
    ruler(-2.75, 2.1, 2.7, 4.2, y=-0.8)

def slowdown_wrong_cause():
    room()
    pic(-4.6, 3.2, 1.2, 0.95, y=2.6, k=4)
    cable([(-4.8, 0.1), (-4.4, 0.4), (-4.0, 0.15), (-3.6, 0.35), (-3.3, 0.2)], y=-0.6)
    owner(-1.8, -1, arms=("forward", "reach"), mood="smile", y=-0.4)
    card_catalog(4.6, 0.0, w=1.6, h=2.0, y=0.6, cols=2, rows=3)
    gauge(1.9, 4.0, 0.9, needle=170, y=2.4)
    arrow(2.3, 2.9, 4.0, 2.25, "red", 0.22, y=-0.4)

def name_the_cause():
    room()
    span(-1.6, 0.8, 5.2, 5.4, "paper", 2.6, 0.1)                # the measurement chart, same as slowdown_evidence
    span(-1.6, 0.8, 5.2, 0.9, "wood_dk", 2.55, 0.1)
    span(-1.0, 1.5, -0.92, 5.0, "ink", 2.5, 0.03)
    span(-1.0, 1.5, 4.8, 1.58, "ink", 2.5, 0.03)
    bars = [(0.8, "teal"), (1.0, "teal"), (0.7, "teal"), (3.0, "red"), (0.9, "teal")]
    for i, (h, c) in enumerate(bars):
        x = -0.2 + i * 1.05
        span(x - 0.3, 1.58, x + 0.3, 1.58 + h, c, 2.45, 0.05)
    ic = 1.15
    rect(-0.2, ic, 0.2, 0.32, "gray_dk", 2.45, 0.03)                # phone
    rect(0.85, ic, 0.4, 0.26, "cream", 2.45, 0.03)                 # envelope
    tri(0.85, ic + 0.06, 0.4, 0.14, "wall_dk", 2.43, 0.02, 180)
    disc(1.9, ic, 0.15, "red", 2.45, 0.03)                         # map pin dot
    rect(2.95, ic, 0.42, 0.34, "wood", 2.45, 0.03)                 # card catalog drawer
    rect(2.95, ic, 0.1, 0.06, "gold", 2.42, 0.02)
    rect(4.0, ic, 0.4, 0.3, "screen", 2.45, 0.03)                  # screen
    table(-5.6, -3.8, h=1.0, y=0.0)
    book_open(-4.7, 1.25, 1.6, 0.9, y=-0.3, cover="blue")           # the log, open beside the shopkeeper
    owner(-3.4, 1, arms=("forward", "down"), mood="smile", y=-0.4)
    hand_point(2.05, 3.4, 1, y=-1.2, s=1.0)                        # pointing at the one tall red bar

def investigation_writeup():
    room()
    clock(-4.4, 4.8, 0.5, hour=3, minute=0)
    table(-4.6, 4.6, h=1.1, y=0.0)
    paper_sheet(-0.8, 1.65, 2.6, 1.0, y=-0.5, lines=5)             # the written-up report
    rect(-0.8, 1.28, 1.9, 0.12, "red", -0.55, 0.02)                # the cause, named at the foot of the report
    checklist(2.6, 1.7, marks=("ok", "ok"), y=-0.5, w=1.0)        # the two further evidence items, checked
    owner(5.0, -1, arms=("low", "down"), mood="smile", y=-0.4, pencil=True)

def rollback():
    room()
    span(-2.2, 1.4, 3.4, 5.0, "wood_dk", 2.6, 0.1)                # the menu board on the back wall
    span(-2.0, 1.6, 3.2, 4.8, "paper", 2.55, 0.05)
    rect(0.6, 3.2, 3.4, 2.4, "cream", 2.5, 0.03)                  # the old menu, put back on the board
    for i, c in enumerate(("teal", "gold", "teal")):               # menu lines, never words
        rect(0.6, 4.0 - i * 0.6, 2.6, 0.12, c, 2.45, 0.02)
    owner(-3.0, 1, arms=("reach", "down"), mood="smile", y=-0.4)
    rect(-2.2, 2.5, 0.8, 1.0, "paper", -0.6, 0.03, rot=-15)       # the new menu, coming down in hand
    rect(-2.2, 2.7, 0.5, 0.1, "red", -0.65, 0.02, rot=-15)
    shelf(3.9, 5.9, z0=0.0, z1=3.0, levels=2, y=2.4, seed=5)
    rect(4.9, 1.1, 0.9, 1.1, "paper", 2.0, 0.04, rot=8)           # the old version, back on the shelf
    rect(4.9, 1.35, 0.6, 0.1, "teal", 1.95, 0.02, rot=8)

def verify_live():
    outdoors("sky_day", sun=(5.0, 4.6, "gold"))
    shopfront(-6.4, 3.0, openings=[(-5.6, -4.6, 0, 2.6), (-4.0, 2.4, 1.0, 3.2)], y=2.4, lit=True)
    rect(-2.6, 2.1, 2.2, 1.7, "cream", 3.4, 0.03)                 # the new menu, on the board in the window
    for i, c in enumerate(("teal", "gold", "teal", "red")):        # menu lines, never words
        rect(-2.6, 2.75 - i * 0.35, 1.7, 0.1, c, 3.35, 0.02)
    rect(2.7, 0.7, 0.35, 1.0, "gray_lt", 1.6, 0.06, rot=10)       # the old menu, rolled up and put away by the door
    rect(2.7, 1.05, 0.35, 0.08, "gray", 1.55, 0.02, rot=10)
    hands = owner(0.2, -1, arms=("forward", "down"), mood="smile", y=-0.6)
    if hands:
        hx, hz, hy = hands[0]
        paper_sheet(hx + 0.15, hz + 0.25, 0.5, 0.65, y=hy - 0.08, lines=3)   # the approved change slip

def capstone_tradeoff():
    outdoors("sky_day", sun=(-5.0, 5.5))
    shopfront(-6.4, 1.2, openings=[(-5.4, -4.3, 0, 2.6), (-3.5, 0.4, 1.0, 3.1)], y=2.0)
    shelf(-3.3, 0.2, 1.0, 3.0, levels=2, y=4.0, seed=3)
    pans = balance(2.6, 0.0, y=-0.5)
    (lx, lz), (rx, rz) = pans
    coin_stack(lx - 0.2, lz, 4, y=-0.95); coin_stack(lx + 0.2, lz, 3, y=-0.9)
    clock(rx, rz + 0.5, 0.42, y=-0.95, hour=3, minute=0)
    owner(-0.4, 1, arms=("forward", "down"), mood="smile", y=-1.0)

def finale():
    outdoors("sky_dusk", sun=(-4.6, 4.2, "gold"))
    shopfront(-6.4, 3.0, openings=[(-5.6, -4.6, 0, 2.6), (-4.0, 2.4, 1.0, 3.2)], y=2.4, lit=True)
    shelf(-3.8, -1.2, 1.0, 3.2, levels=2, y=4.4, seed=6)
    card_catalog(0.0, 1.0, 1.2, 1.3, y=4.4, cols=2, rows=2)
    server_rack(1.7, 1.0, 0.8, 1.7, y=4.4, glow=True)
    bucket(-3.3, 0.0, y=0.6, col="blue")
    ledger(-2.2, 0.0, y=0.6)
    lightning_box(-1.0, 0.0, y=0.6, s=0.8)
    gate(4.5, 0.0, 2.2, 1.6, y=0.6)
    hands = owner(1.4, -1, arms=("up", "down"), mood="smile", y=-0.8)
    sign_blank(-1.0, 4.25, y=1.4, w=1.5, h=0.75, icon=True)

def _inventory():
    """Preview sheet of every item in the profile (not a story scene)."""
    room()
    n = len(inv())
    cols = min(4 if n <= 8 else 6, n)
    rows = math.ceil(n / cols)
    rh = 5.6 / rows
    sc = min(1.6, rh * 0.62, 9.5 / cols * 0.55)
    for i, spec in enumerate(inv()):
        r, c = divmod(i, cols)
        x = -5 + (c + 0.5) * 10 / cols
        z = 0.5 + (rows - 1 - r) * rh
        span(x - 1.0, z - 0.14, x + 1.0, z, "wood", 0.5, 0.8)
        item(spec, x, z, sc * (0.75 if spec.get("archetype") == "bike" else 1.0), 0.0)

SCENES = [day_one, getting_online, catalog_first, budget_check, first_customer, storage_decision,
          storage_mistake, storage_explain, storage_right, iam_foreshadow, handoff, compute_decision,
          compute_bill, compute_right, request_journey, request_wrong_name, request_hops, rush,
          rush_bottleneck, rush_more_instances, rush_wrong_guess, rush_fixed, iam_decision, iam_mistake,
          iam_right, release, release_fail, release_gate, slowdown, slowdown_wrong_guess,
          slowdown_evidence, slowdown_wrong_cause, name_the_cause, investigation_writeup, rollback,
          verify_live, capstone_tradeoff, finale]

# ------------------------------------------------------------------ render pipeline
def setup_render():
    sc = bpy.context.scene
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "FLAT"
    sh.color_type = "OBJECT"
    sh.show_object_outline = True
    sh.object_outline_color = C("ink")[:3]
    sh.show_shadows = False
    sh.show_cavity = False
    sc.display.render_aa = "OFF"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.resolution_x, sc.render.resolution_y = BASE_W, BASE_H
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("World")
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ORTHO
    cam_data.clip_end = 100
    cam = bpy.data.objects.new("cam", cam_data)
    cam.location = (0, -30, CAM_Z)
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam

def clear_scene():
    for ob in list(bpy.data.objects):
        if ob.type == "MESH":
            bpy.data.objects.remove(ob, do_unlink=True)

_PAL_CACHE = {}

def _palette():
    if "p" not in _PAL_CACHE:
        _PAL_CACHE["p"] = np.array([[int(v[i:i + 2], 16) / 255 for i in (0, 2, 4)] for v in HEX.values()],
                                   dtype=np.float32)
    return _PAL_CACHE["p"]

def snap_to_palette(px):
    """Force every pixel onto the palette (incl. the profile's colours): removes soft outline edges."""
    pal = _palette()
    rgb = px[..., :3].reshape(-1, 1, 3)
    idx = ((rgb - pal[None]) ** 2).sum(-1).argmin(1)
    out = px.copy()
    out[..., :3] = pal[idx].reshape(px.shape[0], px.shape[1], 3)
    out[..., 3] = 1.0
    return out

def upscale(src, dst, s, scene_id=None):
    img = bpy.data.images.load(src, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = snap_to_palette(px.reshape(h, w, 4))
    if scene_id is not None:
        px = _stamp_hero(px, scene_id)
    px = px.repeat(s, 0).repeat(s, 1)
    out = bpy.data.images.new("up", w * s, h * s, alpha=False)
    out.pixels.foreach_set(px.ravel())
    out.filepath_raw = dst
    out.file_format = "PNG"
    out.save()
    bpy.data.images.remove(out)
    bpy.data.images.remove(img)
    return px[::s, ::s]

def contact_sheet(tiles, path, cols=6):
    th, tw = BASE_H, BASE_W
    rows = math.ceil(len(tiles) / cols)
    pad = 4
    sheet = np.ones(((th + pad) * rows + pad, (tw + pad) * cols + pad, 4), dtype=np.float32)
    sheet[..., :3] = 0.12
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        r = rows - 1 - r                               # Blender images start at the bottom row
        y0, x0 = pad + r * (th + pad), pad + c * (tw + pad)
        sheet[y0:y0 + th, x0:x0 + tw] = t
    sheet = sheet.repeat(2, 0).repeat(2, 1)
    H, W = sheet.shape[:2]
    out = bpy.data.images.new("sheet", W, H, alpha=False)
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw = path
    out.file_format = "PNG"
    out.save()

def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    # Where to put output by default. From the command line this is the script's folder; from
    # Blender's Text Editor __file__ is the text block name, which can resolve to "/" (not writable).
    here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
    if bpy.data.filepath:                                   # a saved .blend: use its folder
        here = os.path.dirname(bpy.data.filepath)
    elif not os.access(here, os.W_OK) or here == os.path.abspath(os.sep):
        here = os.path.join(os.path.expanduser("~"), "scene_renderer_output")
    print("Output base folder:", here)
    opts = dict(out=os.path.join(here, "assets", "scenes"), previews=os.path.join(here, "scene_previews"),
                only=None, scale=SCALE, keep=None, profile=None, inventory=None)
    i = 0
    while i < len(argv):
        k = argv[i].lstrip("-")
        if k == "inventory":
            opts["inventory"] = True
            i += 1
        elif k in opts and i + 1 < len(argv):
            opts[k] = argv[i + 1]
            i += 2
        else:
            i += 1
    opts["scale"] = int(opts["scale"])
    if not opts["profile"] and os.path.exists(os.path.join(here, "profile.json")):
        opts["profile"] = os.path.join(here, "profile.json")
    return opts

def main():
    global STOCK, OVERRIDE
    o = parse_args()
    if o["profile"]:
        load_profile(o["profile"])
        print("Business profile:", PROFILE["business"].get("name"), "-", len(inv()), "items")
    if o["inventory"]:
        setup_render()
        _inventory()
        os.makedirs(o["previews"], exist_ok=True)
        tmp = os.path.join(bpy.app.tempdir or "/tmp", "_inv.png")
        bpy.context.scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        upscale(tmp, os.path.join(o["previews"], "inventory.png"), o["scale"])
        print("done: inventory ->", os.path.join(o["previews"], "inventory.png"))
        return
    os.makedirs(o["out"], exist_ok=True)
    tmp = os.path.join(bpy.app.tempdir or "/tmp", "_scene_lowres.png")
    wanted = set(o["only"].split(",")) if o["only"] else None
    keep = set(o["keep"].split(",")) if o["keep"] else set()
    setup_render()
    sc = bpy.context.scene
    tiles = []
    for fn in SCENES:
        sid = fn.__name__
        if wanted and sid not in wanted:
            continue
        clear_scene()
        idx = SCENES.index(fn)
        grows = PROFILE.get("stock_grows", True)
        STOCK = 0.0 if sid == "day_one" else (min(1.0, 0.35 + idx / 28) if grows else 1.0)
        OVERRIDE = PROFILE.get("scene_overrides", {}).get(sid, {})
        if OVERRIDE.get("skip"):
            continue
        fn()
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        tiles.append(upscale(tmp, os.path.join(o["out"], sid + ".png"), o["scale"], scene_id=sid))
        if sid in keep:
            os.makedirs(o["previews"], exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(o["previews"], sid + ".blend"), copy=True)
        print("rendered", sid)
    if tiles and not wanted:
        os.makedirs(o["previews"], exist_ok=True)
        contact_sheet(tiles, os.path.join(o["previews"], "contact_sheet.png"))
    print("done:", len(tiles), "scenes ->", o["out"])

if __name__ == "__main__":
    main()

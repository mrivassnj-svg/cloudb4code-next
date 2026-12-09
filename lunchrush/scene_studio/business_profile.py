"""
business_profile.py - turns what a student types about their business into profile.json,
which scene_renderer.py reads to build THEIR shop: their products on the shelves and in the
photos, their brand colours on the shopfront, their owner character.

No Blender needed for this file. Use it three ways:
  1. From the Gradio app (scene_studio.py)                       <- easiest
  2. Command line:
       python business_profile.py --name "Spoke & Pedal" --type "bike shop" \
           --items "red road bike; blue helmet; spare tire; tool kit; water bottle" --out profile.json
     add --ai to let Claude suggest an inventory from --description (needs ANTHROPIC_API_KEY)
  3. Import it:  from business_profile import build_profile, save_profile

How items become pictures: every item is matched to one of the ARCHETYPES below (a drawable
pixel shape) by keywords, and colour words in its name ("red", "mint") set its colours.
Anything unrecognised becomes a "box" (a packaged product) in a colour unique to that item.
"""
import argparse, hashlib, json, os, random, re, sys, time, urllib.request

# --------------------------------------------------------------------------- archetypes
# name -> (default main colour, default accent colour). Colours are hex or renderer palette names.
ARCHETYPES = {
    "box": ("ec8a2e", "f6e2b3"), "bottle": ("2f8a85", "f6e2b3"), "jar": ("f7c948", "c8402e"),
    "candle": ("f6e2b3", "f7c948"), "cake": ("e8869a", "fbf3dd"), "bread": ("c48a52", "8b5a34"),
    "cookie": ("c48a52", "5a3221"), "cup": ("ffffff", "8b5a34"), "plant": ("5ea044", "a0663a"),
    "garment": ("4a74b4", "ffffff"), "shoe": ("c8402e", "ffffff"), "book": ("7a5aa0", "fbf3dd"),
    "bike": ("c8402e", "1d1420"), "wheel": ("1d1420", "8c8c94"), "gadget": ("4a4a55", "6fd6c4"),
    "gem": ("f7c948", "2f8a85"), "bag": ("a0663a", "f7c948"), "fruit": ("c8402e", "5ea044"),
    "tool": ("8c8c94", "c8402e"), "hat": ("2a3358", "f7c948"),
}

KEYWORDS = {
    "cake": "cake cupcake cheesecake muffin pastry tart brownie dessert",
    "bread": "bread loaf baguette croissant bagel bun roll sourdough",
    "cookie": "cookie biscuit donut doughnut pizza pie pancake waffle tortilla macaron",
    "cup": "coffee tea latte espresso mug cup cocoa matcha smoothie boba drink",
    "bottle": "bottle juice soda sauce perfume lotion shampoo oil wine water kombucha spray",
    "jar": "jar honey jam salsa pickle preserve spice candy cream balm",
    "candle": "candle wax incense",
    "plant": "plant succulent cactus flower bouquet seedling herb fern bonsai tree rose",
    "garment": "shirt tee t-shirt hoodie dress jacket sweater jersey uniform skirt coat apparel clothing",
    "shoe": "shoe sneaker boot sandal cleat heel slipper",
    "book": "book comic novel notebook journal magazine manga planner",
    "bike": "bike bicycle scooter skateboard",
    "wheel": "tire tyre wheel rim tube",
    "gadget": "phone headphone earbud gadget console controller laptop tablet charger speaker camera game",
    "gem": "ring necklace jewelry jewellery bracelet earring gem watch pendant",
    "bag": "bag purse backpack tote wallet case luggage",
    "fruit": "apple orange fruit tomato lemon lime peach berry ball vegetable melon egg",
    "tool": "hammer wrench tool drill screwdriver kit pliers saw repair part pump",
    "hat": "hat cap helmet beanie",
    "box": "box gift soap tea-bags cereal snack chips toy puzzle package kit",
}

COLOR_WORDS = {
    "red": "c8402e", "crimson": "8a2a22", "orange": "ec8a2e", "yellow": "f7c948", "gold": "f7c948",
    "green": "5ea044", "mint": "9bd46a", "olive": "2f6a35", "teal": "2f8a85", "blue": "4a74b4",
    "navy": "2a3358", "purple": "7a5aa0", "lavender": "b49ad6", "pink": "e8869a", "rose": "e8869a",
    "brown": "a0663a", "chocolate": "5a3221", "tan": "c48a52", "white": "ffffff", "cream": "f6e2b3",
    "vanilla": "fbf3dd", "black": "1d1420", "gray": "8c8c94", "grey": "8c8c94", "silver": "cfcfd4",
}

# Words that force a silhouette: 1 = tall/narrow, 2 = short/wide, 0 = normal
VARIANT_WORDS = {"cupcake": 1, "muffin": 1, "tall": 1, "slim": 1, "croissant": 2, "baguette": 2,
                 "flat": 2, "wide": 2, "mini": 2, "loaf": 0, "tote": 2, "boot": 1, "kit": 2}

# Variety colours for items without a colour word (chosen per item, stable for the same name)
VARIETY = ["c8402e", "2f8a85", "f7c948", "4a74b4", "ec8a2e", "5ea044", "7a5aa0", "e8869a", "a0663a"]

PRESETS = {
    "bakery": "cupcake; sourdough loaf; croissant; chocolate cookie; strawberry cake; honey jar",
    "cafe": "latte; iced tea bottle; blueberry muffin; croissant; bag of coffee beans; mug",
    "bike": "red road bike; blue helmet; spare tire; tool kit; water bottle; black bike bag",
    "clothing": "blue t-shirt; red hoodie; denim jacket; white sneaker; black cap; tote bag",
    "book": "purple novel; red comic; green journal; teal planner; yellow cookbook; tote bag",
    "plant": "succulent; fern; cactus; rose bouquet; terracotta herb pot; seed box",
    "candle": "vanilla candle; lavender candle; soap box; essential oil bottle; wax melt jar",
    "tech": "phone; headphones; game controller; charger; speaker; phone case",
    "jewelry": "gold ring; silver necklace; teal earring; bracelet; gift box; watch",
    "grocery": "red apple; orange; tomato; milk bottle; bread loaf; honey jar",
    "hardware": "hammer; wrench; drill; tool kit; paint can box; work gloves box",
}
GENERIC = "orange gift box; teal bottle; honey jar; blue t-shirt; green plant; purple book"

# --------------------------------------------------------------------------- helpers
def _hash(s):
    return int(hashlib.md5(s.lower().encode()).hexdigest(), 16)

def norm_hex(c, default="c8402e"):
    """Accepts '#aabbcc', 'aabbcc', 'rgb(1,2,3)', 'rgba(...)' or a colour word."""
    if not c:
        return default
    c = str(c).strip().lower()
    if c in COLOR_WORDS:
        return COLOR_WORDS[c]
    m = re.match(r"rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)", c)
    if m:
        return "".join(f"{min(255, int(float(v))):02x}" for v in m.groups())
    c = c.lstrip("#")
    if re.fullmatch(r"[0-9a-f]{3}", c):
        c = "".join(ch * 2 for ch in c)
    return c if re.fullmatch(r"[0-9a-f]{6}", c) else default

def split_items(text):
    parts = re.split(r"[;\n,]+", text or "")
    return [p.strip() for p in parts if p.strip()]

def classify(name):
    """'mint chocolate cupcake' -> {'archetype': 'cake', 'main': ..., 'accent': ...}"""
    words = re.findall(r"[a-z\-]+", name.lower())
    arche, best = "box", -1
    for a, kws in KEYWORDS.items():
        for kw in kws.split():
            for i, w in enumerate(words):
                # the LAST matching word wins ("coffee mug" -> mug; "cake box" -> box)
                if (w == kw or w.rstrip("s") == kw) and i >= best:
                    arche, best = a, i
    main, accent = ARCHETYPES[arche]
    colours = [COLOR_WORDS[w] for w in words if w in COLOR_WORDS]
    if colours:
        main = colours[0]
        if len(colours) > 1:
            accent = colours[1]
    elif arche in ("box", "bottle", "jar", "garment", "book", "bag", "shoe", "hat", "gadget"):
        main = VARIETY[_hash(name) % len(VARIETY)]          # unique-ish colour per item
    elif arche in ("plant", "candle", "cup", "cake"):
        accent = ["a0663a", "4a74b4", "f6e2b3", "c8402e", "7a5aa0"][_hash(name) % 5] if arche != "cake" else accent
    if accent == main:                                       # keep details visible
        accent = "fbf3dd" if sum(int(main[i:i + 2], 16) for i in (0, 2, 4)) < 380 else "5a3221"
    # shape variant: 0 normal, 1 tall/narrow, 2 short/wide - same archetype, different silhouette
    variant = _hash(name) % 3
    for kw, v in VARIANT_WORDS.items():
        if kw in words or kw + "s" in words:
            variant = v
    return {"name": name, "archetype": arche, "main": main, "accent": accent, "variant": variant}

def preset_for(btype):
    t = (btype or "").lower()
    for k, v in PRESETS.items():
        if k in t:
            return v
    for k, v in (("coffee", "cafe"), ("bicycle", "bike"), ("cycle", "bike"), ("fashion", "clothing"),
                 ("apparel", "clothing"), ("garden", "plant"), ("flower", "plant"), ("soap", "candle"),
                 ("electronic", "tech"), ("phone", "tech"), ("food", "grocery"), ("market", "grocery"),
                 ("tool", "hardware"), ("dessert", "bakery"), ("bake", "bakery")):
        if k in t:
            return PRESETS[v]
    return GENERIC

# --------------------------------------------------------------------------- optional: Claude suggests items
def ai_suggest(description, btype="", n=8, api_key=None, model=None):
    """Ask Claude for an inventory that fits the business. Returns a list of item dicts, or raises."""
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("Set ANTHROPIC_API_KEY to use AI suggestions (or type the items yourself).")
    model = model or os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")
    prompt = (
        f"A student's small business: type '{btype}'. Description: {description}\n"
        f"List {n} products it sells. Each must be drawable as one of these pixel-art shapes: "
        f"{', '.join(ARCHETYPES)}. Respond with ONLY a JSON array, no prose, like "
        '[{"name":"strawberry cupcake","archetype":"cake","main":"#e8869a","accent":"#fbf3dd"}]. '
        "Use real product colours; make the items visibly different from each other.")
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps({"model": model, "max_tokens": 1200,
                         "messages": [{"role": "user", "content": prompt}]}).encode(),
        headers={"x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read())
    text = "".join(b.get("text", "") for b in data.get("content", []))
    text = re.sub(r"```(json)?", "", text).strip()
    items = []
    for it in json.loads(text[text.find("["): text.rfind("]") + 1]):
        base = classify(it.get("name", "item"))
        if it.get("archetype") in ARCHETYPES:
            base["archetype"] = it["archetype"]
        base["main"] = norm_hex(it.get("main"), base["main"])
        base["accent"] = norm_hex(it.get("accent"), base["accent"])
        items.append(base)
    if not items:
        raise RuntimeError("Claude returned no usable items.")
    return items

# --------------------------------------------------------------------------- the profile
SKINS = {"light": "skin1", "medium": "skin2", "deep": "skin3"}
HAIRS = {"dark brown": "hair1", "black": "hair2", "blond / ginger": "hair3"}

def build_profile(name="My Shop", btype="", description="", items_text="", use_ai=False,
                  primary="#c8402e", secondary="#8a2a22", facade="#f6e2b3",
                  skin="medium", hair="dark brown", shirt="#f6e2b3", apron="#3f7a62", hat=None,
                  scene_overrides=None, previous=None, character=None):
    """Build a profile dict. Pass `previous` (an older profile) to evolve it: new items are added,
    removed lines disappear, and edited items keep any hand-tuned archetype/colours.
    Pass `character` (a cleaned character dict from the character creator) to embed the player's
    own shopkeeper under profile["character"]: the renderer then stamps that character into every
    scene instead of drawing the default owner. The brand colour feeds the apron when the player
    did not pick one (handled by the renderer, not here)."""
    items_text = items_text.strip() if items_text else ""
    if use_ai:
        inventory = ai_suggest(description or btype, btype)
    else:
        inventory = [classify(n) for n in split_items(items_text or preset_for(btype))]
    if previous:                                   # keep manual tweaks made to same-named items
        old = {i["name"].lower(): i for i in previous.get("inventory", [])}
        inventory = [old.get(i["name"].lower(), i) for i in inventory]
    prof = {
        "version": (previous or {}).get("version", 0) + 1,
        "updated": time.strftime("%Y-%m-%d %H:%M"),
        "business": {"name": name, "type": btype, "description": description},
        "seed": _hash(name) % 100000,
        "brand": {"primary": norm_hex(primary), "secondary": norm_hex(secondary, "8a2a22"),
                  "facade": norm_hex(facade, "f6e2b3")},
        "owner": {"skin": SKINS.get(skin, skin if skin in SKINS.values() else "skin2"),
                  "hair": HAIRS.get(hair, hair if hair in HAIRS.values() else "hair1"),
                  "shirt": norm_hex(shirt, "f6e2b3"), "apron": norm_hex(apron, "3f7a62"),
                  "hat": norm_hex(hat) if hat else None},
        "inventory": inventory[:16],
        "hero": 0,                                  # item shown on the sign and on the counter
        "stock_grows": True,                        # shelves fill up as the story moves on
        "scene_overrides": scene_overrides or (previous or {}).get("scene_overrides", {}),
    }
    if character is not None:
        prof["character"] = character
    return prof

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "shop"

def save_profile(prof, folder="profiles"):
    """Writes <folder>/<slug>/profile.json and keeps every version in history/ so you can go back."""
    d = os.path.join(folder, slug(prof["business"]["name"]))
    os.makedirs(os.path.join(d, "history"), exist_ok=True)
    path = os.path.join(d, "profile.json")
    with open(path, "w") as f:
        json.dump(prof, f, indent=2)
    with open(os.path.join(d, "history", f"v{prof['version']:03d}.json"), "w") as f:
        json.dump(prof, f, indent=2)
    return path

def load_profile(path):
    with open(path) as f:
        return json.load(f)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", default="My Shop")
    ap.add_argument("--type", default="")
    ap.add_argument("--description", default="")
    ap.add_argument("--items", default="", help='e.g. "red cupcake; sourdough loaf; honey jar"')
    ap.add_argument("--ai", action="store_true", help="let Claude suggest the inventory")
    ap.add_argument("--primary", default="#c8402e"); ap.add_argument("--secondary", default="#8a2a22")
    ap.add_argument("--facade", default="#f6e2b3")
    ap.add_argument("--skin", default="medium", choices=list(SKINS))
    ap.add_argument("--hair", default="dark brown", choices=list(HAIRS))
    ap.add_argument("--shirt", default="#f6e2b3"); ap.add_argument("--apron", default="#3f7a62")
    ap.add_argument("--evolve", help="path to an existing profile.json to update")
    ap.add_argument("--character", default=None, metavar="CHARACTER.JSON",
                    help="character.json from the character creator: the player's own "
                         "shopkeeper is embedded under profile['character'] and stamped "
                         "into every scene instead of the default owner")
    ap.add_argument("--out", default="profile.json")
    a = ap.parse_args()
    prev = load_profile(a.evolve) if a.evolve else None
    character = None
    if a.character:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from dataclasses import asdict
        from character_creator import CharacterProfile
        character = asdict(CharacterProfile.load(a.character))
    p = build_profile(a.name, a.type, a.description, a.items, a.ai, a.primary, a.secondary, a.facade,
                      a.skin, a.hair, a.shirt, a.apron, previous=prev, character=character)
    with open(a.out, "w") as f:
        json.dump(p, f, indent=2)
    print(f"wrote {a.out} (version {p['version']}):")
    for it in p["inventory"]:
        print(f"  {it['name']:<28} -> {it['archetype']:<8} #{it['main']} / #{it['accent']}")

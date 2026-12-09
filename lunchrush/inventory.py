"""Business inventory — the student's ACTUAL products.

The 34 delivered scene images are business-neutral on purpose (a generic
small shop, no food, no branding), so they fit any business. But the
student's business is not generic: a bike shop stocks chains, tires and
helmets; a bakery stocks breads, pastries and cakes. This module derives
that real inventory from the venture profile — from the seed data the
venture already derives (media files and order records).

The inventory feeds the scene engine: ``render_scenes.venture_to_profile``
turns it into the business profile that Blender renders, so the pictures
show the student's own products. It is also shown on the GUI home page as
a summary of the business.

- ``derive_inventory(profile)``: concrete [{name, kind, source}] list.
- ``inventory_phrase(items)``: "chains, tires, and helmets".
- ``business_slug(profile)``: "Pedal & Wrench" -> "pedal-wrench".
"""

import re

# --- Vocabulary derived from the business -----------------------------------

CUSTOMER_WORDS = {
    "food": "diners", "goods": "shoppers",
    "digital": "learners", "services": "clients",
}

# What the shop itself is called, as a noun phrase (no "small" — the
# replacement adds that where the prompt has it).
BUSINESS_KINDS = {
    "food": "food shop", "goods": "goods shop",
    "digital": "digital shop", "services": "service workshop",
}

# Kind label for a media-derived inventory item, per business type.
MEDIA_KINDS = {
    "food": "dish", "goods": "product",
    "digital": "download", "services": "job",
}

# Words stripped from the ends of derived item names ("Chain replacement"
# -> "Chain"; "Brake repair" -> "Brake"; "new chain fitted" -> "chain").
_TRAILING_JUNK = {"replacement", "repair", "fitted", "replaced", "check", "true"}
_LEADING_JUNK = ("a ", "an ", "the ", "new ")


def slugify(name):
    """Business name -> safe folder/file slug: 'Pedal & Wrench' -> 'pedal-wrench'."""
    slug = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")
    return slug or "business"


def business_slug(profile):
    return slugify(profile.get("name", "business"))


def customer_word(profile):
    """Plural word for the business's customers ('cyclists', 'diners'...)."""
    return profile.get("customer_word") or CUSTOMER_WORDS.get(
        profile.get("business_type"), "customers")


def customer_word_singular(profile):
    word = customer_word(profile)
    return word[:-1] if word.endswith("s") else word


def business_kind(profile):
    """Noun phrase for the shop itself ('bicycle repair shop', 'bakery'...)."""
    return profile.get("business_kind") or BUSINESS_KINDS.get(
        profile.get("business_type"), "shop")


def _clean_name(raw):
    """One raw item string -> a short display name, or '' if nothing survives."""
    text = str(raw).lower().strip()
    text = re.sub(r"\s+x\d+$", "", text)          # "Wheel true x2" -> "Wheel true"
    for lead in _LEADING_JUNK:                    # "new chain fitted" -> "chain fitted"
        if text.startswith(lead):
            text = text[len(lead):]
            break
    words = text.split()
    while words and words[-1] in _TRAILING_JUNK:  # "chain fitted" -> "chain"
        words.pop()
    words = words[:2]                             # at most two words
    if not words:
        return ""
    return " ".join(w.capitalize() for w in words)


def _plural(name):
    """Naive plural for a short display name: Chain -> Chains, Hoodie -> Hoodies."""
    low = name.lower()
    if low.endswith("y") and len(low) > 1 and low[-2] not in "aeiou":
        return name[:-1] + "ies"
    if low.endswith("s"):
        return name + "es"
    return name + "s"


def derive_inventory(profile):
    """The business's actual inventory, from its own seed data.

    Reads ``media_items`` (descriptions like 'job photo: new chain fitted')
    and ``sample_orders`` (items like 'Tune-up + new tire'), normalises
    each into a short name, dedupes, and returns up to 6 items:
    [{"name", "kind", "source"}]. ``kind`` is the media kind for photo
    subjects and the order label for order items; ``source`` is 'photo'
    or 'order'. Media items come first — they are what customers see.
    """
    btype = profile.get("business_type", "food")
    media_kind = MEDIA_KINDS.get(btype, "product")
    order_kind = profile.get("order_label", "order")
    items = []
    seen = set()

    def _add(name, kind, source):
        clean = _clean_name(name)
        if not clean:
            return
        key = clean.lower()
        if key in seen:
            return
        seen.add(key)
        items.append({"name": clean, "kind": kind, "source": source})

    for _key, _w, _h, _top, _bottom, desc in profile.get("media_items", []):
        text = str(desc)
        if ": " in text:  # 'job photo: new chain fitted' -> 'new chain fitted'
            text = text.split(": ", 1)[1]
        _add(text, media_kind, "photo")
    for order in profile.get("sample_orders", []):
        for part in str(order.get("items", "")).split(" + "):
            _add(part, order_kind, "order")
    return items[:6]


def inventory_phrase(items, n=3):
    """First n inventory names as a readable list: 'chains, tires, and helmets'."""
    names = [_plural(it["name"]) for it in items[:n]]
    names = [nm[0].lower() + nm[1:] for nm in names]
    if not names:
        return "products"
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return f"{', '.join(names[:-1])}, and {names[-1]}"


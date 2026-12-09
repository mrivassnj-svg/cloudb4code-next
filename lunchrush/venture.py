"""Business-builder onboarding: the student builds THEIR OWN business.

LunchRush was one fixed, mundane example for everyone. Now the course
starts with a litany of choices about real business concepts, and the
answers become a venture profile that drives everything downstream:
the narrative, the seeded data, the labels, even the IAM policy.

A profile is plain JSON, stored at ``<state dir>/venture.json``:

    {
      "name": "Pedal & Wrench", "owner": "Alex",
      "business_type": "services",      # goods | digital | services | food
      "customers": "local",             # local | online | both | b2b
      "channel": "in_person",           # in_person | website | app | phone
      "order_shape": "booking",         # single | many | booking
      "data_profile": "customer_info",  # media | orders | customer_info | payments
      "scale_pattern": "steady",        # small | steady | spiky
      "priority": "reliability",        # cost | speed | reliability | privacy
      "team": "solo",                   # solo | small | roles
      "budget": "low",                  # low | modest | reliable
      "order_label": "booking",         # what one transaction is called
      "media_label": "job photos",      # what the bucket files are
      "sample_customers": ["Priya", "Sam", "Noor"],
      "media_items": [...],             # (key, w, h, top, bottom, description)
      "sample_orders": [...],           # 4 order dicts, timestamps in the rubric window
      "story_flags": {},                # set by the narrative engine
      "preset": "bikeshop" | null,
    }

LunchRush remains a built-in preset: answering nothing at the first
question, or ``--preset lunchrush``, loads it exactly as before.
"""

import json

from . import inventory

WINDOW_TIMES = ["2026-12-08T11:15:00", "2026-12-08T11:40:00",
                "2026-12-08T12:05:00", "2026-12-08T12:30:00"]
GENERIC_CUSTOMERS = ["Noor", "Ben", "Ana"]

# The litany: 10 questions, each a real business concept.
# "kind": "text" asks free text; "choice" asks a numbered 1..N pick.
# Each choice option is (label, stored value).
QUESTIONS = [
    {"id": "name", "kind": "text",
     "prompt": "What is your business called?",
     "hint": "Press Enter with nothing typed to use the example business, LunchRush."},
    {"id": "owner", "kind": "text",
     "prompt": "Your name — the owner?"},
    {"id": "business_type", "kind": "choice",
     "prompt": "What do you sell?",
     "options": [
         ("Physical goods — things you make or stock", "goods"),
         ("Digital products — files, courses, downloads", "digital"),
         ("Services — work you do for a customer", "services"),
         ("Food and drink", "food"),
     ]},
    {"id": "customers", "kind": "choice",
     "prompt": "Who are your customers?",
     "options": [
         ("Local walk-ins — people who come to you", "local"),
         ("Online orders — people who find you on the internet", "online"),
         ("Both — walk-ins and online", "both"),
         ("Other businesses, not the public", "b2b"),
     ]},
    {"id": "channel", "kind": "choice",
     "prompt": "How do customers reach you?",
     "options": [
         ("In person — they walk through the door", "in_person"),
         ("A website", "website"),
         ("An app", "app"),
         ("By phone", "phone"),
     ]},
    {"id": "order_shape", "kind": "choice",
     "prompt": "What does a typical order look like?",
     "options": [
         ("One item at a time", "single"),
         ("Many items in one order", "many"),
         ("A booking or subscription — a time slot, not a basket", "booking"),
     ]},
    {"id": "data_profile", "kind": "choice",
     "prompt": "What data matters most to your business?",
     "options": [
         ("Photos and media — things customers need to see", "media"),
         ("Order records — what was bought, when, by whom", "orders"),
         ("Customer information — names, addresses, history", "customer_info"),
         ("Payments — money in and money out", "payments"),
     ]},
    {"id": "scale_pattern", "kind": "choice",
     "prompt": "How big do you expect to get?",
     "options": [
         ("Stay small — a handful of customers a day", "small"),
         ("Grow steadily — a bit more every month", "steady"),
         ("Big spikes — quiet most of the day, then a rush", "spiky"),
     ]},
    {"id": "priority", "kind": "choice",
     "prompt": "What matters most right now?",
     "options": [
         ("Keep costs low — spend as little as possible", "cost"),
         ("Be fast — customers should never wait", "speed"),
         ("Never lose an order — nothing may go missing", "reliability"),
         ("Keep data private — customer details stay protected", "privacy"),
     ]},
    {"id": "team", "kind": "choice",
     "prompt": "Who works with you?",
     "options": [
         ("Just me", "solo"),
         ("A small team — we all do a bit of everything", "small"),
         ("Staff with different jobs — different people, different access", "roles"),
     ]},
    {"id": "budget", "kind": "choice",
     "prompt": "What is your budget for running this?",
     "options": [
         ("Almost nothing — free or nearly free, or it does not happen", "low"),
         ("A modest amount each month", "modest"),
         ("I will pay for reliability — it has to work", "reliable"),
     ]},
]

# Per-type defaults for the sandbox seed data. Presets override these.
_MEDIA_BY_TYPE = {
    "food": [
        ("photos/special.png", 64, 48, (214, 158, 74), (146, 94, 38), "photo: today's special"),
        ("photos/salad.png", 64, 48, (120, 200, 90), (46, 125, 50), "photo: garden salad"),
        ("photos/drink.png", 64, 48, (120, 180, 230), (40, 90, 180), "photo: iced drink"),
    ],
    "goods": [
        ("photos/item-a.png", 64, 48, (200, 120, 60), (120, 70, 30), "product photo A"),
        ("photos/item-b.png", 64, 48, (90, 140, 200), (40, 80, 140), "product photo B"),
        ("photos/item-c.png", 64, 48, (140, 190, 120), (70, 120, 60), "product photo C"),
    ],
    "digital": [
        ("photos/cover-a.png", 64, 48, (150, 100, 220), (80, 40, 140), "cover art A"),
        ("photos/cover-b.png", 64, 48, (60, 180, 180), (20, 100, 110), "cover art B"),
        ("photos/cover-c.png", 64, 48, (230, 170, 60), (150, 100, 20), "cover art C"),
    ],
    "services": [
        ("photos/work-a.png", 64, 48, (120, 130, 140), (60, 70, 80), "job photo A"),
        ("photos/work-b.png", 64, 48, (90, 110, 130), (40, 55, 70), "job photo B"),
        ("photos/work-c.png", 64, 48, (170, 170, 175), (100, 100, 105), "job photo C"),
    ],
}

_ORDERS_BY_TYPE = {
    "food": [
        ("Special + Drink", 14.50), ("Salad", 9.25),
        ("Special + Salad", 21.00), ("Drink x2", 6.00),
    ],
    "goods": [
        ("Hoodie", 28.00), ("Mug x2", 24.00),
        ("Tote bag", 16.00), ("Hoodie + Mug", 40.00),
    ],
    "digital": [
        ("E-book", 12.00), ("Course access", 49.00),
        ("Template pack", 19.00), ("E-book x2", 24.00),
    ],
    "services": [
        ("Consultation", 60.00), ("Repair + parts", 85.00),
        ("Full service booking", 120.00), ("Follow-up visit", 40.00),
    ],
}

MEDIA_LABELS = {
    "food": "menu photos", "goods": "product photos",
    "digital": "cover art", "services": "job photos",
}

ORDER_LABELS = {
    "services": "booking",
    "food": "order", "goods": "order", "digital": "order",
}

ADDRESSES = {
    "food": ["12 Oak St", "48 Pine Ave", "12 Oak St", "9 Elm Rd"],
    "goods": ["12 Oak St", "48 Pine Ave", "12 Oak St", "9 Elm Rd"],
    "digital": ["email delivery", "email delivery", "email delivery", "email delivery"],
    "services": ["shop drop-off", "customer home", "shop drop-off", "customer home"],
}

STATUSES = ["delivered", "delivered", "preparing", "out for delivery"]


def _media_items(business_type, override=None):
    if override:
        return [tuple(item) for item in override]
    return [tuple(item) for item in _MEDIA_BY_TYPE[business_type]]


def _sample_orders(profile, override=None):
    """Four order dicts for the profile's business type and customers."""
    if override:
        return [dict(o) for o in override]
    btype = profile["business_type"]
    customers = profile["sample_customers"]
    items = _ORDERS_BY_TYPE[btype]
    addresses = ADDRESSES[btype]
    orders = []
    for i, ((item, total), ts, addr) in enumerate(zip(items, WINDOW_TIMES, addresses)):
        orders.append({
            "customer": customers[i % len(customers)],
            "items": item, "total": total, "address": addr,
            "ts": ts, "status": STATUSES[i],
        })
    return orders


def derive(profile):
    """Fill in every derived field from the answered questions."""
    btype = profile["business_type"]
    profile["media_label"] = MEDIA_LABELS[btype]
    profile["order_label"] = ORDER_LABELS[btype]
    if "media_items" not in profile:
        profile["media_items"] = _media_items(btype)
    if "sample_customers" not in profile:
        profile["sample_customers"] = list(GENERIC_CUSTOMERS)
    if "sample_orders" not in profile:
        profile["sample_orders"] = _sample_orders(profile)
    # Inventory: the business's ACTUAL products, derived from its own
    # seed data (media descriptions + order items) — see inventory.py.
    profile.setdefault("customer_word",
                       inventory.CUSTOMER_WORDS.get(btype, "customers"))
    profile.setdefault("business_kind",
                       inventory.BUSINESS_KINDS.get(btype, "shop"))
    if "inventory" not in profile:
        profile["inventory"] = inventory.derive_inventory(profile)
    profile.setdefault("story_flags", {})
    profile.setdefault("preset", None)
    return profile


# --- Presets ---------------------------------------------------------------

PRESETS = {
    "lunchrush": {
        "name": "LunchRush", "owner": "Jordan", "business_type": "food",
        "customers": "online", "channel": "website", "order_shape": "many",
        "data_profile": "media", "scale_pattern": "spiky",
        "priority": "reliability", "team": "roles", "budget": "modest",
        "sample_customers": ["Jordan", "Sam", "Riley"],
        "media_items": [
            ("photos/burger.png", 64, 48, (214, 158, 74), (146, 94, 38),
             "menu photo: lunch special burger"),
            ("photos/salad.png", 64, 48, (120, 200, 90), (46, 125, 50),
             "menu photo: garden salad"),
            ("photos/drink.png", 64, 48, (120, 180, 230), (40, 90, 180),
             "menu photo: iced drink"),
        ],
        "sample_orders": [
            {"customer": "Jordan", "items": "Burger + Drink", "total": 14.50,
             "address": "12 Oak St", "ts": "2026-12-08T11:15:00", "status": "delivered"},
            {"customer": "Sam", "items": "Salad", "total": 9.25,
             "address": "48 Pine Ave", "ts": "2026-12-08T11:40:00", "status": "delivered"},
            {"customer": "Jordan", "items": "Burger + Salad", "total": 21.00,
             "address": "12 Oak St", "ts": "2026-12-08T12:05:00", "status": "preparing"},
            {"customer": "Riley", "items": "Drink x2", "total": 6.00,
             "address": "9 Elm Rd", "ts": "2026-12-08T12:30:00", "status": "out for delivery"},
        ],
        "preset": "lunchrush",
    },
    "bakery": {
        "name": "Crumb & Crust Bakery", "owner": "Maya", "business_type": "food",
        "customers": "both", "channel": "website", "order_shape": "single",
        "data_profile": "media", "scale_pattern": "steady",
        "priority": "cost", "team": "small", "budget": "low",
        "business_kind": "bakery",
        "sample_customers": ["Noor", "Ben", "Ana"],
        "media_items": [
            ("photos/croissant.png", 64, 48, (220, 170, 90), (150, 100, 40),
             "menu photo: butter croissant"),
            ("photos/sourdough.png", 64, 48, (190, 140, 80), (120, 85, 40),
             "menu photo: sourdough loaf"),
            ("photos/cake.png", 64, 48, (240, 180, 200), (170, 90, 120),
             "menu photo: birthday cake"),
        ],
        "sample_orders": [
            {"customer": "Noor", "items": "Croissant + coffee", "total": 7.50,
             "address": "12 Oak St", "ts": "2026-12-08T11:15:00", "status": "delivered"},
            {"customer": "Ben", "items": "Sourdough loaf", "total": 8.00,
             "address": "48 Pine Ave", "ts": "2026-12-08T11:40:00", "status": "delivered"},
            {"customer": "Noor", "items": "Birthday cake", "total": 32.00,
             "address": "12 Oak St", "ts": "2026-12-08T12:05:00", "status": "preparing"},
            {"customer": "Ana", "items": "Cinnamon roll x2", "total": 9.00,
             "address": "9 Elm Rd", "ts": "2026-12-08T12:30:00", "status": "out for delivery"},
        ],
        "preset": "bakery",
    },
    "bikeshop": {
        "name": "Pedal & Wrench", "owner": "Alex", "business_type": "services",
        "customers": "local", "channel": "in_person", "order_shape": "booking",
        "data_profile": "customer_info", "scale_pattern": "steady",
        "priority": "reliability", "team": "solo", "budget": "low",
        "customer_word": "cyclists", "business_kind": "bicycle repair shop",
        "sample_customers": ["Priya", "Sam", "Noor"],
        "media_items": [
            ("photos/chain.png", 64, 48, (120, 130, 140), (60, 70, 80),
             "job photo: new chain fitted"),
            ("photos/tire.png", 64, 48, (40, 40, 45), (10, 10, 12),
             "job photo: tire replaced"),
            ("photos/helmet.png", 64, 48, (220, 60, 60), (140, 20, 20),
             "job photo: helmet check"),
        ],
        "sample_orders": [
            {"customer": "Priya", "items": "Brake repair", "total": 45.00,
             "address": "shop drop-off", "ts": "2026-12-08T11:15:00", "status": "delivered"},
            {"customer": "Sam", "items": "Tune-up + new tire", "total": 85.00,
             "address": "customer home", "ts": "2026-12-08T11:40:00", "status": "delivered"},
            {"customer": "Priya", "items": "Chain replacement", "total": 60.00,
             "address": "shop drop-off", "ts": "2026-12-08T12:05:00", "status": "preparing"},
            {"customer": "Noor", "items": "Wheel true x2", "total": 40.00,
             "address": "customer home", "ts": "2026-12-08T12:30:00", "status": "out for delivery"},
        ],
        "preset": "bikeshop",
    },
}


def preset_profile(name):
    """Return a full derived profile for a preset name (KeyError if unknown)."""
    profile = json.loads(json.dumps(PRESETS[name]))  # deep copy
    return derive(profile)


def default_profile():
    """The LunchRush preset — what a sandbox without any venture uses."""
    return preset_profile("lunchrush")


# --- Storage ----------------------------------------------------------------

def venture_path(state):
    return state.root / "venture.json"


def save(state, profile):
    state.ensure_dirs()
    venture_path(state).write_text(json.dumps(profile, indent=2))


def _ensure_derived(profile):
    """Fill inventory vocabulary for profiles saved before it existed.

    In-memory only — the next save persists it. Lets an old venture.json
    (no inventory yet) use the new features without being rebuilt.
    """
    btype = profile.get("business_type", "food")
    profile.setdefault("customer_word",
                       inventory.CUSTOMER_WORDS.get(btype, "customers"))
    profile.setdefault("business_kind",
                       inventory.BUSINESS_KINDS.get(btype, "shop"))
    if "inventory" not in profile:
        profile["inventory"] = inventory.derive_inventory(profile)
    return profile


def load(state):
    """Load the saved profile, or None if the student has not built one yet."""
    p = venture_path(state)
    if not p.exists():
        return None
    try:
        return _ensure_derived(json.loads(p.read_text()))
    except (ValueError, OSError):
        # Corrupt venture file: treat as "no venture yet" instead of
        # crashing — same pattern as the per-lab state loaders.
        return None


def load_or_default(state):
    """The saved profile, or LunchRush when no venture exists yet."""
    return load(state) or default_profile()


# --- Onboarding --------------------------------------------------------------

def _ask_choice(q, input_fn, print_fn, answer=None):
    print_fn(f"\n{q['prompt']}")
    for i, (label, _value) in enumerate(q["options"], 1):
        print_fn(f"  {i}. {label}")
    if answer is not None:
        raw = str(answer)
        print_fn(f"  > {raw}")
    else:
        raw = input_fn("  Your choice (number): ").strip()
    try:
        n = int(raw)
    except ValueError:
        raise ValueError(f"'{raw}' is not a number — pick 1–{len(q['options'])}.")
    if not 1 <= n <= len(q["options"]):
        raise ValueError(f"Choice {n} is out of range — pick 1–{len(q['options'])}.")
    return q["options"][n - 1][1]


def _ask_text(q, input_fn, print_fn, answer=None):
    print_fn(f"\n{q['prompt']}")
    if q.get("hint"):
        print_fn(f"  ({q['hint']})")
    if answer is not None:
        raw = str(answer)
        print_fn(f"  > {raw if raw else '(left blank)'}")
    else:
        raw = input_fn("  > ").strip()
    return raw


def profile_from_answers(answers):
    """Build a profile from a flat answers list: [name, owner, q3..q10 choices].

    The first two entries are free text; the remaining nine are choice
    numbers (1-based) in question order. An empty name loads LunchRush.
    """
    if len(answers) < 11:
        raise ValueError(
            f"Need 11 answers (business name, owner, then 9 choices); got {len(answers)}.")
    name = str(answers[0]).strip()
    if not name:
        return preset_profile("lunchrush")
    profile = {"name": name, "owner": str(answers[1]).strip() or "you"}
    choice_questions = [q for q in QUESTIONS if q["kind"] == "choice"]
    for q, raw in zip(choice_questions, answers[2:]):
        try:
            n = int(raw)
        except (TypeError, ValueError):
            raise ValueError(f"Answer for '{q['id']}' must be a number, got {raw!r}.")
        if not 1 <= n <= len(q["options"]):
            raise ValueError(f"Answer for '{q['id']}' out of range: {n}.")
        profile[q["id"]] = q["options"][n - 1][1]
    return derive(profile)


def run_onboarding(state, input_fn=input, print_fn=print, answers=None):
    """Run the litany (interactively, or from an answers list) and save the profile.

    Returns the profile. An empty business name loads the LunchRush preset
    and skips the remaining questions.
    """
    print_fn("=== Build your business ===")
    print_fn("Before any cloud vocabulary, you build the business itself.")
    print_fn("Answer plainly — every choice shapes the story and the system you build.\n")

    if answers is not None:
        profile = profile_from_answers(answers)
        print_fn(f"Business: {profile['name']} (owner {profile['owner']})")
    else:
        name = _ask_text(QUESTIONS[0], input_fn, print_fn)
        if not name.strip():
            profile = preset_profile("lunchrush")
            print_fn("\nUsing the example business: LunchRush.")
        else:
            profile = {"name": name.strip()}
            profile["owner"] = _ask_text(QUESTIONS[1], input_fn, print_fn).strip() or "you"
            for q in QUESTIONS[2:]:
                profile[q["id"]] = _ask_choice(q, input_fn, print_fn)
            profile = derive(profile)
            print_fn(f"\nBusiness: {profile['name']} (owner {profile['owner']})")

    save(state, profile)
    print_fn(f"Saved your venture profile to {venture_path(state)}.")
    print_fn(f"  You sell: {profile['business_type']} | customers: {profile['customers']} | "
             f"reach: {profile['channel']}")
    print_fn(f"  Orders are: {profile['order_label']}s | media: {profile['media_label']} | "
             f"scale: {profile['scale_pattern']} | priority: {profile['priority']} | "
             f"team: {profile['team']} | budget: {profile['budget']}")
    return profile

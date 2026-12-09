"""Adaptive RPG narrative engine.

Scenes are DATA, not hardcoded spaghetti: each scene has an id, plain-language
text with {placeholders} filled from the venture profile, and choices — a
decision scene offers up to five, a recovery scene offers one way on, the
finale offers none.
A choice sets state flags and moves to the next scene. Text and choices
can carry a ``when`` condition — a dict of profile key → value (or list of
values) — so the same arc plays differently for every business:

- a food business gets menu photos; a services business gets job photos
  and bookings; a digital business gets cover art
- rush-hour spikes foreshadow the scaling scene early; steady growth does not
- "keep costs low" surfaces serverless / pay-per-use first in the Stage 3 hint
- "just me" turns the IAM scene into protecting customer data; a team turns
  it into staff permissions

The opening arc: business creation -> first problem (getting online) ->
the storage decision -> Stage 2 handoff. The arc now runs the whole
course: handoff -> how the app runs (Stage 3) -> how an order travels
(Stage 4) -> the rush and its bottleneck (Stage 5) -> who can change
what (Stage 6) -> releasing safely (Stage 7) -> why orders are slow
(Stage 8) -> the capstone defence -> finale. Stages 3-8 are story
scenes only, not runnable builds — the text says "in the story" where
that matters. The engine does not care how many scenes there are.
"""

from pathlib import Path

# --- Scene data ---------------------------------------------------------------
# "when" on a scene variant or a choice: {profile_key: value or [values]}.
# A scene with "variants" uses the first variant whose "when" matches;
# the plain "text" is the fallback. A choice without "when" always shows.

SCENES = [
    {
        "id": "day_one",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A small shop owner unlocking the front door of a tiny shop at sunrise, empty shelves inside, a blank hand-painted sign hanging by the door.",
        "text": (
            "It's your first morning as the owner of {biz_name}. The doors "
            "aren't open yet, the {media_label} aren't anywhere customers can "
            "see them, and nobody can reach you. {owner}, what do you do first?"
        ),
        "choices": [
            {"label": "Set up a way for customers to reach me",
             "set": {"first_move": "reach"}, "next": "getting_online"},
            {"label": "Figure out what customers will actually see first",
             "set": {"first_move": "catalog"}, "next": "catalog_first"},
            {"label": "Work out what this is going to cost me",
             "set": {"first_move": "budget"}, "next": "budget_check"},
        ],
    },
    {
        "id": "getting_online",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A small shop with a customer outside looking at a phone, while the owner pins a simple paper sign in the window and a small computer sits on the counter.",
        "variants": [
            {"when": {"channel": "in_person"},
             "text": (
                 "Most of your customers walk in through the door — but they "
                 "still check you out before they come. They ask friends, they "
                 "look at a map, they want to know you're real before they travel. "
                 "Your business needs to exist somewhere people can find it, even "
                 "if the sale happens face to face.")},
            {"when": {"channel": "website"},
             "text": (
                 "Your customers find you on the internet, so your business has "
                 "to live there too: a page they can open, {media_label} they can "
                 "look at, and a way to place their {order_label}. None of that exists "
                 "yet — right now {biz_name} is just a name in your head.")},
            {"when": {"channel": "app"},
             "text": (
                 "Your customers expect an app: something on their phone that "
                 "shows {media_label}, takes {order_label}s, and tells them "
                 "when it's ready. An app is a whole system behind one small "
                 "screen — and you have to build that system piece by piece.")},
            {"when": {"channel": "phone"},
             "text": (
                 "Your customers call you. That sounds simple — until three "
                 "people ring at once, one wants a price, one wants to change "
                 "their {order_label}, and you have no record of any of it. The "
                 "phone works, but it remembers nothing.")},
        ],
        "text": (
            "Your customers need a way to reach {biz_name}. Right now there "
            "isn't one."),
        "choices": [
            {"label": "Put up something simple customers can find",
             "set": {"reach": "simple"}, "next": "first_customer"},
            {"label": "Take orders by hand for now and sort the system out later",
             "set": {"reach": "manual"}, "next": "first_customer"},
        ],
    },
    {
        "id": "catalog_first",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner holding up printed photos of products while a customer studies a display board of pictures on a market stall.",
        "variants": [
            {"when": {"business_type": "food"},
             "text": (
                 "Before anyone orders, they want to see the food: the {media_label} "
                 "are what sell it. A customer who can't see the special won't "
                 "order the special. Those photos have to live somewhere customers "
                 "can load them — and somewhere you can find them again.")},
            {"when": {"business_type": "goods"},
             "text": (
                 "Before anyone buys, they want to see the product: the {media_label} "
                 "are what sell it. A customer who can't see what they're buying "
                 "won't buy it. Those photos have to live somewhere customers can "
                 "load them — and somewhere you can find them again.")},
            {"when": {"business_type": "digital"},
             "text": (
                 "Before anyone buys, they want a preview: the {media_label} are "
                 "what sell it. A customer who can't see what they're getting won't "
                 "pay for it. Those files have to live somewhere customers can load "
                 "them — and somewhere you can find them again.")},
            {"when": {"business_type": "services"},
             "text": (
                 "Before anyone books, they want proof of the work: the {media_label} "
                 "are what sell it. A customer who can't see the quality won't book "
                 "the job. Those photos have to live somewhere customers can load "
                 "them — and somewhere you can find them again.")},
        ],
        "text": "Customers need to see what you offer before they buy it.",
        "choices": [
            {"label": "Get the photos where customers can see them",
             "set": {"catalog": "shown"}, "next": "first_customer"},
        ],
    },
    {
        "id": "budget_check",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner at a wooden table counting a small pile of coins beside a notebook and a glass savings jar, thinking hard.",
        "variants": [
            {"when": {"budget": "low"},
             "text": (
                 "Your budget is almost nothing, so every choice from here on "
                 "is a cost choice: what can you build for free, what can wait, "
                 "and what would you pay for only when it earns its keep? "
                 "Keep that question in your pocket — it comes back at every stage.")},
            {"when": {"budget": "modest"},
             "text": (
                 "You have a modest amount each month. Enough to run something "
                 "real, not enough to waste. Every choice from here on is a "
                 "trade-off: what is worth paying for, and what is just habit?")},
            {"when": {"budget": "reliable"},
             "text": (
                 "You will pay for reliability: it has to work, every time. "
                 "That is a real budget — but it only helps if you spend it on "
                 "the parts that actually break, not on the parts that look impressive.")},
        ],
        "text": "Money is a constraint. Keep it in mind at every stage.",
        "choices": [
            {"label": "Spend where it matters, starting with getting found",
             "set": {"budget_mindset": "careful"}, "next": "first_customer"},
        ],
    },
    {
        "id": "first_customer",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A first customer at a shop counter while the owner writes the order down in a paper notebook, a pencil behind the ear.",
        "variants": [
            {"when": {"order_shape": "booking"},
             "text": (
                 "Your first customer arrives — {first_customer}. They want to "
                 "book a time, not buy a basket: each {order_label} is a slot in "
                 "your day, and if you lose it, that hour is gone. You write it "
                 "down... somewhere. Where exactly?")},
            {"when": {"order_shape": "many"},
             "text": (
                 "Your first customer arrives — {first_customer}. They want "
                 "several things at once, in one {order_label}. You write it "
                 "down... somewhere. Where exactly? And when they come back "
                 "tomorrow and ask what they ordered, will you be able to tell them?")},
            {"when": {"order_shape": "single"},
             "text": (
                 "Your first customer arrives — {first_customer}. One item, one "
                 "{order_label}, simple. You write it down... somewhere. Where "
                 "exactly? And when the tenth customer arrives, will you still "
                 "find the first one's order?")},
        ],
        "text": "Your first customer arrives. You need to record the {order_label}.",
        "choices": [
            {"label": "Write it on paper — quick and easy",
             "set": {"record": "paper"}, "next": "storage_decision"},
            {"label": "Put it in a list I can search later",
             "set": {"record": "searchable"}, "next": "storage_decision"},
        ],
    },
    {
        "id": "storage_decision",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. Two piles on a counter: a stack of whole photo prints on one side and a neat card file of order slips on the other, the owner looking between them.",
        "variants": [
            {"when": {"business_type": "food"},
             "text": (
                 "A week in, you have two kinds of information and they are not "
                 "the same thing. The {media_label} — whole files customers load "
                 "to look at. And the {order_label} records — who ordered what, "
                 "when, for how much — which you need to search, sort, and update. "
                 "Where do you keep each?")},
            {"when": {"business_type": "services"},
             "text": (
                 "A week in, you have two kinds of information and they are not "
                 "the same thing. The {media_label} — whole files that prove the "
                 "work. And the {order_label} records — who booked what, when, "
                 "for how much — which you need to search, sort, and update. "
                 "Where do you keep each?")},
            {"when": {"business_type": "digital"},
             "text": (
                 "A week in, you have two kinds of information and they are not "
                 "the same thing. The {media_label} — whole files customers "
                 "download. And the {order_label} records — who bought what, when, "
                 "for how much — which you need to search, sort, and update. "
                 "Where do you keep each?")},
            {"when": {"business_type": "goods"},
             "text": (
                 "A week in, you have two kinds of information and they are not "
                 "the same thing. The {media_label} — whole files customers look "
                 "at before they buy. And the {order_label} records — who bought "
                 "what, when, for how much — which you need to search, sort, and "
                 "update. Where do you keep each?")},
        ],
        "text": "You have two kinds of information. Where do you keep each?",
        "choices": [
            {"label": "Everything in one place — simpler that way",
             "set": {"storage_choice": "one_place"}, "next": "storage_mistake"},
            {"label": "Photos in one place, records in another — they do different jobs",
             "set": {"storage_choice": "split"}, "next": "storage_right"},
            {"label": "Wait — what is the actual difference between the two?",
             "set": {"storage_choice": "asked"}, "next": "storage_explain"},
        ],
    },
    {
        "id": "storage_mistake",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner digging through a messy heap of mixed papers and photos on the floor, a wall clock ticking, looking frustrated.",
        "text": (
            "You put everything in one place. A week later {first_customer} "
            "asks what they ordered last Tuesday — and you can't find it. The "
            "files are all there, but you can't search inside them, can't sort "
            "them by date, can't update one line without replacing the whole "
            "thing. One place felt simple. It wasn't — it was just hidden work."),
        "choices": [
            {"label": "Do it the other way — split them",
             "set": {"storage_choice": "split_after_mistake"}, "next": "storage_right"},
        ],
    },
    {
        "id": "storage_explain",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A split scene: a wooden shelf holding whole photo prints on the left, a tidy card catalog drawer on the right, a finger pointing at each in turn.",
        "variants": [
            {"when": {"business_type": "food"},
             "text": (
                 "Here's the difference, in your own business. A menu photo is "
                 "a whole file: you store it, you load it, done. An {order_label} "
                 "record is structured: you need to find all orders from one "
                 "customer, or all orders between noon and one, or change one "
                 "order's status without touching the rest. Whole files belong in "
                 "object storage. Searchable records belong in a database. "
                 "Different jobs, different tools.")},
            {"when": {"business_type": "services"},
             "text": (
                 "Here's the difference, in your own business. A job photo is "
                 "a whole file: you store it, you load it, done. A {order_label} "
                 "record is structured: you need to find all bookings for one "
                 "customer, or all bookings on one day, or change one booking's "
                 "status without touching the rest. Whole files belong in object "
                 "storage. Searchable records belong in a database. Different "
                 "jobs, different tools.")},
            {"when": {"business_type": "digital"},
             "text": (
                 "Here's the difference, in your own business. Cover art is a "
                 "whole file: you store it, a customer downloads it, done. An "
                 "{order_label} record is structured: you need to find all "
                 "purchases by one customer, or all sales in a month, or refund "
                 "one purchase without touching the rest. Whole files belong in "
                 "object storage. Searchable records belong in a database. "
                 "Different jobs, different tools.")},
            {"when": {"business_type": "goods"},
             "text": (
                 "Here's the difference, in your own business. A product photo "
                 "is a whole file: you store it, a customer loads it, done. An "
                 "{order_label} record is structured: you need to find all orders "
                 "from one customer, or all orders in a week, or change one "
                 "order's status without touching the rest. Whole files belong "
                 "in object storage. Searchable records belong in a database. "
                 "Different jobs, different tools.")},
        ],
        "text": "Whole files and searchable records are different jobs.",
        "choices": [
            {"label": "Got it — split them",
             "set": {"storage_choice": "split_after_ask"}, "next": "storage_right"},
        ],
    },
    {
        "id": "storage_right",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A tidy wooden shelf of photo prints beside a neat card catalog, the shop owner smiling and wiping hands on an apron.",
        "variants": [
            {"when": {"scale_pattern": "spiky", "priority": "cost"},
             "text": (
                 "Right. {media_label} in object storage, {order_label} records "
                 "in a database. And two things to remember for later. First: "
                 "when the rush hits, everything arrives at once — you'll need "
                 "to handle that spike without the system falling over. Second: "
                 "your budget is tight, so when you choose how the app runs, "
                 "pay-per-use — only paying when code actually runs — is worth "
                 "a hard look before anything that charges you while it idles.")},
            {"when": {"scale_pattern": "spiky"},
             "text": (
                 "Right. {media_label} in object storage, {order_label} records "
                 "in a database. And one thing to remember for later: when the "
                 "rush hits, everything arrives at once. Quiet morning, slammed "
                 "afternoon — you'll need to handle that spike without the "
                 "system falling over. That's a whole stage of its own.")},
            {"when": {"priority": "cost"},
             "text": (
                 "Right. {media_label} in object storage, {order_label} records "
                 "in a database. And one thing to remember for later: your "
                 "budget is tight, so when you choose how the app runs, "
                 "pay-per-use — only paying when code actually runs — is worth "
                 "a hard look before anything that charges you while it idles.")},
            {"when": {"priority": "privacy"},
             "text": (
                 "Right. {media_label} in object storage, {order_label} records "
                 "in a database. And one thing to remember for later: those "
                 "records hold your customers' details. Who gets to see them — "
                 "and who gets to change them — is a decision you'll have to "
                 "make deliberately, not by accident.")},
            {"when": {"priority": "reliability"},
             "text": (
                 "Right. {media_label} in object storage, {order_label} records "
                 "in a database. And one thing to remember for later: you said "
                 "nothing may go missing. That means the records have to survive "
                 "a bad day — a crash, a mistake, a wrong click — and still be there.")},
            {"when": {"priority": "speed"},
             "text": (
                 "Right. {media_label} in object storage, {order_label} records "
                 "in a database. And one thing to remember for later: you said "
                 "customers should never wait. That means the slow part of the "
                 "system — not the fast part — is what decides how it feels.")},
        ],
        "text": (
            "Right. {media_label} in object storage, {order_label} records "
            "in a database."),
        "choices": [
            {"label": "What about who can change what?",
             "set": {"asked_iam": True}, "next": "iam_foreshadow"},
            {"label": "Let's build it for real now",
             "set": {"asked_iam": False}, "next": "handoff"},
        ],
    },
    {
        "id": "iam_foreshadow",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A locked wooden cabinet holding customer files, a ring of different keys on hooks, the owner holding one key and thinking.",
        "variants": [
            {"when": {"team": "solo"},
             "text": (
                 "There's no staff yet — it's just you. But those records hold "
                 "your customers' names, addresses, and payment details, and "
                 "they are in your hands now. The question isn't who on your "
                 "team can change a price. It's: what happens if the wrong "
                 "person — or the wrong piece of code — gets in? Protecting "
                 "customer data is your job even when you're the only one here.")},
            {"when": {"team": "small"},
             "text": (
                 "You have a small team and everyone does a bit of everything — "
                 "which means everyone can touch everything, including the "
                 "prices and the customer records. Sooner or later someone "
                 "changes something they shouldn't have. Who should be allowed "
                 "to do what — and how will you know when it happens?")},
            {"when": {"team": "roles"},
             "text": (
                 "Your staff have different jobs, so they need different access. "
                 "The person who writes the menu should not be able to see "
                 "financial records; the person who delivers should not be able "
                 "to change prices. Sooner or later someone changes something "
                 "they shouldn't have — who should be allowed to do what?")},
        ],
        "text": "Who can change what? That question is coming.",
        "choices": [
            {"label": "Let's build it for real now",
             "set": {}, "next": "handoff"},
        ],
    },
    {
        "id": "handoff",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner at a workbench with a storage bucket and a ledger, hammer and tools nearby, ready to build.",
        "text": (
            "That's the story so far — and now it stops being a story. "
            "Everything you just decided, you now build for real in Stage 2: "
            "provision a bucket and a database for {biz_name}, store your "
            "{media_label}, store your {order_label} records, and prove with "
            "the rubric that each kind of data is in the right place. Then "
            "break it, diagnose it, and fix it — that's the lab. But the "
            "story doesn't end there. Stage 2 is the first build step, not "
            "the whole course — and the next question is already waiting: "
            "now that the data has a home, how will the app itself run?"),
        "choices": [
            {"label": "Keep going — how does the app run?",
             "set": {}, "next": "compute_decision"},
        ],
    },
    # --- Stage 3: How will our application run? ---------------------------
    {
        "id": "compute_decision",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. Three machines side by side on a table: a big humming server box, a small box with a lightning bolt, and a shipping container crate.",
        "variants": [
            {"when": {"priority": "cost", "budget": "low"},
             "text": (
                 "The app has to run somewhere, and in the story there are "
                 "three ways to do it. One: a machine that stays on all day — "
                 "you pay for every hour, even the quiet ones. Two: code that "
                 "runs only when a customer asks — you pay only when it "
                 "actually runs, which the story calls pay-per-use. Three: a "
                 "container, a box that holds your code and can move from "
                 "machine to machine. Your budget is almost nothing, so the "
                 "pay-per-use idea goes first: why pay for hours when nobody "
                 "ordered anything?")},
            {"when": {"priority": "cost"},
             "text": (
                 "The app has to run somewhere, and in the story there are "
                 "three ways to do it: a machine that stays on all day, code "
                 "that runs only when a customer asks — pay-per-use, you pay "
                 "only when it actually runs — and a container, a box that "
                 "holds your code and can move from machine to machine. Your "
                 "budget is tight, so the pay-per-use idea goes first.")},
            {"when": {"priority": "speed"},
             "text": (
                 "The app has to run somewhere, and in the story there are "
                 "three ways to do it: a machine that stays on all day, code "
                 "that runs only when a customer asks — pay-per-use — and a "
                 "container, a box that holds your code and can move from "
                 "machine to machine. You said customers should never wait, so "
                 "the always-on machine goes first: ready the second someone "
                 "asks. But always ready has a price — it charges you while it "
                 "waits, too.")},
            {"when": {"priority": "reliability"},
             "text": (
                 "The app has to run somewhere, and in the story there are "
                 "three ways to do it: a machine that stays on all day, code "
                 "that runs only when a customer asks — pay-per-use — and a "
                 "container, a box that holds your code and can move from "
                 "machine to machine. You said nothing may go missing, so the "
                 "first idea is a setup that restarts itself if something "
                 "crashes — if one copy of the app falls over, another one is "
                 "already standing.")},
            {"when": {"priority": "privacy"},
             "text": (
                 "The app has to run somewhere, and in the story there are "
                 "three ways to do it: a machine that stays on all day, code "
                 "that runs only when a customer asks — pay-per-use — and a "
                 "container, a box that holds your code and can move from "
                 "machine to machine. You said customer details stay "
                 "protected, so the first idea is keeping the code and the "
                 "data in one place you control — nothing about your customers "
                 "travels somewhere you can't see.")},
        ],
        "text": (
            "The app has to run somewhere, and in the story there are three "
            "ways to do it: a machine that stays on all day, code that runs "
            "only when a customer asks — pay-per-use — and a container, a box "
            "that holds your code and can move from machine to machine. "
            "Which one fits {biz_name}?"),
        "choices": [
            {"label": "Pay only when the code actually runs",
             "set": {"compute": "pay_per_use"}, "next": "compute_right"},
            {"label": "Keep a machine running all day, ready instantly",
             "when": {"budget": "low"},
             "set": {"compute": "always_on"}, "next": "compute_bill"},
            {"label": "Keep a machine running all day, ready instantly",
             "when": {"budget": ["modest", "reliable"]},
             "set": {"compute": "always_on"}, "next": "compute_right"},
            {"label": "A setup that restarts itself if something crashes",
             "set": {"compute": "self_healing"}, "next": "compute_right"},
            {"label": "Keep the code and the data in one place I control",
             "set": {"compute": "one_place"}, "next": "compute_right"},
        ],
    },
    {
        "id": "compute_bill",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner staring in shock at a huge paper bill, a server box humming all night under a moonlit window, coins spilling from a jar.",
        "text": (
            "A week later the bill arrives, and in the story it's a shock. "
            "The machine ran all day and all night — through the quiet hours, "
            "through the night, through the hours when nobody ordered a thing "
            "— and you paid for every one of those hours. It wasn't the price "
            "of one hour that hurt. It was paying for hours nobody used. Your "
            "budget was almost nothing, and the machine didn't care."),
        "choices": [
            {"label": "Switch to pay-per-use — pay only when the code actually runs",
             "set": {"compute": "pay_per_use_after_bill"}, "next": "compute_right"},
        ],
    },
    {
        "id": "compute_right",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner pointing proudly at the one machine they chose among three, a small green flag planted beside it, the shop humming along.",
        "text": (
            "Right. In the story, {biz_name}'s app now runs the way you "
            "chose — and the choice isn't free or perfect, it's a trade-off: "
            "what you pay for, what you wait for, what survives a bad day. "
            "That trade-off thinking is the whole of this stage. The app runs. "
            "Now the next question: when a customer places their {order_label}, "
            "how does it find the app at all?"),
        "choices": [
            {"label": "Follow an order — how does it travel?",
             "set": {}, "next": "request_journey"},
        ],
    },
    # --- Stage 4: How does an order travel? --------------------------------
    {
        "id": "request_journey",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A paper order envelope traveling along a dotted path from a customer, past a big directory book, to a small server rack.",
        "variants": [
            {"when": {"channel": "website"},
             "text": (
                 "A customer opens your website and places their {order_label}. "
                 "In the story, that {order_label} has to travel: first it "
                 "needs a name — the name of your ordering service — then that "
                 "name has to turn into an address, then the {order_label} has "
                 "to arrive at the service that handles it. Every hop is "
                 "written down in a log, so if something goes wrong you can see "
                 "exactly where the journey stopped.")},
            {"when": {"channel": "app"},
             "text": (
                 "A customer taps your app and places their {order_label}. In the "
                 "story, that {order_label} has to travel: first it needs a "
                 "name — the name of your ordering service — then that name has "
                 "to turn into an address, then the {order_label} has to arrive "
                 "at the service that handles it. Every hop is written down in "
                 "a log, so if something goes wrong you can see exactly where "
                 "the journey stopped.")},
            {"when": {"channel": "phone"},
             "text": (
                 "A customer phones in their {order_label}. In the story, that "
                 "{order_label} still has to travel: first it needs a name — "
                 "the name of your ordering service — then that name has to turn "
                 "into an address, then the {order_label} has to arrive at the "
                 "service that handles it. Every hop is written down in a log, "
                 "so if something goes wrong you can see exactly where the "
                 "journey stopped.")},
            {"when": {"channel": "in_person"},
             "text": (
                 "A customer walks in and places their {order_label} at the "
                 "counter. In the story, that {order_label} still has to "
                 "travel: first it needs a name — the name of your ordering "
                 "service — then that name has to turn into an address, then "
                 "the {order_label} has to arrive at the service that handles "
                 "it. Every hop is written down in a log, so if something goes "
                 "wrong you can see exactly where the journey stopped.")},
        ],
        "text": (
            "A customer places their {order_label}. In the story, that "
            "{order_label} has to travel: first it needs a name — the name of "
            "your ordering service — then that name has to turn into an "
            "address, then the {order_label} has to arrive at the service that "
            "handles it. Every hop is written down in a log."),
        "choices": [
            {"label": "Send the order to the ordering service",
             "set": {"journey": "correct_name"}, "next": "request_hops"},
            {"label": "Type a name from memory and send it there",
             "set": {"journey": "guessed_name"}, "next": "request_wrong_name"},
            {"label": "Check the name against the list first, then send it",
             "set": {"journey": "checked_name"}, "next": "request_hops"},
        ],
    },
    {
        "id": "request_wrong_name",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A returned paper envelope with a big red cross on it, a confused customer at a counter, an undelivered parcel beside them.",
        "text": (
            "The name you typed isn't a service anyone knows. In the story, "
            "the request fails cleanly: nothing breaks, nothing is lost, no "
            "{order_label} goes to the wrong place — the system simply says it "
            "doesn't know that name, and the {order_label} goes nowhere. A "
            "clean failure is good news: it means the system checked before "
            "it acted."),
        "choices": [
            {"label": "Check the name and send it again",
             "set": {"journey": "corrected_name"}, "next": "request_hops"},
        ],
    },
    {
        "id": "request_hops",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. Three stops along a dotted path: a wooden signpost, a map pin, and a small server rack glowing green, a paper order moving between them.",
        "text": (
            "Watch the {order_label} travel, in the story. First the name: "
            "{biz_name}'s ordering service. Then the name turns into an "
            "address — the place the service actually lives. Then the "
            "{order_label} arrives, and the service answers: got it. Every hop "
            "is written in the log — name, address, answer — so if one "
            "ever goes missing, you don't guess where it stopped. "
            "You read the log."),
        "choices": [
            {"label": "The orders arrive. Now what happens when they all arrive at once?",
             "set": {}, "next": "rush"},
        ],
    },
    # --- Stage 5: What happens during the lunch rush? -----------------------
    {
        "id": "rush",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A crowd of customers all arriving at a shop counter at once, one small order machine struggling, a wall clock showing noon.",
        "variants": [
            {"when": {"scale_pattern": "spiky"},
             "text": (
                 "Then the rush hits — all at once. Quiet morning, and then "
                 "every customer arrives in the same hour, and the "
                 "{order_label}s pile up faster than one copy of the app can "
                 "handle them. This is the spike you knew was coming. What do "
                 "you do?")},
            {"when": {"scale_pattern": "steady"},
             "text": (
                 "Then growth creeps up on you. A few more customers every "
                 "week, and one day the {order_label}s arrive faster than one "
                 "copy of the app can handle them. Nothing dramatic — just "
                 "more, until more is too much. What do you do?")},
            {"when": {"scale_pattern": "small"},
             "text": (
                 "Then a quiet day turns busy without warning. One customer "
                 "tells a friend, the friend tells two more, and suddenly the "
                 "{order_label}s arrive faster than one copy of the app can "
                 "handle them. Small doesn't mean safe from a rush. What do "
                 "you do?")},
        ],
        "text": (
            "Then the {order_label}s arrive faster than one copy of the app "
            "can handle them. What do you do?"),
        "choices": [
            {"label": "Add more copies of the app to share the load",
             "set": {"rush_response": "more_instances"}, "next": "rush_bottleneck"},
            {"label": "Let the orders wait in line and catch up when it quiets down",
             "set": {"rush_response": "queue"}, "next": "rush_bottleneck"},
        ],
    },
    {
        "id": "rush_bottleneck",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A row of identical order machines all queuing at one narrow doorway, a single filing cabinet behind it, orders piling up.",
        "text": (
            "More copies helped — at first. The line got shorter, the waiting "
            "got better. Then it stopped helping. You add copies and nothing "
            "changes: the {order_label}s still crawl at the busiest moment. "
            "Adding more of the app isn't fixing it anymore, which means the "
            "slow part isn't the app. So what is it? Name the bottleneck — "
            "the one part everything has to pass through."),
        "choices": [
            {"label": "The database — every order has to be written there, and it's the one thing we never copied",
             "set": {"bottleneck": "database"}, "next": "rush_fixed"},
            {"label": "Add even more copies of the app",
             "set": {"bottleneck": "more_instances"}, "next": "rush_more_instances"},
            {"label": "The media files are too big to load",
             "set": {"bottleneck": "media"}, "next": "rush_wrong_guess"},
        ],
    },
    {
        "id": "rush_more_instances",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. An even bigger pile of identical order machines crowded around one narrow doorway, the owner scratching their head.",
        "text": (
            "You add more copies, and the {order_label}s still crawl. Of "
            "course they do: ten copies of the app all waiting on the same one "
            "place to write the records is still one place. More copies of the "
            "fast part never fixes the slow part. Stop adding. Look at what's "
            "actually slow."),
        "choices": [
            {"label": "Stop — look at what's actually slow",
             "set": {}, "next": "rush_bottleneck"},
        ],
    },
    {
        "id": "rush_wrong_guess",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner inspecting big photo prints with a magnifying glass while a queue of orders waits impatiently behind them.",
        "text": (
            "You check the {media_label}. They load fine — a customer looking "
            "at a photo isn't what's slow. The slow part is the {order_label}s "
            "themselves, and every one of them has to be written down "
            "somewhere before the customer gets an answer. That's the part to "
            "look at."),
        "choices": [
            {"label": "Look at where the orders get written",
             "set": {}, "next": "rush_bottleneck"},
        ],
    },
    {
        "id": "rush_fixed",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A wide-open doorway with a single sturdy filing cabinet, orders flowing smoothly through it in a neat line, the owner relieved.",
        "text": (
            "That's it. Every {order_label} has to be written in the "
            "database, and there is only one of it — so while the app can have "
            "ten copies, the records still queue up at one door. Adding "
            "instances helped until the database became the bottleneck, and no "
            "number of app copies fixes that. In the story, that's the lesson "
            "of the rush: scaling the fast part only works until you meet the "
            "slow part — and then you have to fix the slow part itself."),
        "choices": [
            {"label": "The rush is handled. Who can change what around here?",
             "set": {}, "next": "iam_decision"},
        ],
    },
    # --- Stage 6: Who can change what? --------------------------------------
    {
        "id": "iam_decision",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. Four different staff badges hanging on hooks, a locked cabinet of customer files, the owner holding a handwritten permissions list.",
        "variants": [
            {"when": {"team": "solo"},
             "text": (
                 "It's still just you — but the question from the start of the "
                 "story is back, and it's bigger now. Those records hold your "
                 "customers' names, addresses, and payment details. The app can "
                 "read them, you can read them — but what happens when a piece "
                 "of code you didn't write carefully gets in? Or when you hire "
                 "your first helper? Who can do what — and how will you know "
                 "when it happens?")},
            {"when": {"team": "small"},
             "text": (
                 "Your small team all does a bit of everything — which means "
                 "everyone can touch everything, including the prices and the "
                 "customer records. Sooner or later someone changes something "
                 "they shouldn't have, and nobody will know who. Who should be "
                 "allowed to do what — and how will you know when it happens?")},
            {"when": {"team": "roles"},
             "text": (
                 "Your staff have different jobs, so they need different "
                 "access. The person who writes the menu should not be able to "
                 "see financial records; the person who delivers should not be "
                 "able to change prices. Sooner or later someone changes "
                 "something they shouldn't have — who should be allowed to do "
                 "what, and how will you know when it happens?")},
        ],
        "text": "Who can change what? That question is coming.",
        "choices": [
            {"label": "Write down who can do what — a permissions list the system enforces",
             "set": {"iam": "permissions_list"}, "next": "iam_right"},
            {"label": "Let everyone touch everything — we're all trusted here",
             "set": {"iam": "everyone_everything"}, "next": "iam_mistake"},
            {"label": "Only I can change prices; everyone else takes orders",
             "when": {"team": ["small", "roles"]},
             "set": {"iam": "owner_prices"}, "next": "iam_right"},
        ],
    },
    {
        "id": "iam_mistake",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A price tag accidentally changed on a shelf, a customer frowning at it, an open cabinet with customer files visible to everyone.",
        "text": (
            "A week later, a price is wrong. Nobody meant to change it — "
            "someone was updating the menu and the price field was right there, "
            "open to everyone, so it got changed by accident. And while you "
            "look into it, you realise something worse: everyone on the team "
            "could also see your customers' details — names, addresses, "
            "payment records — because nothing said they couldn't. Trust isn't "
            "a permission system. A promise doesn't stop a wrong click."),
        "choices": [
            {"label": "Write the permissions as code — a list the system enforces, not a promise",
             "set": {"iam": "permissions_after_mistake"}, "next": "iam_right"},
        ],
    },
    {
        "id": "iam_right",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A tidy permissions board with keys and badges in neat rows, a locked cabinet, a small logbook recording every change.",
        "text": (
            "Right. In the story, the permissions are written down as a list "
            "the system enforces: who can read the customer records, who can "
            "change a price, who can only take {order_label}s — and every "
            "change is recorded, so you know who did what. The owner can do "
            "everything; everyone else can do exactly their job and nothing "
            "more. That's the stage: who can change what, decided on purpose, "
            "not by accident."),
        "choices": [
            {"label": "The system is protected. Time to change it — carefully.",
             "set": {}, "next": "release"},
        ],
    },
    # --- Stage 7: How do we release an update? ------------------------------
    {
        "id": "release",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner at a desk with a fresh new menu page and a test checklist, a red warning lamp glowing above a workbench.",
        "text": (
            "A change is ready: a new item on the menu, a better ordering "
            "page — something your customers will see. Before it goes live, "
            "the story runs a test: does the change actually work? And the "
            "test fails. The change is broken in a way customers would notice. "
            "What do you do?"),
        "choices": [
            {"label": "Fix the test first — find out what's actually broken",
             "set": {"release_choice": "fix_first"}, "next": "release_gate"},
            {"label": "Ship it anyway — customers are waiting",
             "set": {"release_choice": "ship_anyway"}, "next": "release_fail"},
        ],
    },
    {
        "id": "release_fail",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A broken shop page on a computer screen, customers waiting outside, the owner pulling a big rollback lever.",
        "text": (
            "The broken change goes live, and customers see it at once: the "
            "new page doesn't work, and the {order_label}s behind it don't go "
            "through. Now you're fixing it in front of everyone, with "
            "customers waiting. So you roll it back — take the broken change "
            "back out — and the old version comes back. The system is whole "
            "again, but the lesson is plain: a failing test was trying to tell "
            "you something, and shipping anyway didn't save time. It spent it."),
        "choices": [
            {"label": "Roll it back, then fix the test properly",
             "set": {"release_choice": "rolled_back"}, "next": "release_gate"},
        ],
    },
    {
        "id": "release_gate",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A wooden gate with a guard checking a paper change before letting it through, a lit path leading to the open shop beyond.",
        "text": (
            "The test is fixed, the change works — and now the story shows you "
            "the last fork in this stage, and it matters. Delivery means the "
            "change travels as far as the gate and stops: a person looks at it "
            "and approves it before it goes live. Deployment means it goes "
            "live automatically once the tests pass — no person in the way. "
            "Both are honest ways to release; they are not the same thing. "
            "Delivery stops at a human approval gate. Deployment goes "
            "automatically after tests pass. Which one is {biz_name}?"),
        "choices": [
            {"label": "Delivery — a person approves before it goes live",
             "set": {"release": "delivery"}, "next": "slowdown"},
            {"label": "Deployment — it goes live automatically once the tests pass",
             "set": {"release": "deployment"}, "next": "slowdown"},
        ],
    },
    # --- Stage 8: Why are orders slow? --------------------------------------
    {
        "id": "slowdown",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A customer waiting impatiently at a slow shop counter, a wall clock ticking, a small order machine chugging.",
        "text": (
            "Customers start reporting slow ordering. The {order_label}s take "
            "too long, and the complaints all sound the same — but complaints "
            "are not evidence. Something is slow, and you don't know what yet. "
            "What do you do first?"),
        "choices": [
            {"label": "Look at the measurements the system already recorded",
             "set": {"slowdown_first": "telemetry"}, "next": "slowdown_evidence"},
            {"label": "Blame the app right away — it must be the code",
             "set": {"slowdown_first": "blame_app"}, "next": "slowdown_wrong_guess"},
        ],
    },
    {
        "id": "slowdown_wrong_guess",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner reading a huge book of code line by line while a gauge needle climbs into the red behind them.",
        "text": (
            "You open the app code and read it line by line. The code is fine "
            "— it was fine yesterday, and nothing about it changed. You "
            "checked the wrong thing, and while you were reading code, the real "
            "cause kept slowing customers down. A guess is not evidence. "
            "Blaming the app felt certain, and it was wrong."),
        "choices": [
            {"label": "Go back and look at the measurements first",
             "set": {}, "next": "slowdown_evidence"},
        ],
    },
    {
        "id": "slowdown_evidence",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A wall chart with bars showing one tall red bar at the record-keeping step, the owner pointing at it with a ruler.",
        "text": (
            "In the story, the measurements are already there — the system "
            "writes down how long each step takes, every time. You read them, "
            "and they point somewhere specific: the longest wait is at the step "
            "where the {order_label} is recorded — the database write. Not the "
            "app, not the photos, not the customers. The evidence names one "
            "step. Now you name the cause — from the evidence, not from a guess."),
        "choices": [
            {"label": "The database write is the slow step — that's what the measurements show",
             "set": {"slowdown_cause": "database"}, "next": "capstone_tradeoff"},
            {"label": "The customers' connection must be slow",
             "set": {"slowdown_cause": "customer_connection"}, "next": "slowdown_wrong_cause"},
            {"label": "The media files are too big to load",
             "set": {"slowdown_cause": "media"}, "next": "slowdown_wrong_cause"},
        ],
    },
    {
        "id": "slowdown_wrong_cause",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner pointing at a photo print and a loose cable while a gauge clearly points at the record-keeping step instead.",
        "text": (
            "That doesn't match the measurements. The measurements say the "
            "wait is inside your system, at the step where the {order_label} "
            "is recorded — not on the customer's side, and not in the "
            "{media_label}. An answer that ignores the evidence is just a guess "
            "wearing better clothes. Read the measurements again, and name "
            "what they actually show."),
        "choices": [
            {"label": "Name the cause from the evidence",
             "set": {}, "next": "slowdown_evidence"},
        ],
    },
    # --- Capstone + finale ----------------------------------------------------
    {
        "id": "capstone_tradeoff",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. A shop owner presenting a balance scale with coins on one side and a clock on the other, the whole little shop behind them.",
        "variants": [
            {"when": {"priority": "cost"},
             "text": (
                 "Last question, and it's the whole course in one. {owner}, "
                 "defend {biz_name}'s final architecture — the way the app "
                 "runs, where the data lives, who can change what, how changes "
                 "go out. Your priority from the start was keeping costs low, "
                 "so your defence starts there: what did you choose not to pay "
                 "for, and what did you protect instead? A good defence names "
                 "the trade-off honestly: what you gained, and what you gave up "
                 "to get it.")},
            {"when": {"priority": "speed"},
             "text": (
                 "Last question, and it's the whole course in one. {owner}, "
                 "defend {biz_name}'s final architecture — the way the app "
                 "runs, where the data lives, who can change what, how changes "
                 "go out. Your priority from the start was speed — customers "
                 "never wait — so your defence starts there: what did you make "
                 "fast, and what did you give up to keep it fast? A good "
                 "defence names the trade-off honestly: what you gained, and "
                 "what you gave up to get it.")},
            {"when": {"priority": "reliability"},
             "text": (
                 "Last question, and it's the whole course in one. {owner}, "
                 "defend {biz_name}'s final architecture — the way the app "
                 "runs, where the data lives, who can change what, how changes "
                 "go out. Your priority from the start was never losing a single "
                 "{order_label}, so your defence starts there: what did you "
                 "protect first, and what did you give up to protect it? A good "
                 "defence names the trade-off honestly: what you gained, and "
                 "what you gave up to get it.")},
            {"when": {"priority": "privacy"},
             "text": (
                 "Last question, and it's the whole course in one. {owner}, "
                 "defend {biz_name}'s final architecture — the way the app "
                 "runs, where the data lives, who can change what, how changes "
                 "go out. Your priority from the start was keeping customer "
                 "details protected, so your defence starts there: what did you "
                 "keep in one place, and what did you give up to keep it there? "
                 "A good defence names the trade-off honestly: what you gained, "
                 "and what you gave up to get it.")},
        ],
        "text": (
            "Last question, and it's the whole course in one. {owner}, defend "
            "{biz_name}'s final architecture — the way the app runs, where the "
            "data lives, who can change what, how changes go out. A good "
            "defence names the trade-off honestly: what you gained, and what "
            "you gave up to get it."),
        "choices": [
            {"label": "Defend the cheapest build — cost matters most",
             "set": {"capstone_defence": "cost"}, "next": "finale"},
            {"label": "Defend the fastest build — no customer waits",
             "set": {"capstone_defence": "latency"}, "next": "finale"},
            {"label": "Defend the build that never loses an order",
             "set": {"capstone_defence": "reliability"}, "next": "finale"},
            {"label": "Defend the build that keeps customer details private",
             "set": {"capstone_defence": "privacy"}, "next": "finale"},
        ],
    },
    {
        "id": "finale",
        "image_prompt": "8-bit pixel art, chunky pixels, warm limited palette, clean readable composition, side view, no text, no letters, no numbers. The whole small shop at sunset, the owner standing proudly in front, shelves, bucket, ledger, machines and gate all visible in one warm scene.",
        "text": (
            "That's the whole story of {biz_name}. Week by week, you built "
            "it: first you got found, then you gave your {media_label} and "
            "your {order_label} records each the right home, then you chose "
            "how the app runs, followed each {order_label} from its name to the "
            "service that answers it, survived the rush by finding the real "
            "bottleneck, decided who can change what, learned to let a "
            "failing test stop a release — and to tell delivery from "
            "deployment — and finally you read the measurements instead of "
            "guessing, and defended the whole thing as a trade-off. That is "
            "the course idea, and it was true the whole way: course week = "
            "build stage. Each week, one stage; each stage, one real piece of "
            "{biz_name}, built by you, {owner}."),
        "choices": [],
    },
]

BY_ID = {scene["id"]: scene for scene in SCENES}

# --- Stages -------------------------------------------------------------------
# Which scenes belong to which lesson. The mapping is the story script's
# scene index (docs/story-script.md): Stage 1 is the opening arc, Stage 2
# is the storage decision plus the handoff, Stages 3-8 are one arc each,
# and the capstone is the defence plus the finale. Every scene sits in
# exactly one stage. Only Stage 2 has a runnable build lab — the other
# stages are story scenes (their labs are specs in docs/stages/).

STAGE_SCENES = {
    1: ["day_one", "getting_online", "catalog_first", "budget_check"],
    2: ["first_customer", "storage_decision", "storage_mistake",
        "storage_explain", "storage_right", "iam_foreshadow", "handoff"],
    3: ["compute_decision", "compute_bill", "compute_right"],
    4: ["request_journey", "request_wrong_name", "request_hops"],
    5: ["rush", "rush_bottleneck", "rush_more_instances",
        "rush_wrong_guess", "rush_fixed"],
    6: ["iam_decision", "iam_mistake", "iam_right"],
    7: ["release", "release_fail", "release_gate"],
    8: ["slowdown", "slowdown_wrong_guess", "slowdown_evidence",
        "slowdown_wrong_cause"],
    "capstone": ["capstone_tradeoff", "finale"],
}


def stage_of(scene_id):
    """The stage a scene belongs to: 1-8, or "capstone". None when the
    scene id is not in the story at all."""
    for key, ids in STAGE_SCENES.items():
        if scene_id in ids:
            return key
    return None

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCENE_IMAGE_DIR = PROJECT_ROOT / "assets" / "scenes"


def scene_image(scene_id, business_slug=None):
    """Resolve the image for a scene, with the per-business override first.

    Returns (path, source) where source is "business" (the business's own
    picture in ``assets/scenes/<slug>/<scene_id>.png``), "generic" (the
    delivered default in ``assets/scenes/<scene_id>.png``), or (None, None)
    when neither exists and the GUI shows a placeholder.
    """
    if business_slug:
        candidate = SCENE_IMAGE_DIR / business_slug / f"{scene_id}.png"
        if candidate.is_file():
            return candidate, "business"
    candidate = SCENE_IMAGE_DIR / f"{scene_id}.png"
    if candidate.is_file():
        return candidate, "generic"
    return None, None


# --- Engine -------------------------------------------------------------------

def context_for(profile):
    """Placeholder values for scene text, derived from the venture profile."""
    customers = profile.get("sample_customers") or ["a customer"]
    return {
        "biz_name": profile["name"],
        "owner": profile.get("owner", "you"),
        "media_label": profile.get("media_label", "photos"),
        "order_label": profile.get("order_label", "order"),
        "first_customer": customers[0],
        "channel": profile.get("channel", "website"),
        "business_type": profile.get("business_type", "food"),
    }


def _matches(when, profile):
    """True when every profile key in `when` equals the given value(s)."""
    if not when:
        return True
    for key, want in when.items():
        got = profile.get(key)
        if isinstance(want, (list, tuple, set)):
            if got not in want:
                return False
        elif got != want:
            return False
    return True


def scene_text(scene, profile):
    """Pick the first matching variant text, else the scene's base text."""
    for variant in scene.get("variants", []):
        if _matches(variant.get("when"), profile):
            return variant["text"]
    return scene["text"]


def available_choices(scene, profile):
    """Choices whose `when` condition matches (or that have none)."""
    return [c for c in scene.get("choices", [])
            if _matches(c.get("when"), profile)]


def step(profile, scene_id, pick):
    """Advance one scene by a numbered choice (1-based, as shown to the student).

    Applies the choice's ``set`` flags to ``profile["story_flags"]`` and
    returns the next scene id (``None`` at the finale). Raises ValueError
    on a bad pick. This is the one step the CLI loop and the web GUI both
    use — the scene data, the ``when`` filtering, and the flag semantics
    all live here, nowhere else.
    """
    scene = BY_ID[scene_id]
    choices = available_choices(scene, profile)
    if not choices:
        return None
    if not 1 <= pick <= len(choices):
        raise ValueError(f"Choice {pick} is out of range (1–{len(choices)}).")
    chosen = choices[pick - 1]
    profile.setdefault("story_flags", {}).update(chosen.get("set", {}))
    return chosen.get("next")


def run_story(profile, input_fn=input, print_fn=print, answers=None, auto=False,
              business_slug=None):
    """Walk the full arc, opening through capstone. Returns the story flags that were set.

    - Interactive: prompt for a numbered choice at each scene.
    - ``answers``: a list of choice numbers consumed in order.
    - ``auto``: always take the first available choice.
    The story ends at a scene with no choices (the finale).
    """
    flags = dict(profile.get("story_flags", {}))
    profile["story_flags"] = flags
    ctx = context_for(profile)
    answer_iter = iter(answers) if answers is not None else None
    scene_id = "day_one"
    steps = 0
    while scene_id:
        steps += 1
        if steps > 50:  # safety net against a bad "next" loop in scene data
            print_fn("\n[story stopped: too many steps — check the scene data]")
            break
        scene = BY_ID[scene_id]
        print_fn("\n" + scene_text(scene, profile).format(**ctx))
        _img, _src = scene_image(scene_id, business_slug)
        if _img is None:
            print_fn("  [image: no image yet]")
        elif _src == "business":
            print_fn(f"  [image: business assets/scenes/{business_slug}/{scene_id}.png]")
        else:
            print_fn(f"  [image: generic assets/scenes/{scene_id}.png]")
        choices = available_choices(scene, profile)
        if not choices:
            break
        for i, choice in enumerate(choices, 1):
            print_fn(f"  {i}. {choice['label']}")
        if auto:
            pick = 1
            print_fn(f"  > {pick} (auto)")
        elif answer_iter is not None:
            try:
                pick = int(next(answer_iter))
            except StopIteration:
                print_fn("  [no more scripted answers — story paused here]")
                break
            print_fn(f"  > {pick}")
        else:
            raw = input_fn("  Your choice (number): ").strip()
            try:
                pick = int(raw)
            except ValueError:
                print_fn("  That isn't a number — try again.")
                continue
        try:
            scene_id = step(profile, scene_id, pick)
        except ValueError:
            print_fn(f"  {pick} isn't one of the choices — try again.")
            if answer_iter is not None or auto:
                break
            continue
    return profile["story_flags"]

"""Full stage pages: lesson summary, story scenes, and two subtabs.

One stage = one lesson. Each page carries the stage's summary (the
business problem, the build step, the sandbox service, and the honest
lab label — every stage has a runnable lab), the stage's story scenes
in the approved side-by-side format, and two subtabs:

- "Tutor": guided questions with hints, never the answer.
- "It's just jargon": the stage's dominant cloud entities and
  vocabulary, each explained in plain language.

Stdlib only. This module renders body HTML; the route wiring lives
elsewhere (web.py) and supplies ``key``, ``profile`` and ``slug``.
"""

import html

from . import stages as stages_catalog
from . import story

# ---------------------------------------------------------------------------
# Entities: the dominant cloud entities + vocabulary per stage, taken from
# the lesson packs in docs/stages/. Each entry is:
#   name  — the entity, as the lesson names it
#   plain — one plain-language sentence on what it is (no new jargon)
#   jargon — the term itself
#   why   — why it matters, in plain language
# ---------------------------------------------------------------------------

ENTITIES = {
    1: [
        {"name": "client",
         "plain": "The customer asking — usually their phone or computer, "
                  "asking your app for something.",
         "jargon": "client",
         "why": "Every order starts with someone asking; knowing who asks "
                "tells you what has to answer."},
        {"name": "server",
         "plain": "The app that answers when a customer asks.",
         "jargon": "server",
         "why": "If the app that answers is down, no customer can order, "
                "however good the shop is."},
        {"name": "cloud",
         "plain": "Computers that belong to someone else, rented by the "
                  "hour, that your app can run on.",
         "jargon": "cloud",
         "why": "You do not have to buy and look after your own machines — "
                "but you do have to know what you are renting."},
        {"name": "domain",
         "plain": "The name customers type or tap to find your business on "
                  "the internet.",
         "jargon": "domain",
         "why": "A name customers can remember is how they find you again."},
        {"name": "hosting",
         "plain": "Keeping your app on a computer that stays on so customers "
                  "can reach it any time.",
         "jargon": "hosting",
         "why": "An app that is switched off when a customer asks might as "
                "well not exist."},
        {"name": "static site",
         "plain": "A simple page that shows the same thing to everyone and "
                  "never changes by itself.",
         "jargon": "static site",
         "why": "It is the cheapest, simplest way to be found — and enough "
                "for a page that only shows information."},
    ],
    2: [
        {"name": "bucket / object storage",
         "plain": "A box that holds whole files — a photo, a video, a "
                  "document — exactly as they are.",
         "jargon": "bucket / object storage",
         "why": "Photos and files are whole things; a box that keeps them "
                "whole is the right home for them."},
        {"name": "database",
         "plain": "A set of tidy tables where each row is one record you can "
                  "find, sort, and change.",
         "jargon": "database",
         "why": "Orders have to be found by customer and by time; a table "
                "you can search is the only home that lets you do that."},
        {"name": "record",
         "plain": "One row in the table — one order, one customer, one "
                  "booking, with its details.",
         "jargon": "record",
         "why": "Everything you need to answer 'what did this customer "
                "order?' lives in one record."},
    ],
    3: [
        {"name": "virtual machine",
         "plain": "A whole computer you rent and leave switched on, even "
                  "when nobody is using it.",
         "jargon": "virtual machine",
         "why": "It is always ready, which is fast — but you pay for every "
                "hour, even the quiet ones."},
        {"name": "container",
         "plain": "Your app packed into a box with everything it needs, so "
                  "the same box runs anywhere.",
         "jargon": "container",
         "why": "The box moves from machine to machine without breaking, so "
                "you are not tied to one computer."},
        {"name": "serverless / function",
         "plain": "Your app's code runs only when a customer asks, and you "
                  "pay only for those moments.",
         "jargon": "serverless / function",
         "why": "When orders come in bursts, paying only when code runs can "
                "cost far less than a machine that never sleeps."},
        {"name": "timeout",
         "plain": "A time limit: if a piece of work takes longer than this, "
                  "it is stopped.",
         "jargon": "timeout",
         "why": "A runaway job must not run forever and cost you money — "
                "the limit stops it."},
    ],
    4: [
        {"name": "name",
         "plain": "What you call a service — the word you remember and type.",
         "jargon": "name",
         "why": "You ask for things by name; a wrong name means the order "
                "goes nowhere."},
        {"name": "address",
         "plain": "Where a service actually lives — the place the name has "
                  "to turn into.",
         "jargon": "address",
         "why": "A name is not a place; until the name turns into an "
                "address, nothing can travel to it."},
        {"name": "request",
         "plain": "A message in a set shape, asking a service to do something.",
         "jargon": "request",
         "why": "Services only understand messages in the shape they expect "
                "— a sloppy message gets no answer."},
        {"name": "service",
         "plain": "One small app that does one job and answers when asked.",
         "jargon": "service",
         "why": "Splitting the work into small services means one broken "
                "piece does not take the whole shop down."},
        {"name": "hop",
         "plain": "One step of a message's journey from the customer to the "
                  "service.",
         "jargon": "hop",
         "why": "When an order goes missing, the hops tell you exactly "
                "where it stopped."},
        {"name": "log",
         "plain": "The written record of every hop, with when it happened.",
         "jargon": "log",
         "why": "You cannot fix what you cannot see — the record is how you "
                "find where a journey stopped."},
        {"name": "DNS",
         "plain": "The list that turns a name into an address, like a phone "
                  "book for services.",
         "jargon": "DNS",
         "why": "Without it, every customer would have to remember addresses "
                "instead of names."},
        {"name": "VPC",
         "plain": "A fenced-off private area where only your own services "
                  "live and talk to each other.",
         "jargon": "VPC",
         "why": "Keeping your services inside a private fence means "
                "strangers on the outside cannot reach them directly."},
    ],
    5: [
        {"name": "instance",
         "plain": "One running copy of your app.",
         "jargon": "instance",
         "why": "More copies share the work — but only until the slow part "
                "is somewhere else."},
        {"name": "distributor / load balancer",
         "plain": "The piece that spreads incoming orders evenly across the "
                  "copies of your app.",
         "jargon": "distributor / load balancer",
         "why": "Without it, one copy would drown while the others sit idle."},
        {"name": "bottleneck",
         "plain": "The one slow part that everything has to pass through, so "
                  "it sets the speed for all of it.",
         "jargon": "bottleneck",
         "why": "Adding more of the fast part never helps once the slow part "
                "is the limit — you have to fix the slow part itself."},
        {"name": "latency",
         "plain": "How long an order waits before it gets an answer.",
         "jargon": "latency",
         "why": "Waiting is what the customer feels — it is the number that "
                "tells you whether the rush is really handled."},
    ],
    6: [
        {"name": "role",
         "plain": "A job someone does — owner, driver, menu writer — each "
                  "with its own set of things it may do.",
         "jargon": "role",
         "why": "People do different jobs, so they need different keys; one "
                "key for everyone is no system at all."},
        {"name": "permission",
         "plain": "One single thing a role is allowed to do — read the "
                  "orders, change a price, nothing more.",
         "jargon": "permission",
         "why": "Small, single permissions mean a mistake can only reach as "
                "far as that one permission allows."},
        {"name": "policy",
         "plain": "The whole written list of roles and what each one may do, "
                  "which the system enforces.",
         "jargon": "policy",
         "why": "A list the system enforces stops a wrong click; a promise "
                "never does."},
        {"name": "allow / deny",
         "plain": "The system's two answers when someone tries something: "
                  "yes, you may — or no, you may not.",
         "jargon": "allow / deny",
         "why": "Every attempt gets a clear answer, and a 'no' should be "
                "polite, not a crash."},
        {"name": "IAM",
         "plain": "The short name for the whole system of roles, permissions, "
                  "and the list that enforces them.",
         "jargon": "IAM",
         "why": "It is the name for the idea that who can change what is "
                "decided on purpose, not by accident."},
    ],
    7: [
        {"name": "build",
         "plain": "Turning a change into something that can actually run.",
         "jargon": "build",
         "why": "A change that cannot be built cannot be tested, and cannot "
                "go live."},
        {"name": "test",
         "plain": "A check that asks: does this change actually work?",
         "jargon": "test",
         "why": "A failing check is the system telling you the change is "
                "broken before customers ever see it."},
        {"name": "approval gate",
         "plain": "A person who looks at a change and says yes before it "
                  "goes live.",
         "jargon": "approval gate",
         "why": "Some changes are too important to send out without a human "
                "saying yes."},
        {"name": "deploy",
         "plain": "Putting a change where customers can reach it.",
         "jargon": "deploy",
         "why": "Until a change is put live, customers never see it — and "
                "once it is live, mistakes are public."},
        {"name": "delivery",
         "plain": "A change that is ready to go, waiting at the gate for a "
                  "person to approve it.",
         "jargon": "delivery",
         "why": "Delivery means a human still says yes — it is the safe "
                "choice when a mistake would be costly."},
        {"name": "deployment",
         "plain": "A change that goes live on its own once the checks pass, "
                  "with no person in the way.",
         "jargon": "deployment",
         "why": "It is fast and steady, but only safe when the checks are "
                "strong enough to trust."},
        {"name": "rollback",
         "plain": "Putting the old version back when a new change turns out "
                  "to be broken.",
         "jargon": "rollback",
         "why": "The way back is what makes trying a change safe — without "
                "it, every mistake stays live."},
        {"name": "CI/CD",
         "plain": "The habit of checking every change automatically and "
                  "sending it out in small, safe steps.",
         "jargon": "CI/CD",
         "why": "Small checked steps mean a mistake is found early, while "
                "it is still small."},
        {"name": "pipeline",
         "plain": "The set of steps a change travels through: change, check, "
                  "approve, go live, verify.",
         "jargon": "pipeline",
         "why": "When every change takes the same path, nothing skips the "
                "checks by accident."},
    ],
    8: [
        {"name": "observation",
         "plain": "Something you measured, with a number and a time — what "
                  "the system actually did.",
         "jargon": "observation",
         "why": "A measurement is a fact; everything else is a guess until "
                "you have one."},
        {"name": "conclusion",
         "plain": "What you think a measurement means — which always needs "
                  "more than one measurement.",
         "jargon": "conclusion",
         "why": "One number never names a cause; a conclusion drawn too "
                "early blames the wrong thing."},
        {"name": "evidence",
         "plain": "The extra measurements that would settle whether your "
                  "idea is right.",
         "jargon": "evidence",
         "why": "Naming what you still need to check is what turns a guess "
                "into an investigation."},
        {"name": "metric",
         "plain": "One number the system reports, like how long orders wait.",
         "jargon": "metric",
         "why": "A single number is easy to watch — but it is only one piece "
                "of the picture."},
        {"name": "telemetry",
         "plain": "The system's own written record of what it did, gathered "
                  "while it runs.",
         "jargon": "telemetry",
         "why": "The record is already there when trouble starts — you do "
                "not have to guess what happened."},
        {"name": "monitoring",
         "plain": "Watching the numbers the system writes down, all the "
                  "time, so trouble is noticed early.",
         "jargon": "monitoring",
         "why": "A slowdown caught early is a small fix; one found by angry "
                "customers is already a big problem."},
        {"name": "logs",
         "plain": "The written record of what happened, step by step, in "
                  "order.",
         "jargon": "logs",
         "why": "When something goes wrong, the record is the only honest "
                "witness to what actually happened."},
    ],
    "capstone": [
        {"name": "trade-off",
         "plain": "Giving up one good thing to get another — every real "
                  "choice costs something.",
         "jargon": "trade-off",
         "why": "A defence that hides what was given up is not honest; "
                "naming the cost is what makes a choice believable."},
        {"name": "defence",
         "plain": "Explaining your choices out loud, with the reasons and "
                  "the evidence behind them.",
         "jargon": "defence",
         "why": "If you cannot explain a choice, you do not own it yet."},
        {"name": "evidence",
         "plain": "The measurements, results, and records that back up what "
                  "you claim.",
         "jargon": "evidence",
         "why": "A claim without evidence is an opinion; the rubrics and "
                "records are what make it a defence."},
        {"name": "weakest point",
         "plain": "The part of your system most likely to break first — "
                  "named honestly, with a fix in mind.",
         "jargon": "weakest point",
         "why": "Every system has one; naming it yourself is stronger than "
                "waiting for someone else to find it."},
    ],
}

# ---------------------------------------------------------------------------
# Tutor: guided questions + hints per stage, in the existing tutor style —
# hints and questions, NEVER the answer.
# ---------------------------------------------------------------------------

TUTOR = {
    1: [
        {"q": "A customer asks for something and your app answers. Who is "
              "asking, and who is answering — and why must they be two "
              "separate things?",
         "hint": "Think about what happens if the customer's phone and your "
                 "app were the same thing — who could order while you are "
                 "asleep?"},
        {"q": "Your business needs a name customers can find. What is the "
              "difference between the name and the place the app actually "
              "lives?",
         "hint": "A shop has a name on its sign and a street address too — "
                "which one do customers remember, and which one does a "
                "letter need?"},
        {"q": "Why is a simple page that never changes sometimes the right "
              "first step — and when would it stop being enough?",
         "hint": "Ask what the page has to do: show information, or take "
                "orders that change all day?"},
    ],
    2: [
        {"q": "You have photos and order records. What is different about "
              "the two — what can you do with one that you cannot do with "
              "the other?",
         "hint": "Try to find 'all orders from Tuesday' in a pile of photos, "
                "and 'show me this photo whole' in a list of rows."},
        {"q": "A customer asks what they ordered last week. Where would you "
              "look — and what would happen if everything were in one place?",
         "hint": "Think about searching: which home lets you search by "
                "customer and by time, and which one only hands you whole "
                "files?"},
        {"q": "If a photo ends up in the order records and an order ends up "
              "with the photos, what breaks first?",
         "hint": "Ask what each home is good at — and what happens when you "
                "ask it to do the other one's job."},
    ],
    3: [
        {"q": "Three ways to run the app: a machine that never sleeps, code "
              "that runs only when asked, a box that moves. What does each "
              "one cost you when nobody is ordering?",
         "hint": "Picture the quiet hours — midnight, no customers. Which "
                "way is still charging you, and which way is quiet too?"},
        {"q": "Your orders come in bursts — quiet mornings, slammed "
              "afternoons. Which way of running the app fits a burst, and "
              "what would you give up for it?",
         "hint": "Think about waiting: what does a customer feel when the "
                "app has to wake up, and what does your wallet feel when it "
                "never sleeps?"},
        {"q": "A job runs away and never finishes. What should stop it — "
              "and why must there be a limit at all?",
         "hint": "Ask who pays for a job that runs forever, and what else "
                "stops getting done while it runs."},
    ],
    4: [
        {"q": "An order has to travel from the customer to the right "
              "service. What does it need first — before it can move at all?",
         "hint": "A letter needs a name on it before anything else. What "
                "happens if the name is wrong?"},
        {"q": "The order went missing. You have a record of every step it "
              "took. How do you use that record to find where it stopped?",
         "hint": "Read the steps in order and find the first one that never "
                "happened — that is where the journey stopped."},
        {"q": "A request arrives at a name nobody knows. Should the system "
              "guess where it belongs, or fail in the open — and why?",
         "hint": "Think about what guessing could do: where might an order "
                "land if the system guesses wrong?"},
    ],
    5: [
        {"q": "Orders arrive faster than one copy of the app can handle. You "
              "add more copies and it helps — then it stops helping. Why?",
         "hint": "Ask what every order still has to pass through, no matter "
                "how many copies of the app there are."},
        {"q": "How would you tell the difference between 'the app is slow' "
              "and 'one shared part is slow'?",
         "hint": "Watch what happens as you add copies: if adding copies "
                "stops helping, the slow part is not the app."},
        {"q": "Someone suggests adding even more copies. What question "
              "should you ask before you agree?",
         "hint": "Ask what the new copies would still have to wait for — if "
                "the answer is one shared place, more copies will not help."},
    ],
    6: [
        {"q": "Everyone on the team can touch everything, including prices "
              "and customer details. What could go wrong — even if nobody "
              "means any harm?",
         "hint": "Think about a wrong click, not a bad person: what is one "
                "click away from everyone?"},
        {"q": "The driver needs to see orders but must not change the menu. "
              "How do you write that down so the system enforces it, not "
              "just a promise?",
         "hint": "A promise lives in people's heads; a list the system "
                "checks lives in the system. Which one stops a wrong click?"},
        {"q": "Someone tries something they are not allowed to do. What "
              "should the system do — and what should it write down?",
         "hint": "A polite 'no' is better than a crash — and what would you "
                "want to know later about who tried?"},
    ],
    7: [
        {"q": "A change is ready but its check fails. The customers are "
              "waiting. What do you do — and what does shipping it anyway "
              "cost you?",
         "hint": "Ask what happens after a broken change goes live, and who "
                "is watching while you fix it."},
        {"q": "Two changes are ready: one waits for a person to say yes, "
              "the other goes live on its own after the checks pass. What is "
              "the real difference between them?",
         "hint": "Ask who is in the way in each case — and which one you "
                "would trust for a change that touches money."},
        {"q": "A bad change went live and customers can see it. What is the "
              "fastest safe way back — and why must that way exist before "
              "you ever ship?",
         "hint": "Think about the old version: where is it, and how quickly "
                "can it come back?"},
    ],
    8: [
        {"q": "Customers say ordering is slow. What is the difference "
              "between what they report and what you have actually measured?",
         "hint": "A complaint tells you something feels wrong; a measurement "
                "tells you where, and how much. Which one names a cause?"},
        {"q": "One number looks bad. Why is one number never enough to name "
              "the cause?",
         "hint": "Ask what else could make that same number look bad — and "
                "what second measurement would rule each idea out."},
        {"q": "The measurements point at one slow step. What do you still "
              "need before you say 'that is the cause'?",
         "hint": "List what would prove it — and what would prove you wrong. "
                "A cause you cannot test is still a guess."},
    ],
    "capstone": [
        {"q": "Defend your whole system in one minute. What did you choose "
              "at each stage — and what did you give up to get that?",
         "hint": "For each stage, name the gain and the cost side by side. "
                "A choice with no cost is not a real choice."},
        {"q": "Tell the story of one wrong turn — the bill shock, the wrong "
              "name, the price changed by accident. What did the mistake "
              "teach you?",
         "hint": "The lesson is not what happened; it is what you would do "
                "differently next time, and why."},
        {"q": "Name your system's weakest point out loud. What would fix "
              "it — and why haven't you fixed it yet?",
         "hint": "Every system has a weakest part. Hiding it is weaker than "
                "naming it — and a fix you can name is a plan, not a wish."},
    ],
}

# ---------------------------------------------------------------------------
# Defaults and key parsing
# ---------------------------------------------------------------------------

DEFAULT_PROFILE = {
    "name": "LunchRush",
    "owner": "Jordan",
    "media_label": "photos",
    "order_label": "order",
    "first_customer": "Jordan",
    "channel": "website",
    "business_type": "food",
}

CAPSTONE_TITLE = "Defend the Architecture"

# The capstone has no entry in stages.py, so its summary lives here.
CAPSTONE_SUMMARY = {
    "business_problem": "Defend the whole architecture built across the "
                        "eight stages.",
    "build_step": "Write and speak a short defence of the architecture: "
                  "the choice at each stage and what was given up for it, "
                  "one wrong turn retold as a lesson, and the system's "
                  "weakest point named honestly, with what would fix it.",
    "sandbox_service": "none — the capstone is a defence, not a build",
    "lab_label": "No lab — the defence is the proof",
}

ALL_KEYS = [1, 2, 3, 4, 5, 6, 7, 8, "capstone"]


# What runs here, per stage — the same label text as the matching lab
# module's LABEL (lunchrush/labs/stageN_*.py); keep the two in sync.
# The capstone is a defence, not a build, so it gets its own line.
STAGE_LABELS = {
    1: ("Local implementation — this lab runs entirely on this computer. "
        "The cloud is named, not created, and the cloud-account fault "
        "only flips a pretend flag."),
    2: ("Local implementation — the bucket is a folder on this computer, "
        "the database is a local SQLite file, and permissions come from "
        "a local JSON file. None of them is a cloud service; only the "
        "costs are simulated."),
    3: ("Mixed — the timings are real measurements of real work on this "
        "computer, but the machines, containers, functions, cold starts, "
        "and costs are simulated."),
    4: ("Cloud-service simulation — no real network is used. Names, "
        "addresses, and hops are lookups and timed pauses in a local "
        "file; only the latencies are real measurements."),
    5: ("Mixed — the timings and database writes are real measurements "
        "on this computer, but the distributor and the three copies are "
        "simulated: the work runs one copy after another, not in parallel."),
    6: ("Cloud-service simulation — permissions live in a local JSON "
        "file, not a cloud identity service. The attempts never touch a "
        "real bucket or database; they only look up the table."),
    7: ("Cloud-service simulation — the pipeline is a local record, not "
        "a real build. No code is compiled, no test runs, nothing "
        "deploys; 'live' is a word in a local file."),
    8: ("Local implementation — the telemetry is real measured timing "
        "from this computer's own log. But the 'slowdown' is staged: the "
        "log only holds this lab's own small chores, not real customer "
        "traffic."),
    "capstone": ("nothing — the capstone is a defence, not a build. "
                 "No cloud service is involved."),
}

# Short category name per stage, for the stage cards on /stages.
STAGE_CATEGORIES = {
    1: "Local implementation",
    2: "Local implementation",
    3: "Mixed",
    4: "Cloud-service simulation",
    5: "Mixed",
    6: "Cloud-service simulation",
    7: "Cloud-service simulation",
    8: "Local implementation",
    "capstone": "Defence, not a build",
}


def stage_key_from(value):
    """Parse "1".."8" / "capstone" to a stage key, or None.

    Accepts ints 1-8 as well as their strings, and "capstone" in any
    case; anything else is None."""
    if isinstance(value, int) and not isinstance(value, bool):
        return value if 1 <= value <= 8 else None
    if isinstance(value, str):
        cleaned = value.strip().lower()
        if cleaned == "capstone":
            return "capstone"
        if cleaned.isdigit():
            number = int(cleaned)
            return number if 1 <= number <= 8 else None
    return None


def _esc(value):
    return html.escape(str(value))


def _stage_title(key):
    if key == "capstone":
        return "Capstone — " + CAPSTONE_TITLE
    stage = stages_catalog.describe(key)
    return f"Stage {stage['number']} — {stage['title']}"


def _summary(key):
    """(business_problem, build_step, sandbox_service, lab_label)."""
    if key == "capstone":
        s = CAPSTONE_SUMMARY
        return (s["business_problem"], s["build_step"],
                s["sandbox_service"], s["lab_label"])
    stage = stages_catalog.describe(key)
    return (stage["business_problem"], stage["build_step"],
            stage["sandbox_service"], stage["lab_label"])


def _resolve_profile(profile):
    """Merge a venture profile over the default so scene text always
    renders, even when the profile is None or missing keys."""
    merged = dict(DEFAULT_PROFILE)
    if profile:
        merged.update({k: v for k, v in profile.items() if v is not None})
    return merged


def _tutor_html(key):
    parts = ["<h2>Tutor</h2>",
             "<p class='muted'>Questions to think through — the tutor "
             "asks and hints, it never gives the answer.</p>",
             "<ol>"]
    for item in TUTOR[key]:
        parts.append(
            f"<li><p><strong>{_esc(item['q'])}</strong></p>"
            f"<p class='muted'>Hint: {_esc(item['hint'])}</p></li>")
    parts.append("</ol>")
    return "\n".join(parts)


def _jargon_html(key):
    parts = ["<h2>It's just jargon</h2>",
             "<p class='muted'>The words this stage uses — what each one "
             "means in plain language, and why it matters.</p>",
             "<table><thead><tr><th>Word</th><th>What it is</th>"
             "<th>The term</th><th>Why it matters</th></tr></thead><tbody>"]
    for entity in ENTITIES[key]:
        parts.append(
            "<tr>"
            f"<td><strong>{_esc(entity['name'])}</strong></td>"
            f"<td>{_esc(entity['plain'])}</td>"
            f"<td>{_esc(entity['jargon'])}</td>"
            f"<td>{_esc(entity['why'])}</td>"
            "</tr>")
    parts.append("</tbody></table>")
    return "\n".join(parts)


def _scene_html(scene_id, profile):
    """One scene in the approved side-by-side format: image left
    (380px, via /images/<scene_id>.png), narrative right."""
    scene = story.BY_ID[scene_id]
    ctx = story.context_for(profile)
    text = story.scene_text(scene, profile).format(**ctx)
    pretty = scene_id.replace("_", " ").title()
    return (
        "<div class='scene-block'>"
        f"<img class='scene-img' src='/images/{_esc(scene_id)}.png' "
        f"alt='{_esc(pretty)}'>"
        f"<div class='scene-text'><p>{_esc(text)}</p></div>"
        "</div>")


def stage_page_html(key, profile, slug):
    """Full body HTML for one stage page (key 1-8 or "capstone").

    ``profile`` is the venture profile, or None for the default
    LunchRush profile. ``slug`` is the subtab: "tutor" (default) or
    "jargon". Returns body HTML only — the surrounding page shell is
    the caller's (web.py PAGE template)."""
    key = stage_key_from(key)
    if key is None:
        return "<p class='error'>Unknown stage.</p>"
    sub = "jargon" if slug == "jargon" else "tutor"
    profile = _resolve_profile(profile)

    problem, build_step, sandbox_service, lab_label = _summary(key)
    key_str = str(key)

    parts = [f"<h1>{_esc(_stage_title(key))}</h1>",
             "<div class='card'>",
             f"<p><strong>The problem:</strong> {_esc(problem)}</p>",
             f"<p><strong>Build step:</strong> {_esc(build_step)}</p>",
             f"<p><strong>Sandbox service:</strong> "
             f"{_esc(sandbox_service)}</p>",
             f"<p><strong>Lab:</strong> {_esc(lab_label)}</p>",
             f"<p><strong>What runs here:</strong> "
             f"{_esc(STAGE_LABELS[key])}</p>"]
    if key == 2:
        parts.append("<p><a href='/lab'>Open the lab (Stage 2)</a></p>")
    parts.append("</div>")

    # Subtabs: plain links; both are always links, the active one is bold.
    def _tab(name, label):
        link = f"<a href='?sub={name}'>{_esc(label)}</a>"
        return f"<strong>{link}</strong>" if sub == name else link

    parts.append("<p>" + _tab("tutor", "Tutor") + " · "
                 + _tab("jargon", "It's just jargon") + "</p>")
    parts.append(_tutor_html(key) if sub == "tutor"
                 else _jargon_html(key))

    parts.append("<h2>The story</h2>")
    for scene_id in story.STAGE_SCENES[key]:
        parts.append(_scene_html(scene_id, profile))

    parts.append(
        f"<p class='muted'><a href='/stages?start={_esc(key_str)}'>"
        f"Play this stage in the story</a> · "
        f"<a href='/stages'>Back to all stages</a></p>")
    return "\n".join(parts)

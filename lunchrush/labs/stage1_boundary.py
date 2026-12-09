"""Boundary lab: draw the line around the business, in state.

Before anything is built, the student draws the line around their
business: who asks, who answers, and where the cloud would sit.

- The client is the customer asking — the customer's phone, browser,
  or device. It asks for something.
- The server is the app that answers — the ordering app. It answers.
- The cloud is someone else's computers. It is NAMED here — a place
  written down — and never created. This course builds local first.

The boundary is recorded in two places: this lab's own state file
(``<state dir>/labs/lab1.json``) and the sandbox metadata under the
key ``"boundary"``, so ``status`` can read it back.

Lab state:

    {"steps_done": [...],
     "boundary": {"client", "server", "cloud", "cloud_created"} | None,
     "last_boundary": {...} | None,   # the last good boundary, for repair
     "fault": fault_id | None}

Steps: (1) check the venture profile exists, (2) record the boundary
with one command, (3) read it back. The rubric checks behaviour, not
existence: the project directory, the venture profile, a recorded
boundary that names a client and a server the right way round, a named
cloud place, and no cloud account created.
"""

import json

from .. import venture

NUMBER = 1
SLUG = "boundary"
TITLE = "Boundary"

EASE_IN = (
    "Before you build anything, draw the line around your business: who asks, "
    "who answers, and where the cloud would sit. The customer asks — that is "
    "the client. Your app answers — that is the server. The cloud is someone "
    "else's computers: name the place, but do not use it yet. In this lab you "
    "write that line down in state, so every build after this one knows what "
    "is inside the business and what is outside it."
)

# What runs here: local implementation. The cloud is named, not created.
LABEL = ("Local implementation — this lab runs entirely on this computer. "
         "The cloud is named, not created, and the cloud-account fault "
         "only flips a pretend flag.")

# Per-step labels: none — no step in this lab needs one.
STEP_LABELS = {}

STEPS = [
    {"id": "venture",
     "title": "Check the venture",
     "image": "day_one",
     "image_alt": "The shop on its first morning — the business itself",
     "blurb": "Your business profile has to exist first — the boundary describes it.",
     "button": "Check the venture"},
    {"id": "record",
     "title": "Record the boundary",
     "image": "getting_online",
     "image_alt": "A customer outside, the owner inside — the line between who asks and who answers",
     "blurb": "Name the client, the server, and where the cloud would sit — named, never created.",
     "button": "Record the boundary"},
    {"id": "read-back",
     "title": "Read it back",
     "image": "catalog_first",
     "image_alt": "The written record — the catalog board — read back",
     "blurb": "Read the boundary back from state and check it says what you meant.",
     "button": "Show the boundary"},
]

FAULTS = {
    "boundary-missing": {
        "label": "Boundary missing",
        "blurb": "No boundary recorded — the rubric cannot find a client or a server.",
    },
    "boundary-backwards": {
        "label": "Boundary backwards",
        "blurb": "The client and the server are swapped — the app is asking and the customer is answering.",
    },
    "cloud-created": {
        "label": "Cloud created",
        "blurb": "A pretend cloud account was made — the cloud was meant to be named, not used.",
    },
}

# Words that mark the customer side (the thing that asks) and the app
# side (the thing that answers). Used only to catch a swapped boundary:
# the check fails when the client sounds like the app AND the server
# sounds like the customer. Ambiguous wording passes — the rubric does
# not punish a student for describing their own business in their own
# words.
_CUSTOMER_WORDS = ("phone", "customer", "browser", "device", "laptop",
                   "user", "buyer", "shopper", "tablet")
_APP_WORDS = ("app", "server", "ordering", "api", "website", "backend")


def _lab_path(state):
    return state.root / "labs" / "lab1.json"


def _default_state():
    return {"steps_done": [], "boundary": None, "last_boundary": None,
            "fault": None}


def load_lab_state(state):
    path = _lab_path(state)
    if not path.exists():
        return _default_state()
    try:
        data = json.loads(path.read_text())
    except (ValueError, OSError):
        return _default_state()
    merged = _default_state()
    merged.update(data)
    return merged


def save_lab_state(state, data):
    _lab_path(state).parent.mkdir(parents=True, exist_ok=True)
    _lab_path(state).write_text(json.dumps(data, indent=2))


def _load_meta_boundary(state):
    return state.load_meta().get("boundary")


def get_boundary(state):
    """The recorded boundary, from the lab state (the metadata copy
    agrees with it). None when nothing is recorded."""
    return load_lab_state(state).get("boundary")


def format_boundary(boundary):
    """The boundary as plain lines, for reading back."""
    if not boundary:
        return "No boundary recorded yet."
    lines = [
        f"  client: {boundary['client']}  (asks)",
        f"  server: {boundary['server']}  (answers)",
        f"  cloud:  {boundary['cloud']}  (named, not created)",
    ]
    if boundary.get("cloud_created"):
        lines.append("  WARNING: a cloud account was created — the cloud "
                     "was meant to be named, not used.")
    return "\n".join(lines)


def record_boundary(state, client, server, cloud):
    """Record the boundary in the lab state AND in the sandbox metadata
    (key ``"boundary"``). The cloud is named, never created. Returns a
    message for the student."""
    client = (client or "").strip()
    server = (server or "").strip()
    cloud = (cloud or "").strip()
    if not client:
        raise ValueError("The client is missing — say who asks (for example: customer phone).")
    if not server:
        raise ValueError("The server is missing — say what answers (for example: ordering app).")
    if not cloud:
        raise ValueError("The cloud place is missing — name where the cloud would sit (for example: cloud, not used yet).")
    boundary = {"client": client, "server": server, "cloud": cloud,
                "cloud_created": False}
    data = load_lab_state(state)
    data["boundary"] = boundary
    data["last_boundary"] = boundary
    if "record" not in data["steps_done"]:
        data["steps_done"].append("record")
    save_lab_state(state, data)
    meta = state.load_meta()
    meta["boundary"] = boundary
    state.save_meta(meta)
    return ("Boundary recorded:\n" + format_boundary(boundary)
            + "\nThe cloud is named, not created — nothing was set up "
              "outside this sandbox.")


def _check_names_client_and_server(boundary):
    """The boundary names a client and a server, the right way round."""
    client = (boundary.get("client") or "").strip()
    server = (boundary.get("server") or "").strip()
    if not client or not server:
        return False, "client or server is blank"
    if client.lower() == server.lower():
        return False, "client and server are the same thing — they must be different"
    client_side = client.lower()
    server_side = server.lower()
    client_sounds_like_app = any(w in client_side for w in _APP_WORDS)
    server_sounds_like_customer = any(w in server_side for w in _CUSTOMER_WORDS)
    if client_sounds_like_app and server_sounds_like_customer:
        return False, (f"the client ({client!r}) sounds like the app and the "
                       f"server ({server!r}) sounds like the customer — "
                       "they look swapped: who asks, and who answers?")
    return True, f"client={client!r}, server={server!r}"


def rubric(state):
    """Run the six checks. Returns (passed, total, results) with results
    as (name, ok, detail). Returns (0, 0, []) when the lab has not been
    started yet (no venture profile — the lab's first step)."""
    if venture.load(state) is None:
        return 0, 0, []
    results = []

    def check(name, passed, detail):
        results.append((name, bool(passed), detail))

    check("project-directory-exists", True,
          f"project directory exists: {state.root}")

    profile = venture.load(state)
    check("venture-profile-saved", profile is not None,
          f"venture profile: {profile['name']}" if profile
          else "no venture profile saved yet — run the venture first")

    boundary = get_boundary(state)
    meta_boundary = _load_meta_boundary(state)
    recorded = boundary is not None and meta_boundary == boundary
    check("boundary-recorded", recorded,
          "boundary recorded in state" if recorded
          else "no boundary recorded yet")

    if boundary:
        ok, detail = _check_names_client_and_server(boundary)
        check("boundary-names-client-and-server", ok, detail)
        cloud = (boundary.get("cloud") or "").strip()
        check("boundary-names-cloud-place", bool(cloud),
              f"cloud would sit: {cloud!r}" if cloud
              else "the boundary does not say where the cloud would sit")
        check("no-cloud-account-created", not boundary.get("cloud_created"),
              "no cloud account created — the cloud is named, not used"
              if not boundary.get("cloud_created")
              else "a cloud account was created — the cloud was meant to be named, not used")
    else:
        check("boundary-names-client-and-server", False,
              "no boundary recorded, so no client or server to check")
        check("boundary-names-cloud-place", False,
              "no boundary recorded, so no cloud place named")
        check("no-cloud-account-created", True,
              "no cloud account created")

    passed = sum(1 for _, ok, _ in results if ok)
    return passed, len(results), results


def status(state):
    """{"ready", "steps_done", "fault", "rubric"} for the lab page."""
    data = load_lab_state(state)
    ready = venture.load(state) is not None
    passed, total, results = rubric(state) if ready else (0, 0, [])
    return {"ready": ready, "steps_done": list(data["steps_done"]),
            "fault": data.get("fault"),
            "rubric": (passed, total, results)}


def do_step(state, step_id, text=None):
    """Do one lab step. Returns a message for the student.

    ``text`` is only used by ``record``: a dict with client/server/cloud
    records the boundary in one go; without it, the step records the
    boundary already in state, or explains how to record it.
    """
    data = load_lab_state(state)
    if step_id == "venture":
        profile = venture.load(state)
        if not profile:
            return ("No venture built yet. Run the venture first — "
                    "python -m lunchrush venture — then come back here.")
        if "venture" not in data["steps_done"]:
            data["steps_done"].append("venture")
            save_lab_state(state, data)
        return (f"Venture found: {profile['name']} (owner "
                f"{profile['owner']}). The boundary will describe this business.")
    if step_id == "record":
        if isinstance(text, dict):
            return record_boundary(state, text.get("client"),
                                   text.get("server"), text.get("cloud"))
        if get_boundary(state):
            if "record" not in data["steps_done"]:
                data["steps_done"].append("record")
                save_lab_state(state, data)
            return ("Boundary already recorded:\n"
                    + format_boundary(get_boundary(state)))
        return ("No boundary recorded yet. Record it with one command:\n"
                "  python -m lunchrush boundary --client \"customer phone\" "
                "--server \"ordering app\" --cloud \"cloud, not used yet\"")
    if step_id == "read-back":
        boundary = get_boundary(state)
        if not boundary:
            return "Nothing to read back yet — record the boundary first."
        if "read-back" not in data["steps_done"]:
            data["steps_done"].append("read-back")
            save_lab_state(state, data)
        return "Boundary, read back from state:\n" + format_boundary(boundary)
    raise ValueError(f"Unknown step {step_id!r} — steps are: "
                     f"{', '.join(s['id'] for s in STEPS)}.")


def inject_fault(state, fault_id):
    """Break the boundary on purpose, for the tutor / fix cycle."""
    if fault_id not in FAULTS:
        raise ValueError(f"Unknown fault {fault_id!r} — faults are: "
                         f"{', '.join(FAULTS)}.")
    data = load_lab_state(state)
    if data.get("fault"):
        return f"A fault is already active: {data['fault']}. Fix it first."
    boundary = data.get("boundary")
    if fault_id == "boundary-missing":
        data["last_boundary"] = boundary
        data["boundary"] = None
        meta = state.load_meta()
        meta["boundary"] = None
        state.save_meta(meta)
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: boundary-missing. The boundary is gone "
                "from state — the rubric will fail until it is recorded again.")
    if boundary is None:
        return ("No boundary recorded yet — record one first, then inject "
                "a fault to break it.")
    if fault_id == "boundary-backwards":
        swapped = {"client": boundary["server"], "server": boundary["client"],
                   "cloud": boundary["cloud"], "cloud_created": False}
        data["last_boundary"] = boundary
        data["boundary"] = swapped
        meta = state.load_meta()
        meta["boundary"] = swapped
        state.save_meta(meta)
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: boundary-backwards. The client and the "
                "server are swapped — the record now says the app asks and "
                "the customer answers.")
    if fault_id == "cloud-created":
        broken = dict(boundary, cloud_created=True)
        data["boundary"] = broken
        meta = state.load_meta()
        meta["boundary"] = broken
        state.save_meta(meta)
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: cloud-created. The record now says a real "
                "cloud account was made — the cloud was meant to be named, "
                "not used.")
    return f"Fault {fault_id!r} not handled."


def fix(state):
    """Repair the active fault, then re-run the rubric. The repair is
    the honest one for each fault: restore the last good boundary, put
    the client and server the right way round, or un-create the cloud
    account (name it again, use nothing)."""
    data = load_lab_state(state)
    fault = data.get("fault")
    if not fault:
        return "No fault is active — nothing to fix."
    if fault == "boundary-missing":
        last = data.get("last_boundary")
        if not last:
            data["fault"] = None
            save_lab_state(state, data)
            return ("The fault is cleared, but there is no boundary to "
                    "restore — record one with the boundary command, then "
                    "re-run the rubric.")
        data["boundary"] = last
        meta = state.load_meta()
        meta["boundary"] = last
        state.save_meta(meta)
        data["fault"] = None
        save_lab_state(state, data)
        passed, total, _ = rubric(state)
        return ("Fixed: boundary restored from the last good record.\n"
                + format_boundary(last)
                + f"\nRubric now: {passed}/{total}.")
    if fault == "boundary-backwards":
        last = data.get("last_boundary")
        if last:
            data["boundary"] = last
            meta = state.load_meta()
            meta["boundary"] = last
            state.save_meta(meta)
        data["fault"] = None
        save_lab_state(state, data)
        passed, total, _ = rubric(state)
        return ("Fixed: the client and the server are the right way round "
                "again — the customer asks, the app answers."
                + f"\nRubric now: {passed}/{total}.")
    if fault == "cloud-created":
        boundary = data.get("boundary") or {}
        boundary["cloud_created"] = False
        data["boundary"] = boundary
        meta = state.load_meta()
        meta["boundary"] = boundary
        state.save_meta(meta)
        data["fault"] = None
        save_lab_state(state, data)
        passed, total, _ = rubric(state)
        return ("Fixed: the cloud is named again, not used — no cloud "
                "account exists in this course."
                + f"\nRubric now: {passed}/{total}.")
    data["fault"] = None
    save_lab_state(state, data)
    return f"Fault {fault!r} cleared."


TUTOR_QUESTIONS = {
    "boundary-missing": [
        {
            "q": ("The rubric says no boundary is recorded. What is a "
                  "boundary — what does it separate?"),
            "options": [
                "The customer's side from the app's side — who asks, and who answers",
                "The photos from the orders",
                "The business from its customers, so customers can never reach it",
                "The cheap parts of the system from the expensive parts",
            ],
            "correct": 0,
            "why_right": ("A boundary is the line between the customer "
                          "asking and the app answering. Without it, "
                          "nothing later knows what is inside the "
                          "business and what is outside it — so the "
                          "rubric fails the moment it looks for a client "
                          "and a server and finds neither."),
            "why_not": {
                1: ("Photos and orders are two kinds of information, and "
                    "they do get different homes later — but that is a "
                    "storage question, not a boundary. The boundary is "
                    "about people and the app: who asks, who answers."),
                2: ("The boundary does not shut customers out — it is the "
                    "opposite. It is the line customers cross when they "
                    "ask the app for something. A business with no way "
                    "for customers to reach it has no boundary at all."),
                3: ("Cost is a real question, but it comes later, when "
                    "the business works out what running the app costs. "
                    "The boundary is drawn before any of that — it says "
                    "who asks and who answers, not what anything costs."),
            },
        },
        {
            "q": ("Nothing is recorded yet. What is the first thing the "
                  "boundary has to name?"),
            "options": [
                "Who the client is — the customer asking",
                "How fast the app runs",
                "What the cloud bill will be",
                "How many photos the business has",
            ],
            "correct": 0,
            "why_right": ("The client is the starting point: the customer "
                          "asking is the reason the app exists at all. "
                          "Name who asks first, and the server — what "
                          "answers — follows from it."),
            "why_not": {
                1: ("Speed matters later, when the app runs — but speed "
                    "is not part of the boundary. The boundary says who "
                    "asks and who answers; how fast the answer comes is "
                    "a different question."),
                2: ("There is no cloud bill in this course — the cloud is "
                    "named, not used. A bill cannot be the first thing a "
                    "boundary names when nothing has been created to be "
                    "billed for."),
                3: ("Photos are the business's media, and they get stored "
                    "later. They are not part of the boundary at all — "
                    "the boundary is about the customer and the app, "
                    "not about how many pictures the business has."),
            },
        },
    ],
    "boundary-backwards": [
        {
            "q": ("The boundary says the ordering app is the client and "
                  "the customer's phone is the server. Who asks for "
                  "something, and who answers?"),
            "options": [
                "The customer asks, and the app answers",
                "The app asks, and the customer answers",
                "Both ask at the same time",
                "Nobody asks — the boundary decides by itself",
            ],
            "correct": 0,
            "why_right": ("The customer is the one who wants something — "
                          "an order — so the customer's phone asks. The "
                          "app is the thing that has the answer: it takes "
                          "the order and says yes. Asking belongs to the "
                          "customer; answering belongs to the app."),
            "why_not": {
                1: ("That is exactly the swap the rubric caught. The app "
                    "does not order food from the customer, and the "
                    "customer does not serve the app. The app answers; "
                    "the customer asks."),
                2: ("They do not both ask. One side wants something and "
                    "the other side provides it — if both asked, nobody "
                    "would ever answer, and no order would ever be taken."),
                3: ("A boundary is a record, not a decider. It only "
                    "describes who asks and who answers — the asking "
                    "and answering are done by the customer and the app, "
                    "not by the words written down."),
            },
        },
        {
            "q": ("The client and the server are swapped in the record. "
                  "What breaks when the boundary is backwards?"),
            "options": [
                "Every later build reads the wrong side — it thinks the app asks and the customer answers",
                "The photos stop loading",
                "The business name changes",
                "Nothing — the words are just labels",
            ],
            "correct": 0,
            "why_right": ("The boundary is the map every later build "
                          "reads. If it says the app asks and the "
                          "customer answers, the next build wires the "
                          "system up backwards — the wrong side waits for "
                          "a question that never comes."),
            "why_not": {
                1: ("Photos live in the bucket and load by their own "
                    "rules — a swapped boundary does not touch them. "
                    "The photos are fine; it is the map of who asks and "
                    "who answers that is wrong."),
                2: ("The business name is part of the venture profile, "
                    "not the boundary. Swapping the client and the "
                    "server changes nothing about the name — it changes "
                    "which side the system thinks is asking."),
                3: ("The words are the map. If the map says the river "
                    "runs uphill, every build that follows the map goes "
                    "the wrong way. Labels only stop mattering when "
                    "nobody reads them — and every later build reads "
                    "this one."),
            },
        },
    ],
    "cloud-created": [
        {
            "q": ("A pretend cloud account was made. The lesson says the "
                  "cloud is named, not used. What is wrong with creating "
                  "the account now?"),
            "options": [
                "The course builds local first — the cloud is a named place, not a thing we use yet",
                "Cloud accounts can never be used at all",
                "The account would delete the business",
                "The boundary would disappear",
            ],
            "correct": 0,
            "why_right": ("The whole point of this course is to learn what "
                          "the cloud does by building it locally first. "
                          "The cloud is named in the boundary so the "
                          "student knows where it would sit — creating "
                          "an account skips the learning and starts "
                          "paying for something not understood yet."),
            "why_not": {
                1: ("Cloud accounts are used all the time in real work — "
                    "just not yet in this course. The rule is about "
                    "order: learn it locally first, then use the real "
                    "thing. 'Not yet' is not 'never'."),
                2: ("Creating an account does not delete anything — the "
                    "business, the venture profile, and the boundary "
                    "are all still here. The problem is not damage, it "
                    "is jumping ahead: using the cloud before the "
                    "course has taught what it is for."),
                3: ("The boundary is still recorded — it now says a "
                    "cloud account was created, which is exactly what "
                    "the rubric caught. The record survived; what broke "
                    "is the rule that the cloud stays named, not used."),
            },
        },
        {
            "q": ("The cloud is named in the boundary. What does 'named, "
                  "not created' mean in practice?"),
            "options": [
                "You write down where the cloud would sit, and you create nothing",
                "You create the account but never log in",
                "You name the account after the business",
                "You pay for the cloud but do not use it",
            ],
            "correct": 0,
            "why_right": ("Naming is writing: 'the cloud would sit here'. "
                          "Creating is doing: an account, a bill, a real "
                          "service. The boundary only needs the writing — "
                          "the doing comes later, when the course reaches "
                          "it."),
            "why_not": {
                1: ("An account you never log in to is still an account — "
                    "it exists, it can be billed, and it is exactly "
                    "what 'not created' forbids. Not using it does not "
                    "un-create it."),
                2: ("What the account is called does not matter. A "
                    "created account named after the business is still "
                    "a created account — the rule is about creating "
                    "nothing, not about picking a good name."),
                3: ("Paying for something you do not use is the worst of "
                    "both: money spent and nothing learned. 'Named, not "
                    "created' means no account and no bill at all."),
            },
        },
    ],
}

GENERIC_QUESTIONS = [
    {
        "q": ("The rubric is green. Why write the boundary down in state "
              "instead of just drawing it on paper?"),
        "options": [
            "Later builds can read it — every build after this one knows what is inside and what is outside",
            "Paper drawings cannot be read by anyone",
            "State files are faster than paper",
            "The rubric needs something to count",
        ],
        "correct": 0,
        "why_right": ("A drawing is for one person, once. A boundary in "
                      "state is read by every build that follows — the "
                      "storage lab, the compute lab, all of them check "
                      "it to know what is inside the business and what "
                      "is outside. That is why the rubric checks state, "
                      "not paper."),
        "why_not": {
            1: ("Paper drawings can be read perfectly well by the person "
                "who drew them — the problem is not readability, it is "
                "that the next build cannot read paper. State is "
                "readable by the program doing the building."),
            2: ("Speed is not the reason. A state file is not meaningfully "
                "faster than a drawing — the reason is that the program "
                "itself can read state and act on it, which it cannot "
                "do with a sketch."),
            3: ("The rubric checks state because state is what the builds "
                "use — the counting is a side effect, not the reason. "
                "If the boundary lived only on paper, the builds would "
                "have nothing to read, rubric or no rubric."),
        },
    },
    {
        "q": ("Your customer orders from a phone and your app answers. "
              "Which side is the client?"),
        "options": [
            "The customer's phone — it asks",
            "The app — it answers",
            "The cloud — it sits in the middle",
            "Both sides at once",
        ],
        "correct": 0,
        "why_right": ("The client is the side that asks. The customer's "
                      "phone asks for an order — so the phone is the "
                      "client. The app answers, so the app is the "
                      "server. Asking decides it."),
        "why_not": {
            1: ("The app answers — and the side that answers is the "
                "server, not the client. Calling the app the client "
                "would mean the app is asking the customer for "
                "something, which is backwards."),
            2: ("The cloud is not part of this conversation at all — it "
                "is named in the boundary as a place for later, and "
                "nothing is created there. It neither asks nor answers "
                "here."),
            3: ("They cannot both be the client: one side asks and the "
                "other answers, and those are different jobs. If both "
                "sides were the client, nobody would be left to "
                "answer."),
        },
    },
]

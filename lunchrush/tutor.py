"""Guided self-healing tutor loop (Stage 2).

The tutor asks diagnostic questions as multiple choice and reacts to
the student's picks. Every question is plain language, uses only words
the student has already met in the lab — bucket (a labelled box of
whole files), database (a searchable list of records), rubric (the
checklist) — and has exactly one correct option. The student picks a
letter (A, B, C, or D) or a number (1-4).

On a correct pick the tutor says "Correct.", explains why the
right answer is right, and explains in detail why each of the other
three options could not be possible. On a wrong pick it explains why
that pick cannot be right and lets the student try again, without
naming the correct option. It never names the fix and never lists the
repair commands — the student has to decide what is wrong and what to
do about it, then prove it by re-running the rubric.

Pictures appear ONLY in the correct-answer feedback, each wrong
option's picture beside its why-not explanation. The question view is
always text-only, and a wrong pick is always text-only — a picture
beside an option, or beside a wrong pick, would mark the answer
before the student has chosen. The CLI never reads pictures, so it
stays text-only (it does print the why-right text).
"""

import json


LETTERS = "ABCD"

# One multiple-choice question:
#   "q": the question, in plain language
#   "options": four options, A-D, exactly one correct
#   "correct": index of the correct option (0-3)
#   "why_right": why the CORRECT option is right, in plain language,
#       grounded in the lab — the evidence that makes it the answer.
#   "why_not": for each WRONG option index, a paragraph explaining in
#       detail why that option could not be possible, grounded in how
#       the bucket / database / permissions actually work in this lab.
#       The correct option has no entry — it is possible, and the
#       wrong ones are ruled out one by one.
#   "images": optional, per-option image filenames (under
#       lunchrush/assets/tutor/) shown ONLY in the correct-answer
#       feedback, each wrong option's picture beside its explanation.
#       The question view never shows them, and a wrong pick never
#       shows them. Only orders-in-bucket Q1 and Q2 and generic Q1
#       have them; every other question is text-only. The CLI never
#       reads them, so it stays text-only.

FAULT_QUESTIONS = {
    "orders-in-bucket": [
        {
            "q": ("The rubric says no orders can be found by time or by "
                  "customer, but you know the orders were stored. Where "
                  "are the order records right now?"),
            "options": [
                "In the database, in the searchable list",
                "In the bucket, as whole files",
                "They were deleted when the fault happened",
                "Mixed in with the photos",
            ],
            "correct": 1,
            "why_right": ("The database searches came back empty — no "
                          "orders by time, no orders by customer — while "
                          "the rubric's orders-not-in-bucket check found "
                          "the order files sitting in the bucket, named "
                          "order-<id>.json. The records exist, and the "
                          "only place they exist is the bucket."),
            "images": {
                # A: a laptop showing a list, and a key — what the
                # database would look like, not where the orders are.
                0: "q1_a_database.png",
                # C: red alarms and a cracked magnifier — a system
                # broken beyond repair, which is not what happened.
                2: "q1_c_deleted.png",
                # D: a row of photos with checkmarks — the photos,
                # untouched, with no orders among them.
                3: "q1_d_photos.png",
            },
            "why_not": {
                0: ("The database is empty right now. The rubric asked it "
                    "for orders between 11:00 and 13:00 and for orders for "
                    "your first customer, and both searches came back with "
                    "zero rows. If the records were in the database, those "
                    "two checks would have passed — a searchable list does "
                    "not hide records that are in it."),
                2: ("Nothing was deleted. The rubric has a check called "
                    "orders-not-in-bucket, and it failed because it found "
                    "the order files sitting in the bucket, named "
                    "order-<id>.json. Deleted data would not show up in "
                    "that check at all — the files are there, they have "
                    "simply moved to the wrong home."),
                3: ("The photos are image files, and the order files are "
                    "separate text files — the rubric counts them "
                    "separately, and the photo check still passes because "
                    "the photos themselves are untouched. The orders are "
                    "not hiding inside the photos; they are sitting next "
                    "to them in the bucket as their own files."),
            },
        },
        {
            "q": ("The database is empty, but the orders still exist "
                  "somewhere. Which home is holding them — and how could "
                  "you prove it?"),
            "options": [
                "The bucket — list what is in it and the order files show up",
                "The database — run the same search again",
                "The app's own memory",
                "The rubric",
            ],
            "correct": 0,
            "why_right": ("Listing the bucket shows the order files by "
                          "name, one per order — exactly the records the "
                          "database searches could not find. The bucket is "
                          "the only home that holds them, and a list is all "
                          "the proof you need: the files are whole and "
                          "named, so you can see them without any search "
                          "at all."),
            "images": {
                # B: a bucket weighed against a search computer with a
                # magnifier over a list — searching the database again,
                # which has already come back empty twice.
                1: "q2_b_database.png",
                # C: a server rack behind a brick wall, with a red
                # prohibition sign — the app's own side holds nothing;
                # it keeps no copy of the orders.
                2: "q2_c_memory.png",
                # D: a scale weighing the bucket against the database
                # cylinder — the rubric judging the two homes, which
                # stores no data of its own.
                3: "q2_d_rubric.png",
            },
            "why_not": {
                1: ("The search already ran, twice — once by time and once "
                    "by customer — and both came back empty. Running the "
                    "same search again will not find records that are not "
                    "there. A database search can only return what is "
                    "actually stored in the database, and right now that "
                    "is nothing."),
                2: ("The app keeps no copy of the orders. Every time it "
                    "needs an order it reads from the bucket or the "
                    "database, so if the app had its own copy the rubric's "
                    "query checks would still pass. The checks fail "
                    "precisely because the only place the app looks for "
                    "orders — the database — is empty."),
                3: ("The rubric is only a checklist. It runs six checks "
                    "and reports pass or fail; it stores no data of its "
                    "own. It cannot hold the orders — it can only tell you "
                    "that the orders are not where the checks expect them "
                    "to be."),
            },
        },
        {
            "q": ("You can still open and read the order files in the "
                  "bucket. So why is keeping them there wrong?"),
            "options": [
                "The bucket has no way to search or sort records",
                "The order files are too big for the bucket",
                "The bucket deletes files after a day",
                "The orders would be visible to customers",
            ],
            "correct": 0,
            "why_right": ("You can open an order file in the bucket and "
                          "read it — but you cannot ask the bucket to show "
                          "you all orders for one customer, or all orders "
                          "between 11:00 and 13:00, or to change one line "
                          "without replacing the whole file. A bucket holds "
                          "whole files; it has no way to search, sort, or "
                          "update records. The rubric's time and customer "
                          "checks are searches, and searches are what the "
                          "database is for."),
            "why_not": {
                1: ("The order files are small text files — far smaller "
                    "than the photos the bucket already holds. The bucket "
                    "stores them without any trouble, and size was never "
                    "one of the rubric's complaints. The problem is not "
                    "that they do not fit; it is that nobody can search "
                    "them once they are there."),
                2: ("Nothing in this lab deletes bucket files. The photos "
                    "have sat in the bucket since you stored them in Step "
                    "2 and they are still there, byte for byte. The orders "
                    "would sit there just as safely — and just as "
                    "unsearchably — for as long as you left them."),
                3: ("Who can see a file is decided by the app's read "
                    "permission, not by which home the file sits in. The "
                    "bucket is not public, and the rubric never complained "
                    "about who can see the orders. The complaint is that "
                    "the orders cannot be found by time or by customer — a "
                    "search problem, not a visibility problem."),
            },
        },
    ],
    "revoke-read": [
        {
            "q": ("The rubric says the photos cannot be retrieved, but the "
                  "photos are still sitting in the bucket. What decides "
                  "whether the app is allowed to read them?"),
            "options": [
                "The app's permission — the policy that says whether it may read the bucket",
                "Whether the photos are in the bucket at all",
                "How big the photos are",
                "Whether the database is working",
            ],
            "correct": 0,
            "why_right": ("The photos are in the bucket and unchanged, "
                          "yet every fetch is refused — and the lab page "
                          "shows app bucket:read = False. The only thing "
                          "that changed is the policy, and the policy is "
                          "the thing that decides whether the app is "
                          "allowed to read."),
            "why_not": {
                1: ("The photos are in the bucket — the rubric's photo "
                    "check fails when it tries to fetch them, not when it "
                    "looks for them. If the photos were missing, the "
                    "failure would say they were missing from the bucket; "
                    "instead the app is refused when it asks to read files "
                    "that are right there."),
                2: ("Size has nothing to do with permission. These are the "
                    "same photos, the same sizes, that the app retrieved "
                    "without any trouble before the fault. A file does not "
                    "become unreadable by being large; it becomes "
                    "unreadable when the policy says no."),
                3: ("Photos do not live in the database at all — the "
                    "database holds order records, and its checks still "
                    "pass. The database being fine or broken changes "
                    "nothing about the photos, because the app never looks "
                    "for photos there."),
            },
        },
        {
            "q": ("The app tries to fetch a photo and gets refused. What "
                  "does the app's policy say about reading the bucket right "
                  "now?"),
            "options": [
                "The policy says the app may read the bucket",
                "The policy says the app may NOT read the bucket",
                "The app has no policy at all",
                "The policy says the app may read the database instead",
            ],
            "correct": 1,
            "why_right": ("The app tries to fetch a photo that is right "
                          "there in the bucket and gets refused, and the "
                          "rubric's bucket-readable-by-app check shows "
                          "bucket:read is false. The fetch fails at the "
                          "permission, not at the file — the file is fine, "
                          "the answer is no."),
            "why_not": {
                0: ("If that were true, the fetch would succeed — the photo "
                    "is in the bucket and nothing else about it has "
                    "changed. The rubric's bucket-readable-by-app check "
                    "shows the app's bucket:read is false, which is the "
                    "policy saying no."),
                2: ("Every role gets a policy when the sandbox is set up in "
                    "Step 1, and the lab page shows the app's policy right "
                    "at the top: app bucket:read = False. A policy exists "
                    "— it is just set to no right now."),
                3: ("The policy in question is about the bucket, and the "
                    "database is a different home with its own rules. "
                    "Reading orders from the database was never the "
                    "problem — the order checks still pass — so a "
                    "permission about the database cannot explain why "
                    "photo reads are refused."),
            },
        },
        {
            "q": ("To get the photos back, something has to change. What is "
                  "the change that makes sense — and what must stay as it "
                  "is?"),
            "options": [
                "Let the app read the bucket again, and change nothing else",
                "Move the photos into the database",
                "Delete the photos and store them again",
                "Give everyone permission to read everything",
            ],
            "correct": 0,
            "why_right": ("Only one thing broke — the app's read "
                          "permission on the bucket — so only that one thing "
                          "needs changing. The photos are fine, the "
                          "database is fine, every other permission is "
                          "fine. Restoring exactly the broken permission "
                          "puts the system back the way the rubric passed "
                          "it, and nothing more."),
            "why_not": {
                1: ("Photos are whole files, and the database is for "
                    "searchable records — moving them there would break "
                    "the rubric's photos-not-in-database check. And it "
                    "would not help anyway: the refusal is about reading "
                    "the bucket, so the app would still be refused the "
                    "moment it tried to read anything from the bucket."),
                2: ("The photos are fine exactly where they are — whole, "
                    "in the bucket, nothing wrong with them. Deleting and "
                    "re-storing them changes nothing about permission, so "
                    "the app would be refused again on the fresh copies, "
                    "for the same reason."),
                3: ("The whole point of the lab is that each role gets "
                    "only the access it needs — the app reads the bucket, "
                    "and nothing else. Opening everything up is far more "
                    "than the problem needs: only the one read permission "
                    "broke, everything else is fine, and giving away "
                    "access you do not need is exactly the kind of mistake "
                    "this stage is teaching you not to make."),
            },
        },
    ],
}

GENERIC_QUESTIONS = [
    {
        "q": ("The rubric is green — all six checks pass. If someone stored "
              "one order record in the bucket instead of the database, "
              "what would break?"),
        "options": [
            "The order searches — by time and by customer — would find nothing",
            "The photo check would fail",
            "The bucket-readable-by-app check would fail",
            "Nothing — one misplaced record would not matter",
        ],
        "correct": 0,
        "why_right": ("The order would sit in the bucket as a whole file, "
                      "and the bucket cannot answer searches — so the "
                      "database searches by time and by customer would "
                      "come back empty, and the rubric's "
                      "orders-not-in-bucket check would fail too. One "
                      "record in the wrong home, two checks failing at "
                      "once."),
        "images": {
            # B: a row of photos with checkmarks — the photos,
            # untouched, are not what breaks.
            1: "q1_d_photos.png",
            # C: a laptop showing a list, and a key — permission to
            # read, which has not changed.
            2: "q1_a_database.png",
            # D: red alarms and a cracked magnifier — something did
            # break, so "nothing" is wrong.
            3: "q1_c_deleted.png",
        },
        "why_not": {
            1: ("The photo check only looks at photo files and their "
                "hashes. The photos are untouched, so it would keep "
                "passing. An order file in the bucket does not change a "
                "single byte of any photo."),
            2: ("That check is about the app's permission to read the "
                "bucket, and the permission has not changed. Storing a "
                "file does not change a policy — the app could still read "
                "the bucket exactly as before."),
            3: ("Two things would break at once. The order would be "
                "invisible to the database searches, so the time and "
                "customer checks would fail — and the rubric also has an "
                "orders-not-in-bucket check that fails the moment any "
                "order file sits in the bucket. A green rubric turns red "
                "the moment one record lands in the wrong home."),
        },
    },
    {
        "q": ("Photos live in the bucket and orders live in the database. "
              "Why does keeping them in different homes help when "
              "something goes wrong?"),
        "options": [
            "A fault in one home leaves the other home untouched",
            "Because the bucket is faster than the database",
            "Because the database cannot hold photos",
            "Because it uses less storage",
        ],
        "correct": 0,
        "why_right": ("Photos and orders live in different homes, so a "
                      "fault in one home — orders in the wrong place, a "
                      "permission gone wrong on the bucket — touches only "
                      "that home. The other home keeps working exactly as "
                      "before, which is why the rubric can fail on the "
                      "orders while the photos still pass."),
        "why_not": {
            1: ("Speed is not the reason, and the rubric never measures "
                "speed — it checks behaviour. The two homes do different "
                "jobs: the bucket holds whole files, the database answers "
                "searches. The separation matters because of what each "
                "home can do, not how fast it does it."),
            2: ("It physically could — that is exactly what the rubric's "
                "photos-not-in-database check guards against. The point "
                "is not that it cannot, but that it should not: photos "
                "are whole files, and a searchable list of records is the "
                "wrong tool for them. And the separation is what lets a "
                "fault in one home leave the other one standing."),
            3: ("The same data takes the same space wherever it lives — a "
                "photo is the same number of bytes in a bucket or anywhere "
                "else. Separation is about giving each kind of "
                "information the home that fits it, and about faults "
                "staying in one home, not about saving space."),
        },
    },
]


def parse_pick(raw):
    """A student's pick: a letter (A-D) or a number (1-4), case
    insensitive. Returns the option index (0-3), or None."""
    s = (raw or "").strip().lower()
    if s in ("a", "b", "c", "d"):
        return ord(s) - 97
    if s in ("1", "2", "3", "4"):
        return int(s) - 1
    return None


def option_image(question, index):
    """The image filename for one option, or None. Only orders-in-bucket
    Q1 and Q2 and generic Q1 have images (their three wrong options);
    every other option is None."""
    return (question.get("images") or {}).get(index)


def why_not_items(question):
    """The wrong options, in option order, with their explanation and
    picture: (index, letter, option text, why-not paragraph, image
    filename or None). The GUI shows each wrong option's picture
    beside its explanation in the correct-answer feedback — and only
    there. The CLI never reads the pictures."""
    return [(i, LETTERS[i], question["options"][i], question["why_not"][i],
             (question.get("images") or {}).get(i))
            for i in sorted(question["why_not"])]


def format_mcq(question, number=None):
    """One question as plain text: the question, then A-D options."""
    head = f"Question {number}: " if number else ""
    lines = [head + question["q"]]
    for i, opt in enumerate(question["options"]):
        lines.append(f"{LETTERS[i]}. {opt}")
    lines.append("Pick A, B, C, or D.")
    return "\n".join(lines)


def correct_reply(question):
    """'Correct.' plus why the right answer is right, then, for each
    wrong option, a paragraph explaining in detail why that option
    could not be possible."""
    letter = LETTERS[question["correct"]]
    parts = [f"Correct — {letter}.",
             f"\nWhy {letter} is right:",
             question["why_right"],
             "\nWhy the other options could not be right:"]
    for i in sorted(question["why_not"]):
        parts.append(f"\n{LETTERS[i]}. {question['options'][i]}\n"
                     f"{question['why_not'][i]}")
    return "\n".join(parts)


def wrong_reply(question, pick):
    """Why the picked option cannot be right, then another try — the
    correct option is never named."""
    return (f"Not quite — {LETTERS[pick]}. {question['options'][pick]} "
            f"is not possible: {question['why_not'][pick]}\n"
            f"Try again — pick A, B, C, or D.")


def check_mcq(question, raw):
    """The one multiple-choice engine every surface uses (CLI, lab page,
    tutor bubble). Returns (picked, reply): picked is the option index,
    or None when the input was not a pick at all."""
    pick = parse_pick(raw)
    if pick is None or pick >= len(question["options"]):
        return None, ("Pick one of the letters — A, B, C, or D — and "
                      "I'll tell you whether it's right and why.")
    if pick == question["correct"]:
        return pick, correct_reply(question)
    return pick, wrong_reply(question, pick)


DIAGNOSIS_LINE = ("You have the diagnosis now. Make the repair you "
                  "believe is right — then re-run the rubric to prove "
                  "it worked.")

GENERIC_DONE_LINE = ("Good — your reasoning checks out. Everything is "
                     "in the right home, which is why the rubric is "
                     "green. Now try breaking it on purpose — inject a "
                     "fault — and diagnose that.")


def log_path(state):
    """Where the tutor conversation lives: lunchrush_state/tutor_log.json."""
    return state.tutor_log_path


MAX_EXCHANGES = 20  # last 20 exchanges kept (10 back-and-forths)


def load_log(state):
    """Read the tutor log; a missing or broken file is an empty log."""
    path = log_path(state)
    if not path.exists():
        return {"exchanges": [], "lab": {"fault": None, "q": 0}}
    try:
        data = json.loads(path.read_text())
    except (ValueError, OSError):
        return {"exchanges": [], "lab": {"fault": None, "q": 0}}
    if not isinstance(data, dict) or not isinstance(data.get("exchanges"), list):
        return {"exchanges": [], "lab": {"fault": None, "q": 0}}
    data.setdefault("lab", {"fault": None, "q": 0})
    return data


def save_log(state, log):
    log["exchanges"] = log.get("exchanges", [])[-MAX_EXCHANGES:]
    state.ensure_dirs()
    log_path(state).write_text(json.dumps(log, indent=2))


def append_exchange(log, role, text, page="", feedback=None,
                    wrong_pick=None):
    """Append one exchange. ``feedback`` (optional) records a
    correct-answer feedback on a tutor message: {"fault", "q"} — the
    question the feedback explains — so the GUI can show that
    question's pictures beside the explanations even after the tutor
    has moved on to the next question. ``wrong_pick`` (optional)
    records a wrong pick the same way, plus the picked option:
    {"fault", "q", "picked"} — so the GUI can show the picked
    option's picture beside the 'Not quite' explanation."""
    exchange = {"role": role, "text": text, "page": page}
    if feedback is not None:
        exchange["feedback"] = feedback
    if wrong_pick is not None:
        exchange["wrong_pick"] = wrong_pick
    log.setdefault("exchanges", []).append(exchange)
    log["exchanges"] = log["exchanges"][-MAX_EXCHANGES:]


# --- The GUI tutor bubble -------------------------------------------------
# One deterministic, rule-based reply. The tutor gives hints and asks
# guiding questions, never the answer: it never names the right choice,
# never names the fix, never lists repair commands. Context is where the
# student is — the page, the current scene and its real choices, the
# active lab fault, the business — so the reply can reference the actual
# decision in front of them.

# Trade-off words a student may type, and the follow-up question each one
# earns. The words are the scene's real trade-offs: cost, risk, time,
# privacy, finding things later, and simple-now-vs-hidden-work-later.
TRADEOFFS = [
    (("cost", "money", "cheap", "budget", "expensive", "pay", "price", "bill"),
     "Cost is one side of it. What would you give up to keep it cheap — and "
     "what would that cost you later?"),
    (("risk", "safe", "lose", "lost", "missing", "break", "wrong", "crash"),
     "Safety matters here. What's the worst thing that could happen — and "
     "what would stop it?"),
    (("slow", "fast", "wait", "time", "quick"),
     "Speed is one side of it. What's actually slow — and is it the part "
     "you're looking at?"),
    (("private", "privacy", "personal", "details", "data", "customer"),
     "Customer details are the quiet part of this. Who should be able to "
     "see them — and who shouldn't?"),
    (("search", "find", "look up", "later", "again"),
     "Finding it later is the real test. A month from now, what would you "
     "need to look up — and where would it be?"),
    (("simple", "easy", "easier"),
     "Simple now can mean hidden work later. What happens when the tenth "
     "customer asks the same question?"),
]

_ASKING_FOR_ANSWER = ("answer", "tell me", "which one", "what should i",
                      "right choice", "correct choice", "pick for me",
                      "just tell", "which is right", "which is correct")

_STUCK = ("", "stuck", "help", "i'm stuck", "i am stuck", "idk",
          "i don't know", "don't know", "?", "confused", "lost")


def greeting(context):
    """What the tutor says first, for where the student is right now."""
    # Callers pass a URL path ("/story") or a bare name ("story") — same thing.
    page = (context.get("page") or "").lstrip("/")
    if page == "story":
        labels = context.get("choices") or []
        if not labels:
            return ("That's the whole story. If you had to defend one "
                    "trade-off — cost, speed, reliability, or privacy — "
                    "which one would it be, and what did you give up for it?")
        shown = " / ".join(f"'{label}'" for label in labels[:2])
        return (f"Stuck on {context.get('scene_pretty', 'this scene')}? "
                f"You're choosing between {len(labels)} options — {shown}. "
                f"What are you weighing: cost, risk, time, or finding "
                f"things later?")
    if page == "lab":
        fault = context.get("fault")
        if fault:
            return format_mcq(FAULT_QUESTIONS[fault][0], 1)
        return ("What are you trying to do in the lab — build it, check "
                "it, or break it and fix it?")
    if page == "stages":
        return ("Eight stages and a capstone — each one a lesson with its "
                "own scenes. Stage 2 is the one you build for real in the "
                "lab; the others are story scenes for now. Which stage are "
                "you on — and what are you deciding there?")
    if page == "stage" or page.startswith("stage/"):
        label = context.get("stage_label") or "This stage"
        return (f"{label} — one lesson, one build. The Tutor tab below "
                "has questions to think through — hints, never the answer "
                "— and 'It's just jargon' explains the words this stage "
                "uses, in plain language. What are you deciding here?")
    if page == "terminal" or page.startswith("terminal/"):
        label = context.get("stage_label")
        where = f" — {label}" if label else ""
        return (f"Terminal drill{where}. Work through the steps top to "
                "bottom: each step shows the real AWS command next to the "
                "local sandbox command. Only Stage 2's steps are checked "
                "for real — the rest are read-only: read, type, "
                "understand. Which step are you on?")
    if page == "bounties" or page.startswith("bounty"):
        return ("The Bounty Board is practice: anonymous broken-system "
                "scenarios from real businesses — but no real money moves "
                "here and no real email is sent. A fix that checks out "
                "just writes a record in the practice ledger. Read the "
                "scope first: you may only work inside what it names. "
                "Which scenario caught your eye?")
    if page == "venture":
        return ("Ten questions, each a real business concept. Which one "
                "are you on — and what are you deciding?")
    if context.get("business"):
        return (f"Your business is {context['business']}. Stuck on where "
                "to go next — the story, or the lab?")
    return ("No business yet — that's where the course starts. What will "
            "your business sell?")


def _story_reply(lowered, context):
    if any(w in lowered for w in _ASKING_FOR_ANSWER):
        return ("I don't pick for you — the choice is yours to defend. But "
                "tell me what you're weighing: cost, risk, time, or finding "
                "things later?")
    for keywords, followup in TRADEOFFS:
        if any(k in lowered for k in keywords):
            return followup
    for label in context.get("choices") or []:
        words = [w for w in label.lower().split() if len(w) > 3][:3]
        if words and any(w in lowered for w in words):
            return ("That's one of the options on the table. What does it "
                    "buy you — and what does it give up?")
    return ("What are you weighing between the choices here? Say it in "
            "your own words — cost, risk, time, or finding things later — "
            "and I'll ask the question that fits.")


def _lab_reply(message, lowered, context, log):
    """Lab behaviour: the fault-diagnosis questions from run_tutor, as
    multiple choice, one question at a time, driven by the conversation
    log. The same check_mcq engine as the CLI and the lab page. A wrong
    pick explains why that pick cannot be right and re-asks; a correct
    pick advances to the next question. With no fault, the generic
    questions run the same way once the student asks for them."""
    fault = context.get("fault")
    lab = log.setdefault("lab", {"fault": None, "q": 0})
    if fault:
        questions = FAULT_QUESTIONS[fault]
        done_line = DIAGNOSIS_LINE
        if lab.get("fault") != fault:
            lab["fault"] = fault
            lab["q"] = 0
            lab["generic_started"] = False
    else:
        questions = GENERIC_QUESTIONS
        done_line = GENERIC_DONE_LINE
        if lab.get("fault") is not None:
            lab["fault"] = None
            lab["q"] = 0
            lab["generic_started"] = False
    q = lab.get("q", 0)
    if q >= len(questions):
        return done_line
    if not fault and not lab.get("generic_started"):
        # No fault yet: the bubble is general lab help until the student
        # asks for the reasoning check (stuck, a letter pick, or a word
        # like "check" / "questions"). Anything else keeps the old
        # orientation replies below.
        if (lowered in _STUCK or parse_pick(message) is not None
                or any(w in lowered for w in
                       ("question", "quiz", "check", "test", "reason"))):
            lab["generic_started"] = True
            return format_mcq(questions[0], 1)
        if any(w in lowered for w in ("provision", "store", "rubric",
                                      "check", "fault", "fix", "break")):
            return ("The lab goes in order: provision, then store your "
                    "photos and orders, then run the rubric. After that, "
                    "inject a fault and diagnose it. Where are you in "
                    "that order?")
        return ("Tell me what you're trying to do — build, check, or "
                "break and fix — and I'll ask the question that fits.")
    if lowered in _STUCK:
        return format_mcq(questions[q], q + 1)
    _picked, reply = check_mcq(questions[q], message)
    if _picked is None:
        return reply + "\n\n" + format_mcq(questions[q], q + 1)
    if _picked == questions[q]["correct"]:
        q += 1
        lab["q"] = q
        if q >= len(questions):
            return reply + "\n\n" + done_line
        return reply + "\n\n" + format_mcq(questions[q], q + 1)
    return reply + "\n\n" + format_mcq(questions[q], q + 1)


def tutor_reply(message, context, log):
    """One deterministic reply to one student message.

    ``context`` is where the student is: {"page", "business", "fault",
    "scene_id", "scene_pretty", "choices", "flags"}. ``log`` is the
    conversation log (used for lab question progress). Never names the
    right choice, the fix, or any repair command.
    """
    # Callers pass a URL path ("/story") or a bare name ("story") — same thing.
    page = (context.get("page") or "").lstrip("/")
    lowered = (message or "").strip().lower()
    if page == "lab":
        return _lab_reply(message, lowered, context, log)
    if lowered in _STUCK:
        return greeting(context)
    if page == "story":
        return _story_reply(lowered, context)
    if page == "venture":
        return ("Keep going with the question in front of you — each "
                "answer becomes part of the business the whole course "
                "follows. What does your business sell, and who buys it?")
    if context.get("business"):
        return ("Your business is built — the story starts with your "
                "first morning, and the lab is where you build it for "
                "real. Which one are you stuck on?")
    return ("Start with the ten questions — the first one is just your "
            "business's name. What will you sell?")


def run_tutor(state, input_fn=input, print_fn=print):
    """Interactive diagnostic loop, multiple choice. Returns True when
    the session ends. A wrong pick explains why that pick cannot be
    right and re-asks the same question; a correct pick explains why
    the right answer is right and why the other three could not be
    possible, then moves on."""
    meta = state.load_meta()
    fault = meta.get("fault")
    questions = FAULT_QUESTIONS.get(fault, GENERIC_QUESTIONS)

    print_fn("Tutor: let's diagnose. I ask questions — I don't give answers.")
    if fault:
        print_fn("Tutor: the rubric is red. Something in Stage 2 is broken.")
    else:
        print_fn("Tutor: the rubric is green. Let's check your reasoning anyway.")
    print_fn("Tutor: answer with a letter — A, B, C, or D — or a number, "
             "1-4. Type 'quit' to stop.\n")

    for i, question in enumerate(questions):
        while True:
            print_fn(f"Tutor: {format_mcq(question, i + 1)}")
            try:
                answer = input_fn("You: ").strip()
            except EOFError:
                print_fn("\nTutor: session ended.")
                return False
            if answer.lower() in ("quit", "exit"):
                print_fn("Tutor: paused. Run the rubric again when you're ready.")
                return False
            picked, reply = check_mcq(question, answer)
            print_fn(f"Tutor: {reply}\n")
            if picked is not None and picked == question["correct"]:
                break

    print_fn("Tutor: you have the diagnosis now. Make the repair you "
             "believe is right — the repair commands are listed in --help — "
             "then re-run the rubric to prove it worked.")
    return True

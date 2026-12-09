"""Scaling lab: what happens when the noon rush arrives?

Twelve orders arrive at once. One copy of the app takes them one at a
time, and the queue grows. The student replays the same twelve orders
with one copy and then with three copies sharing the work behind a
distributor, watches the real clock, and finds the one slow step that
more copies cannot fix: every copy still has to write each order into
the same one database.

How the numbers are honest. Every order is a real job run through the
compute pool (real measured latency, simulated cost) plus a real write
step: a real SQLite write and a real timed query against the sandbox
orders database. The copies run side by side in real life, so the rush
ends when the slowest copy finishes: each copy's queue is timed for
real with ``time.perf_counter``, and the replay time is the slowest
copy's measured time. The write time per order is measured for real in
both replays — it is the step that does not fall when copies are
added, and that is the whole lesson.

Self-contained: own state file, own rubric, own faults, own tutor
questions. Plain language throughout; latency is real measured local
latency; cost is labelled simulated wherever it appears.
"""

import json
import sqlite3
import statistics
import time

from .. import compute, telemetry

NUMBER = 5
SLUG = "scaling"
TITLE = "Scaling"
SUBTITLE = "Can more copies fix a rush?"

RUSH_ORDERS = 12          # the same twelve-order rush, every replay
WORK_MS = 30              # simulated work per order (compute caps at ~50 ms)
TIMEOUT_MS = 200          # the limit a job must finish inside
DB_SLOW_DELAY_MS = 120    # the extra delay the slow-write fault adds per write

EASE_IN = (
    "At noon, twelve orders arrive at once. One copy of the app takes "
    "them one at a time, and the queue grows. In this lab you will run "
    "the same twelve orders again with three copies sharing the work, "
    "watch the real clock, and find the one slow step that more copies "
    "cannot fix — because every copy still has to write each order into "
    "the same one list."
)

# What runs here: mixed — real timings and writes, simulated parallelism.
LABEL = ("Mixed — the timings and database writes are real measurements "
         "on this computer, but the distributor and the three copies are "
         "simulated: the work runs one copy after another, not in parallel.")

STEP_LABELS = {
    "replay-one": ("Real timing and real database writes on this computer."),
    "replay-three": ("Simulated parallelism — the three copies run one "
                     "after another; the total is the slowest copy's time, "
                     "not a real parallel run."),
}

STEPS = [
    {"id": "replay-one",
     "title": "Run the rush with one copy",
     "image": "rush",
     "image_alt": "The queue at the counter — twelve orders, one copy taking them one at a time",
     "blurb": ("Play the same twelve orders through one copy of the app "
               "and write down how long the rush takes."),
     "button": "Run the rush — one copy"},
    {"id": "replay-three",
     "title": "Run the rush with three copies",
     "image": "rush_more_instances",
     "image_alt": "Rows of copies — three machines sharing the work",
     "blurb": ("Add two more copies behind the distributor, run the same "
               "twelve orders, and write down how long the rush takes now."),
     "button": "Run the rush — three copies"},
    {"id": "name-bottleneck",
     "title": "Name the slow part",
     "image": "rush_bottleneck",
     "image_alt": "The pile-up at the one door — the slow step everything waits on",
     "blurb": ("Look at the two times and the write times, and say which "
               "part is the bottleneck — the slow step everything waits on."),
     "button": "Name the bottleneck"},
    {"id": "reflect",
     "title": "Write what scaling fixed — and what it did not",
     "image": "rush_fixed",
     "image_alt": "The fixed rush, examined with a magnifier — what scaling fixed, and what it did not",
     "blurb": ("Write two or three plain sentences: what adding copies "
               "fixed, and what stayed slow."),
     "button": "Save reflection"},
]

FAULTS = {
    "more-instances": {
        "label": "More copies, same slow step",
        "blurb": ("You add copies of the fast part and expect the rush to "
                  "clear — but every copy still waits on the same one write."),
    },
    "blame-photos": {
        "label": "Blaming the photos",
        "blurb": ("You name the photos as the cause of the slow rush — but "
                  "the numbers point somewhere else."),
    },
    "no-measurement": {
        "label": "Scaling claimed without numbers",
        "blurb": ("You say the rush is fixed, but no times were written "
                  "down — there is nothing to compare."),
    },
    "db-slow": {
        "label": "The database write turns slow",
        "blurb": ("The write step every order waits on gets much slower, "
                  "and the three-copy replay stops beating the one-copy "
                  "replay."),
    },
}

TUTOR_QUESTIONS = {
    "more-instances": [
        {
            "q": ("You added more copies of the app, and the rush still "
                  "did not clear. What are all the copies waiting on?"),
            "options": [
                "The photos — they are too big to load",
                "The one place every order has to be written — the database",
                "The distributor — it is too slow to spread the orders",
                "Nothing — more copies always clear a rush",
            ],
            "correct": 1,
            "why_right": ("The replay numbers say so: with three copies "
                          "the order work got faster, but the write step "
                          "took the same time as with one copy. Every copy "
                          "writes its orders into the same one database, "
                          "so the copies queue up at the write — adding "
                          "more of them only adds more waiters."),
            "why_not": {
                0: ("The photos were never part of the order timing. The "
                    "replay measured two things — the order work and the "
                    "write step — and the write step is the one that "
                    "stayed slow. No number in the replay points at the "
                    "photos at all."),
                2: ("The distributor did its job: the replay shows all "
                    "three copies served orders, four each. Spreading the "
                    "orders is not the slow part — the waiting happens "
                    "after the spread, at the one place every order is "
                    "written."),
                3: ("The numbers say otherwise. The three-copy replay was "
                    "faster overall, but the write step did not move — so "
                    "the rush did not clear. 'Always' is disproved by the "
                    "very replay that was just measured."),
            },
        },
        {
            "q": ("Which part got faster when you went from one copy to "
                  "three — and which part stayed slow?"),
            "options": [
                "The order work got faster; the database write stayed slow",
                "The database write got faster; the order work stayed slow",
                "Everything got faster, including the write",
                "Nothing got faster — the copies made no difference at all",
            ],
            "correct": 0,
            "why_right": ("That is what the two replays show side by side: "
                          "the rush total fell because three copies shared "
                          "the order work, while the write time per order "
                          "stayed the same in both replays. One part sped "
                          "up; the other did not move."),
            "why_not": {
                1: ("The numbers are the other way round. The write time "
                    "per order is the same with one copy and with three — "
                    "it is the order work, shared across the copies, that "
                    "got faster."),
                2: ("Not everything. The rush total fell, yes — but the "
                    "write time per order did not. If the write had got "
                    "faster too, its time would be smaller in the "
                    "three-copy replay, and it is not."),
                3: ("The copies did make a difference: the rush total fell "
                    "from the one-copy replay to the three-copy replay. "
                    "What they did not change is the write step — and "
                    "that is the whole lesson."),
            },
        },
    ],
    "blame-photos": [
        {
            "q": ("The rush is slow and you think the photos are the "
                  "cause. What do the measurements say is slow?"),
            "options": [
                "The photos — they load slowly during the rush",
                "The database write — it takes the same time with one "
                "copy and with three",
                "The distributor — it takes too long to choose a copy",
                "The orders themselves — there are simply too many of them",
            ],
            "correct": 1,
            "why_right": ("The replay wrote down a write time for every "
                          "order, and that time did not fall when copies "
                          "were added — while nothing in the numbers "
                          "mentions the photos at all. Photos are not read "
                          "or written while an order is taken, so they "
                          "cannot be the slow step in these numbers."),
            "why_not": {
                0: ("No measurement of the photos exists in the replay. "
                    "The replay measured the order work and the write "
                    "step, and the write step is the one that stayed "
                    "slow. A cause needs a number behind it, and the "
                    "photos have none."),
                2: ("Choosing a copy takes no measured time in the replay, "
                    "and the distributor spread the orders across all "
                    "three copies — four each. The slow numbers are the "
                    "write times, not the choosing."),
                3: ("Twelve orders is the same rush in both replays — the "
                    "count never changed, only the number of copies did. "
                    "And the write step stayed slow in both. The count "
                    "cannot explain a difference between the two replays."),
            },
        },
        {
            "q": ("Photos live in the bucket and orders live in the "
                  "database. During the rush, which home does every order "
                  "have to wait for?"),
            "options": [
                "The bucket, because the photos are there",
                "The database, because every order is written there",
                "Neither — orders wait for the copies, not for a home",
                "Both homes equally",
            ],
            "correct": 1,
            "why_right": ("Every order ends as a write into the database — "
                          "that is where the record lives. The replay "
                          "times that write for each order, and it is the "
                          "step that never got faster. The bucket holds "
                          "photos, and no order waits on a photo."),
            "why_not": {
                0: ("The bucket holds the photos, and the photos are not "
                    "part of taking an order. An order never waits for "
                    "the bucket — it waits for its own write, and that "
                    "write goes to the database."),
                2: ("The copies do the work, but the waiting is at the "
                    "write. Each copy finishes its order work and then "
                    "waits to write — and all three copies wait on the "
                    "same one database."),
                3: ("The numbers are not equal: the write time is measured "
                    "for every order and it stayed slow, while nothing "
                    "about the bucket is measured at all in the replay. "
                    "Only one home shows up in the slow numbers."),
            },
        },
    ],
    "no-measurement": [
        {
            "q": ("You say adding copies fixed the rush, but you wrote "
                  "down no numbers. What is missing?"),
            "options": [
                "The times before and after — the numbers that would "
                "prove it",
                "More copies — three is not enough to be sure",
                "A bigger rush — twelve orders is too few to tell",
                "Nothing — the claim stands on its own",
            ],
            "correct": 0,
            "why_right": ("Without the time for one copy and the time for "
                          "three, there is nothing to compare. A claim "
                          "about speed needs a before and an after — "
                          "otherwise it is a guess, not a result."),
            "why_not": {
                1: ("The number of copies is not the gap — the gap is the "
                    "missing measurement. Even with ten copies you would "
                    "still have no numbers, and the claim would still be "
                    "unproven."),
                2: ("The same twelve orders ran in both replays, so the "
                    "rush size is held steady — the comparison is fair. "
                    "What is missing is not a bigger rush, it is the two "
                    "times, written down."),
                3: ("A claim without numbers cannot stand. The rubric "
                    "asks for recorded measurements for both replays "
                    "precisely because 'it felt faster' is not proof."),
            },
        },
        {
            "q": ("Two replays ran — one copy, then three. What would let "
                  "you compare them?"),
            "options": [
                "The recorded time for each replay, side by side",
                "How busy the shop felt during each replay",
                "The number of copies in each replay",
                "The names of the orders",
            ],
            "correct": 0,
            "why_right": ("A comparison needs the two recorded times next "
                          "to each other: the one-copy time and the "
                          "three-copy time. With both written down, anyone "
                          "can see how much faster the rush ran — and "
                          "which step did not move."),
            "why_not": {
                1: ("A feeling is not a measurement. 'Busy' does not say "
                    "how many milliseconds the rush took, and two people "
                    "can feel the same replay differently. Only the "
                    "recorded times can be compared."),
                2: ("You already know the copy counts — one, then three. "
                    "Knowing the counts does not say what happened: only "
                    "the recorded times say whether the rush actually got "
                    "faster."),
                3: ("The order names are the same twelve names in both "
                    "replays. Names do not change between the runs, so "
                    "they cannot tell you anything about which replay was "
                    "faster."),
            },
        },
    ],
    "db-slow": [
        {
            "q": ("The three-copy replay is now slower than the one-copy "
                  "replay. Which part of each order got slower?"),
            "options": [
                "The database write — it now takes far longer on every order",
                "The distributor — it stopped spreading the orders",
                "The photos — they got bigger",
                "The order work — three copies made each order slower",
            ],
            "correct": 0,
            "why_right": ("The replay records a write time for every order, "
                          "and those times jumped while the order work "
                          "stayed the same. The rush total only grew "
                          "because every order waits on its write — and the "
                          "write is what got slow."),
            "why_not": {
                1: ("All three copies still served orders in the replay — "
                    "four each. The spread did not stop; the writes got "
                    "slow. A broken spread would show one copy doing all "
                    "the work, and that is not what the numbers show."),
                2: ("The photos did not change, and they are not measured "
                    "in the replay at all. Nothing in the numbers points "
                    "at them — the slow numbers are the write times."),
                3: ("More copies do not slow the work down: the work time "
                    "per order is unchanged in the numbers. It is the "
                    "write that grew — the work is the same, the waiting "
                    "is longer."),
            },
        },
        {
            "q": ("The write step is slow in every replay now, with one "
                  "copy and with three. What does that tell you about "
                  "where the slow part lives?"),
            "options": [
                "It lives in the copies — add more and it will go away",
                "It lives in the one shared database every copy writes to",
                "It lives in the distributor",
                "It lives in the orders — fewer orders would fix it",
            ],
            "correct": 1,
            "why_right": ("The slowness does not move when the copy count "
                          "changes — one copy or three, the write is slow "
                          "either way. That means the slow part is not in "
                          "the copies at all; it is in the one place they "
                          "all share, the database every order is written "
                          "to."),
            "why_not": {
                0: ("If the slow part lived in the copies, adding copies "
                    "would change it — but the write is slow with one "
                    "copy and slow with three. More copies cannot fix a "
                    "part that is not in the copies."),
                2: ("The distributor only spreads the orders, and the "
                    "spread still works — all three copies served orders. "
                    "Spreading faster would not help, because the waiting "
                    "happens after the spread, at the write."),
                3: ("Fewer orders would mean less waiting in total, but "
                    "the write itself would still be slow — each order "
                    "would still take as long to write. The count is not "
                    "where the slowness lives; the shared write is."),
            },
        },
    ],
}

GENERIC_QUESTIONS = [
    {
        "q": ("The rubric is green. Adding copies made the rush faster — "
              "but not as fast as you hoped. Why not?"),
        "options": [
            "The copies all wait on the same one database write",
            "The distributor only used one copy",
            "The photos slowed the orders down",
            "Twelve orders is too many for any system",
        ],
        "correct": 0,
        "why_right": ("The two replays show it: the rush total fell, but "
                      "the write time per order stayed the same. The "
                      "copies share the order work, then all queue at the "
                      "same one write — so the rush can only get as fast "
                      "as the write allows."),
        "why_not": {
            1: ("The replay shows all three copies served orders — four "
                "each. The distributor spread the work; the copies were "
                "all busy. The waiting is not in the spread."),
            2: ("The photos are not measured anywhere in the replay, and "
                "no order waits on a photo. The slow number in both "
                "replays is the write time, not anything about the "
                "photos."),
            3: ("Twelve orders is the same rush in both replays, and the "
                "three-copy replay handled it faster than the one-copy "
                "replay. The count is not a wall — the write is."),
        },
    },
    {
        "q": ("If you could only change one thing to make the rush "
              "faster, what would the numbers point you at?"),
        "options": [
            "The database write — the one step that never got faster",
            "More copies of the app",
            "Faster photos",
            "A bigger rush, to spread the work out",
        ],
        "correct": 0,
        "why_right": ("The numbers point at the step that never improved: "
                      "the write time is the same with one copy and with "
                      "three, while everything else got faster. Changing "
                      "the thing that never got faster is the only change "
                      "the measurements support."),
        "why_not": {
            1: ("More copies already happened — one copy, then three — "
                "and the write time did not move. Another copy would be "
                "more of the same: faster work, same slow write."),
            2: ("Photos are not in the numbers at all. Changing something "
                "the replay never measured cannot be what the "
                "measurements point at."),
            3: ("A bigger rush means more orders waiting on the same slow "
                "write — more waiting, not less. Spreading the work out "
                "does not help when the slow part is the one place "
                "everything has to go through."),
        },
    },
]


# --- Lab state ---------------------------------------------------------------

def _lab_path(state):
    return state.root / "labs" / f"lab{NUMBER}.json"


def _default_state():
    return {"steps_done": [], "fault": None,
            "replays": {},               # "1" / "3" -> replay record
            "bottleneck_named": None,
            "bottleneck_evidence": None,
            "reflection": None,
            "scaling_fixes_everything": False,
            "db_delay_ms": 0}


def load_lab_state(state):
    path = _lab_path(state)
    if not path.exists():
        return _default_state()
    try:
        data = json.loads(path.read_text())
    except ValueError:
        return _default_state()
    if not isinstance(data, dict):
        return _default_state()
    merged = _default_state()
    merged.update(data)
    return merged


def save_lab_state(state, data):
    state.ensure_dirs()
    _lab_path(state).parent.mkdir(parents=True, exist_ok=True)
    _lab_path(state).write_text(json.dumps(data, indent=2))


def _mark_done(data, step_id):
    if step_id not in data["steps_done"]:
        data["steps_done"].append(step_id)


def _all_steps_done(data):
    return all(s["id"] in data["steps_done"] for s in STEPS)


# --- The replay --------------------------------------------------------------

def _db_write(state, order_name, db_delay_ms=0):
    """One order's write step, measured for real: a real SQLite write
    plus a real timed query against the sandbox orders database, in the
    lab's own ``rush_writes`` table. Returns the measured latency in
    milliseconds. ``db_delay_ms`` is the slow-write fault: a real extra
    delay inside the write, so the measured time really grows."""
    state.ensure_dirs()
    start = time.perf_counter()
    with telemetry.timed(state, "rush-db-write", telemetry.RATE_DB_WRITE,
                         detail=order_name):
        conn = sqlite3.connect(state.db_path)
        try:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS rush_writes "
                "(id INTEGER PRIMARY KEY, order_name TEXT, ts REAL)")
            if db_delay_ms:
                time.sleep(db_delay_ms / 1000.0)
            conn.execute(
                "INSERT INTO rush_writes (order_name, ts) VALUES (?, ?)",
                (order_name, time.time()))
            conn.commit()
            conn.execute("SELECT count(*) FROM rush_writes").fetchone()
        finally:
            conn.close()
    return (time.perf_counter() - start) * 1000.0


def _run_replay(state, data, instances, measure_db=True):
    """Run the same twelve-order rush against a pool of ``instances``
    copies. The distributor spreads the orders round-robin across the
    copies; each copy works its own queue in order, and each queue is
    timed for real. The rush ends when the slowest copy finishes, so
    the replay time is the slowest copy's measured time. Returns the
    replay record and stores it in lab state."""
    compute.provision_pool(state, instances)
    db_delay_ms = data.get("db_delay_ms", 0)
    jobs = []
    queue_times = []
    served = {}
    for copy in range(1, instances + 1):
        order_indexes = [i for i in range(RUSH_ORDERS)
                         if i % instances == copy - 1]
        start = time.perf_counter()
        for i in order_indexes:
            name = f"rush-order-{i + 1:02d}"
            job = compute.run_job(state, name, WORK_MS, TIMEOUT_MS,
                                  mode="always-on")
            db_ms = None
            if measure_db:
                db_ms = round(
                    _db_write(state, name, db_delay_ms=db_delay_ms), 2)
            jobs.append({"order": name, "copy": copy,
                         "job_latency_ms": job["latency_ms"],
                         "db_write_ms": db_ms,
                         "status": job["status"],
                         "cost_usd_simulated": job["cost_usd_simulated"]})
        queue_times.append((time.perf_counter() - start) * 1000.0)
        served[str(copy)] = len(order_indexes)
    db_times = [j["db_write_ms"] for j in jobs
                if j["db_write_ms"] is not None]
    total_ms = round(max(queue_times), 2) if queue_times else 0.0
    record = {
        "instances": instances,
        "orders": RUSH_ORDERS,
        "total_ms": total_ms,
        "mean_job_ms": (round(sum(j["job_latency_ms"] for j in jobs)
                              / len(jobs), 2) if jobs else None),
        "mean_db_ms": (round(sum(db_times) / len(db_times), 2)
                       if db_times else None),
        "median_db_ms": (round(statistics.median(db_times), 2)
                         if db_times else None),
        "max_db_ms": max(db_times) if db_times else None,
        "served": served,
        "jobs": jobs,
        "db_delay_ms": db_delay_ms,
    }
    data["replays"][str(instances)] = record
    _mark_done(data, "replay-one" if instances == 1 else "replay-three")
    save_lab_state(state, data)
    return record


def _replay_message(record, measure_db=True):
    served = ", ".join(f"copy {c} served {n}"
                       for c, n in sorted(record["served"].items()))
    cost = sum(j["cost_usd_simulated"] for j in record["jobs"])
    lines = [
        f"Rush replayed with {record['instances']} "
        f"{'copy' if record['instances'] == 1 else 'copies'}: "
        f"{record['orders']} orders took {record['total_ms']} ms in total.",
        f"Each order took about {record['mean_job_ms']} ms of work. ",
    ]
    if measure_db and record["mean_db_ms"] is not None:
        lines[1] += (f"The database write took about "
                     f"{record['mean_db_ms']} ms per order.")
    else:
        lines[1] += ("The write step was not timed in this replay, so "
                     "there is no write evidence from it.")
    lines.append(f"The distributor spread the orders: {served}.")
    lines.append(f"Simulated cost for this replay: ${cost:.8f} "
                 "(illustrative, not a real bill).")
    return " ".join(lines)


def _normalise_bottleneck(answer):
    """What the student named, in a comparable form."""
    name = (answer or "").strip().lower()
    name = name.replace("-", " ").replace("_", " ")
    if name.startswith("the "):
        name = name[4:]
    return " ".join(name.split())


_BOTTLENECK_NAMES = {
    "database", "db", "database write", "db write",
    "sqlite", "orders database", "order database",
}


def _db_typical(replay):
    """The typical database-write time of a replay, in ms.

    The median, not the mean: a write is ~1 ms, so a few scheduler
    spikes (up to 50 ms on a loaded machine) dominate the mean of
    twelve samples and the ratio wobbles run to run. Falls back to
    the mean for replays recorded before the median was stored.
    """
    median = (replay or {}).get("median_db_ms")
    if median is not None:
        return median
    return (replay or {}).get("mean_db_ms")


def _derive_bottleneck(data):
    """Name the slow part from the numbers, or (None, None) when the
    numbers do not show one. The write step is the bottleneck when it
    was measured in both replays and did not get faster with more
    copies."""
    one = data.get("replays", {}).get("1") or {}
    three = data.get("replays", {}).get("3") or {}
    median_one = _db_typical(one)
    median_three = _db_typical(three)
    if median_one is None or median_three is None:
        return None, None
    if median_three < 0.8 * median_one:
        return None, None
    evidence = (
        f"write step {median_one:.1f} ms with one copy and "
        f"{median_three:.1f} ms with three copies — the write did not get "
        f"faster, while the rush total fell from "
        f"{one.get('total_ms')} ms to {three.get('total_ms')} ms")
    return "database", evidence


# --- Rubric ------------------------------------------------------------------

_ABSOLUTE_CLAIMS = (
    "fixes everything", "fixed everything",
    "solves everything", "solved everything",
    "fixes it all", "fixed it all",
    "no bottleneck", "nothing left slow", "scaling fixes all",
)

_FIXED_WORDS = ("faster", "improved", "lower", "quicker", "helped",
                "fixed", "better", "fell")
_NOT_FIXED_WORDS = ("still", "did not", "didn't", "didnt", "not fix",
                    "never", "stayed slow", "bottleneck")


def rubric(state):
    """Real behavioural checks. (0, 0, []) until every step is done."""
    data = load_lab_state(state)
    if not _all_steps_done(data):
        return 0, 0, []
    results = []

    def check(name, passed, detail):
        results.append((name, bool(passed), detail))

    one = data.get("replays", {}).get("1") or {}
    three = data.get("replays", {}).get("3") or {}

    # 1. Latency improves with more copies.
    total_one = one.get("total_ms")
    total_three = three.get("total_ms")
    improves = (total_one is not None and total_three is not None
                and total_three < total_one)
    check("latency-improves-with-copies", improves,
          f"one copy: {total_one} ms; three copies: {total_three} ms"
          if total_one is not None and total_three is not None
          else "a replay is missing its total time")

    # 2. The database bottleneck is identified, with evidence.
    named = _normalise_bottleneck(data.get("bottleneck_named"))
    median_one = _db_typical(one)
    median_three = _db_typical(three)
    evidence_ok = (median_one is not None and median_three is not None
                   and median_three >= 0.5 * median_one)
    # Median, not mean: a write is ~1 ms, so a few scheduler spikes
    # (up to 50 ms on a loaded machine) dominate the mean of twelve
    # samples and the ratio wobbles run to run — CI caught exactly
    # that (Dec 9, 2026: one-copy mean 2.52 ms, three-copy 1.14 ms,
    # so the 0.5 check on means failed). The median is the typical
    # write; a real "write got faster" would be a ~3x drop like the
    # compute work, not a wobble. A correct student must not fail
    # this check on measurement noise alone.
    identified = named in _BOTTLENECK_NAMES and evidence_ok
    if identified:
        detail = (f"bottleneck named {data.get('bottleneck_named')!r}; "
                  f"write step {median_one:.1f} ms with one copy, "
                  f"{median_three:.1f} ms with three — it did not get faster")
    elif named not in _BOTTLENECK_NAMES:
        detail = (f"bottleneck named "
                  f"{data.get('bottleneck_named')!r}, not the database")
    else:
        detail = "the write step was not measured in both replays"
    check("database-bottleneck-identified", identified, detail)

    # 3. No claim that scaling fixes everything.
    reflection = (data.get("reflection") or "").lower()
    absolute = any(phrase in reflection for phrase in _ABSOLUTE_CLAIMS)
    no_claim = (not data.get("scaling_fixes_everything") and not absolute)
    check("no-claim-scaling-fixes-everything", no_claim,
          "no claim that scaling fixes everything is recorded"
          if no_claim else
          "scaling is claimed to fix everything, but the numbers say "
          "the write step never got faster")

    # 4. The distributor spreads the load (all three copies serve orders).
    served = three.get("served") or {}
    spread = (set(served) == {"1", "2", "3"}
              and all(n >= 1 for n in served.values()))
    check("distributor-spreads-load", spread,
          ("copies served: " + ", ".join(
              f"copy {c}: {n} order(s)" for c, n in sorted(served.items()))
           if served else "no three-copy replay recorded"))

    # 5. Measurements recorded for both replays.
    def _measured(replay):
        return (bool(replay) and len(replay.get("jobs", [])) == RUSH_ORDERS
                and replay.get("total_ms") is not None
                and replay.get("mean_db_ms") is not None)
    measured = _measured(one) and _measured(three)
    check("measurements-recorded-both-replays", measured,
          (f"one-copy replay: {len(one.get('jobs', []))} jobs, "
           f"three-copy replay: {len(three.get('jobs', []))} jobs, "
           "both with write times"
           if measured else
           "a replay is missing jobs or write times"))

    # 6. Reflection written (what scaling fixed, what it did not).
    text = (data.get("reflection") or "").strip()
    fixed_word = any(w in text.lower() for w in _FIXED_WORDS)
    not_word = any(w in text.lower() for w in _NOT_FIXED_WORDS)
    reflection_ok = len(text) >= 40 and fixed_word and not_word
    check("reflection-written", reflection_ok,
          (f"reflection saved ({len(text)} characters): names what got "
           f"faster and what stayed slow"
           if reflection_ok else
           "no reflection yet, or it does not say both what scaling "
           "fixed and what stayed slow"))

    passed = sum(1 for _, ok, _ in results if ok)
    return passed, len(results), results


def status(state):
    """{"ready", "steps_done", "fault", "rubric", "detail"} for the lab page."""
    data = load_lab_state(state)
    ready = _all_steps_done(data)
    if ready:
        passed, total, results = rubric(state)
    else:
        passed, total, results = 0, 0, []
    detail = (f"Scaling — the noon rush, one copy then three. "
              f"{len(data['steps_done'])}/{len(STEPS)} steps done · "
              f"rubric {passed}/{total}")
    one = data.get("replays", {}).get("1") or {}
    three = data.get("replays", {}).get("3") or {}
    if one.get("total_ms") is not None:
        detail += f" · one copy: {one['total_ms']} ms"
    if three.get("total_ms") is not None:
        detail += f" · three copies: {three['total_ms']} ms"
    if data.get("fault"):
        detail += f" · fault active: {FAULTS[data['fault']]['label']}"
    else:
        detail += " · no fault active"
    return {"ready": ready, "steps_done": list(data["steps_done"]),
            "fault": data.get("fault"),
            "rubric": (passed, total, results), "detail": detail}


# --- Steps -------------------------------------------------------------------

def do_step(state, step_id, answer=None, text=None):
    """Carry out one lab step. Returns a plain-language message.

    ``answer`` names the bottleneck for the name-bottleneck step;
    ``text`` is the reflection for the reflect step. Either may be
    passed positionally as the third argument."""
    data = load_lab_state(state)
    if step_id == "replay-one":
        record = _run_replay(state, data, 1)
        return _replay_message(record)
    if step_id == "replay-three":
        record = _run_replay(state, data, 3)
        return _replay_message(record)
    if step_id == "name-bottleneck":
        if answer is None or not str(answer).strip():
            return ("Which part is the bottleneck — the slow step "
                    "everything waits on? Name it from the two replays: "
                    "which step got faster with three copies, and which "
                    "step took the same time in both replays?")
        data["bottleneck_named"] = str(answer).strip()
        _, evidence = _derive_bottleneck(data)
        data["bottleneck_evidence"] = evidence
        _mark_done(data, step_id)
        save_lab_state(state, data)
        if evidence:
            return (f"Recorded: you named the bottleneck "
                    f"{data['bottleneck_named']!r}. The numbers behind "
                    f"it: {evidence}.")
        return (f"Recorded: you named the bottleneck "
                f"{data['bottleneck_named']!r}. No replay numbers exist "
                f"yet, so there is no evidence behind the name — run "
                f"both replays first and check what the numbers say.")
    if step_id == "reflect":
        reflection = text if text is not None else answer
        if reflection is None or not str(reflection).strip():
            return ("Write two or three plain sentences: what did adding "
                    "copies fix, and what stayed slow? Say both sides — "
                    "the rubric checks for both.")
        data["reflection"] = str(reflection).strip()
        _mark_done(data, step_id)
        save_lab_state(state, data)
        return (f"Reflection saved "
                f"({len(data['reflection'])} characters). It should name "
                f"what scaling fixed and what stayed slow — the rubric "
                f"will check for both.")
    return f"Unknown step: {step_id!r}. The steps are: " + ", ".join(
        s["id"] for s in STEPS) + "."


# --- Faults ------------------------------------------------------------------

def inject_fault(state, fault_id):
    """Break the lab on purpose, so the rubric can go red."""
    data = load_lab_state(state)
    if fault_id == "more-instances":
        # More copies of the fast part, and the write step never timed:
        # the replay runs, but there is no write evidence from it, and
        # the claim is recorded that scaling alone fixed the rush.
        record = _run_replay(state, data, 3, measure_db=False)
        data = load_lab_state(state)
        data["scaling_fixes_everything"] = True
        data["bottleneck_named"] = None
        data["bottleneck_evidence"] = None
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: three copies added, and the rush was "
                "declared fixed — but the write step was never timed, so "
                "there is no evidence about the slow part. "
                + _replay_message(record, measure_db=False))
    if fault_id == "blame-photos":
        # Fresh real numbers, then the wrong name recorded for the slow part.
        _run_replay(state, data, 3)
        data = load_lab_state(state)
        data["bottleneck_named"] = "photos"
        data["bottleneck_evidence"] = None
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: the photos were named as the cause of "
                "the slow rush. The replay numbers are still there — read "
                "what they say is slow.")
    if fault_id == "no-measurement":
        # The recorded measurements are gone: scaling is claimed, but
        # there are no numbers to compare.
        data["replays"] = {}
        data["steps_done"] = [s for s in data.get("steps_done", [])
                              if s not in ("replay-one", "replay-three")]
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: the recorded replay measurements are "
                "gone. The rush was declared fixed, but no times were "
                "written down — there is nothing to compare.")
    if fault_id == "db-slow":
        # A real extra delay inside every write, then a real replay:
        # the three-copy rush now takes longer than the one-copy rush.
        data["db_delay_ms"] = DB_SLOW_DELAY_MS
        save_lab_state(state, data)
        record = _run_replay(state, data, 3)
        data = load_lab_state(state)
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: every database write now takes "
                f"{DB_SLOW_DELAY_MS} ms longer. "
                + _replay_message(record))
    return f"Unknown fault: {fault_id!r}. The faults are: " + ", ".join(
        FAULTS) + "."


def fix(state, what=None):
    """Repair the active fault — by re-measuring, not by flipping a flag.

    The slow-write delay (if any) is removed, then both replays run
    again with the write step timed, and the bottleneck is named from
    the fresh numbers. ``what`` is accepted for the shared contract
    and ignored: the fault to repair is the active one in lab state.
    """
    data = load_lab_state(state)
    fault = data.get("fault")
    if not fault:
        return "Nothing is broken right now — the rubric is the proof."
    data["db_delay_ms"] = 0
    data["scaling_fixes_everything"] = False
    save_lab_state(state, data)
    _run_replay(state, data, 1)
    _run_replay(state, data, 3)
    data = load_lab_state(state)
    bottleneck, evidence = _derive_bottleneck(data)
    if bottleneck is not None:
        data["bottleneck_named"] = bottleneck
        data["bottleneck_evidence"] = evidence
    data["fault"] = None
    save_lab_state(state, data)
    passed, total, _ = rubric(state)
    if evidence:
        return (f"Repaired by re-measuring: both replays ran again with "
                f"the write step timed, and the numbers name the "
                f"bottleneck — {evidence}. Rubric now {passed}/{total}.")
    return (f"Repaired by re-measuring: both replays ran again with the "
            f"write step timed. Rubric now {passed}/{total}.")

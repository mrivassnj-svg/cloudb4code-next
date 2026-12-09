"""Monitoring lab: investigate a real slowdown from the system's own record.

Customers say ordering is slow, but nothing looks broken. The student
reads the telemetry log the sandbox already keeps, writes three
observations — each quoting a real measured number from the log — lists
two further evidence items that would settle the cause, and only then
names a cause and writes the investigation up. The lab enforces the
order: the cause cannot be set before three observations and two
evidence items exist. One number never names a cause, and an
observation is not a conclusion.

Self-contained: own state file, own rubric, own faults, own tutor
questions. Plain language everywhere. Latency is real measured local
latency; cost is labelled simulated. The tutor never names the fix or
the repair commands.
"""

import hashlib
import json
import re

from .. import telemetry

NUMBER = 8
SLUG = "monitoring"
TITLE = "Monitoring"

EASE_IN = (
    "Customers say ordering is slow, but nothing looks broken — the app "
    "runs, orders still arrive. Guessing why will waste the whole week. "
    "This lab is an investigation: read what the system already wrote "
    "down, list what you measured, list what else you still need to "
    "check, and only then name a cause. One number never names a cause."
)

# What runs here: local implementation — real telemetry of staged chores.
LABEL = ("Local implementation — the telemetry is real measured timing "
         "from this computer's own log. But the 'slowdown' is staged: the "
         "log only holds this lab's own small chores, not real customer "
         "traffic.")

STEP_LABELS = {
    "telemetry": ("Real timing of small local chores — not real customer "
                  "traffic."),
    "conclude": ("The 'cause' is the slowest logged row by definition, "
                 "not a diagnosis."),
}

STEPS = [
    {"id": "telemetry",
     "title": "Make sure there is telemetry to read",
     "image": "slowdown",
     "image_alt": "The clock and the slow machine — customers waiting, the record being written",
     "blurb": ("The investigation starts with the system's own written "
               "record. If the log is empty, run a few real operations "
               "first so there is something real to read."),
     "button": "Check the telemetry log"},
    {"id": "observe",
     "title": "Write three observations",
     "image": "slowdown_evidence",
     "image_alt": "The chart with the one tall bar — the measurements",
     "blurb": ("Read the log and write three observations — things that "
               "were measured, each with a real number from the log. "
               "No conclusions yet."),
     "button": "List three observations"},
    {"id": "evidence",
     "title": "List two further evidence items",
     "image": "slowdown_evidence",
     "image_alt": "The measurements so far — what else to check",
     "blurb": ("Name two more measurements that would settle the cause. "
               "What else would you need to check before blaming "
               "anything?"),
     "button": "List the evidence needed"},
    {"id": "conclude",
     "title": "Name a cause — only after the evidence",
     "image": "name_the_cause",
     "image_alt": "The shopkeeper pointing at the one tall red bar — the slowest measured operation named as the cause, the log open beside it",
     "blurb": ("Only now, with three observations and two evidence "
               "items in hand, name the cause. The slowest measured "
               "operation is the first place to look."),
     "button": "Name the cause"},
    {"id": "writeup",
     "title": "Write the investigation up",
     "image": "investigation_writeup",
     "image_alt": "The investigation written up on the table — the measurements, the evidence list, and the cause in one neat report",
     "blurb": ("Put it in writing: what was measured, what else is "
               "needed, and the cause — so anyone else can follow the "
               "same trail."),
     "button": "Write the investigation up"},
]

FAULTS = {
    "blame-app": {
        "label": "Blamed the app with no evidence",
        "blurb": ("The cause was named before anything was measured — "
                  "the app was blamed without a single observation."),
    },
    "one-metric": {
        "label": "Conclusion from a single number",
        "blurb": ("A cause was named from one slow number, with no other "
                  "measurement to back it up — one number cannot tell "
                  "the whole story."),
    },
    "no-evidence-list": {
        "label": "No further evidence named",
        "blurb": ("A cause was named but no further evidence was ever "
                  "listed — nothing was named that could prove or rule "
                  "the cause out."),
    },
}

TUTOR_QUESTIONS = {
    "blame-app": [
        {
            "q": ("You named the app as the cause of the slowdown. What "
                  "did you measure first?"),
            "options": [
                "Nothing yet — no measurement names a cause on its own",
                "The app is always the cause when ordering is slow",
                "The customers' complaint is the measurement",
                "The app's size — a bigger app is a slower app",
            ],
            "correct": 0,
            "why_right": ("No observation was written and no evidence "
                          "was listed before the app was blamed. A "
                          "complaint says ordering feels slow; it does "
                          "not say which part is slow. The cause has to "
                          "come after the measurements, not before them."),
            "why_not": {
                1: ("'Always' is a guess, not a measurement. The "
                    "telemetry log records every operation with its own "
                    "latency — the slow part might be the app, or it "
                    "might be the database, or the storage. Only the "
                    "numbers can say, and they were never read."),
                2: ("A complaint is the reason to investigate, not a "
                    "measurement. It has no number and no time attached "
                    "— it cannot say which operation was slow, or when, "
                    "or by how much. An observation needs a measured "
                    "number from the log."),
                3: ("Size is not in the log at all, and a bigger app is "
                    "not automatically a slower one. The log records "
                    "latency per operation — that is the measurement "
                    "that matters, and it was never read."),
            },
        },
        {
            "q": ("What has to happen before a cause is named?"),
            "options": [
                "Three observations from the log, and two further evidence items listed",
                "A guess about the most likely cause",
                "Asking the customers what they think is slow",
                "Waiting until the slowdown goes away on its own",
            ],
            "correct": 0,
            "why_right": ("That is the rule of this investigation: "
                          "observations first — three of them, each with "
                          "a real number from the log — then the extra "
                          "evidence that would settle it, and only then "
                          "a cause. The cause is the last thing written, "
                          "not the first."),
            "why_not": {
                1: ("A guess is what this lab is built to stop. The "
                    "most likely cause is still a guess until the "
                    "measurements back it up — and a guess written "
                    "first makes every later measurement look like "
                    "proof of the guess, instead of a real check."),
                2: ("Customers can say ordering feels slow, but they "
                    "cannot see which operation is slow — the log can. "
                    "Asking them is asking the wrong witness: the "
                    "measurements are in the telemetry log, not in "
                    "their experience."),
                3: ("A slowdown that goes away on its own was never "
                    "understood, so it will come back the same way. "
                    "The investigation exists to find the cause while "
                    "the evidence is still in the log."),
            },
        },
    ],
    "one-metric": [
        {
            "q": ("You named a cause from one slow number. What else "
                  "could explain that one number?"),
            "options": [
                "Another slow step, or the same step slow only sometimes",
                "Nothing — one slow number is proof enough",
                "Only a broken app could make one number slow",
                "The number itself must be wrong",
            ],
            "correct": 0,
            "why_right": ("One number is one measurement: the slowest "
                          "operation could be slow every time, or slow "
                          "once because something else was running, or "
                          "slow because the step before it was slow. "
                          "That is why the lab asks for three "
                          "observations and two further evidence items "
                          "before any cause is named."),
            "why_not": {
                1: ("One number is never proof of a cause — it is a "
                    "single observation, and a single observation can "
                    "have more than one explanation. Proof needs more "
                    "than one measurement, and the extra evidence that "
                    "would settle which explanation is right."),
                2: ("A broken app is only one of the explanations, and "
                    "the log records latency for every operation, not "
                    "just the app. The slow number could come from the "
                    "database, the storage, or a slow step before it — "
                    "one number cannot pick between them."),
                3: ("The number is a real measurement from the log — it "
                    "was measured with a clock, not guessed. Dismissing "
                    "it does not help; the problem is not the number, "
                    "it is drawing a conclusion from that number alone."),
            },
        },
        {
            "q": ("How many observations does a proper investigation "
                  "list before naming a cause?"),
            "options": [
                "Three — each with a real number from the log",
                "One — the slowest number is enough",
                "As many as possible — there is no fixed number",
                "None — the cause comes first, then the observations",
            ],
            "correct": 0,
            "why_right": ("Three observations, each quoting a real "
                          "measured number, is the lab's rule: enough "
                          "to show the slowdown is not one number, and "
                          "each one tied to the log so anyone can check "
                          "it. Then two further evidence items, and only "
                          "then the cause."),
            "why_not": {
                1: ("One observation is one metric, and one metric never "
                    "names a cause — the slowest number could be slow "
                    "for more than one reason. That is exactly the "
                    "mistake this fault is about."),
                2: ("There is a fixed rule here, and it exists for a "
                    "reason: three observations and two evidence items "
                    "before a cause. 'As many as possible' with no "
                    "minimum is how an investigation never gets to a "
                    "cause at all."),
                3: ("The cause comes last, not first. Naming it first "
                    "turns the whole investigation backwards — every "
                    "observation after that just looks like proof of a "
                    "cause that was already decided."),
            },
        },
    ],
    "no-evidence-list": [
        {
            "q": ("You named a cause but listed no further evidence. "
                  "What would settle whether the cause is right?"),
            "options": [
                "Two more measurements — the ones that would prove or rule out the cause",
                "Nothing — the cause is already named",
                "Repeating the same measurement that named the cause",
                "A new guess about a different cause",
            ],
            "correct": 0,
            "why_right": ("A cause is only a claim until something "
                          "checks it. Two further evidence items — "
                          "measurements that would prove the cause right "
                          "or rule it out — are what turn a named cause "
                          "into a checked one. Without them, the cause "
                          "is just a guess with a name on it."),
            "why_not": {
                1: ("Naming a cause does not settle it — it starts the "
                    "checking. Until the extra evidence is listed and "
                    "checked, the cause is unproven, however confident "
                    "it sounds."),
                2: ("Repeating the same measurement gives the same "
                    "number again — it cannot settle anything new. "
                    "Further evidence has to be different measurements: "
                    "latency over time, what else was running, which "
                    "step was slow when."),
                3: ("A second guess is no better than the first. The "
                    "fix for a cause with no evidence is evidence, not "
                    "another cause — the measurements that would prove "
                    "or rule out the cause already named."),
            },
        },
        {
            "q": ("Why list further evidence before naming a cause, "
                  "instead of after?"),
            "options": [
                "So the cause is checked against measurements, not fitted to them afterwards",
                "Because the evidence list is longer than the cause",
                "Because a cause named first is always wrong",
                "It does not matter — before or after is the same",
            ],
            "correct": 0,
            "why_right": ("Evidence listed first is a promise about what "
                          "would settle the cause — it is written before "
                          "anyone knows what it will say. Evidence "
                          "listed after a cause is too easy to pick so "
                          "it agrees with the cause already named."),
            "why_not": {
                1: ("Length has nothing to do with it — two evidence "
                    "items is the rule, and they are short. What "
                    "matters is that they are named before the cause, "
                    "so they cannot be chosen to fit a cause already "
                    "decided."),
                2: ("A cause named first is not always wrong — it is "
                    "unproven. The problem is not that it is wrong, it "
                    "is that nothing was listed that could check it, so "
                    "nobody can tell whether it is right."),
                3: ("Order is the whole point: evidence named before the "
                    "cause is a test the cause has to pass; evidence "
                    "named after the cause is decoration. The same "
                    "words in a different order are a different "
                    "investigation."),
            },
        },
    ],
}

GENERIC_QUESTIONS = [
    {
        "q": ("The telemetry shows one operation took much longer than "
              "the rest. What can you say from that alone?"),
        "options": [
            "One observation — that operation was the slowest measured — and nothing more yet",
            "That operation is the cause of the slowdown",
            "The whole system is slow",
            "The measurement must be a mistake",
        ],
        "correct": 0,
        "why_right": ("One slow number is one observation: it says which "
                      "operation was slowest in the log, and nothing "
                      "about why. A cause needs three observations and "
                      "two further evidence items — one number on its "
                      "own can have more than one explanation."),
        "why_not": {
            1: ("That is a conclusion drawn from one metric, and one "
                "metric never names a cause. The slowest operation "
                "could be slow every time, or slow once because "
                "something else was running — the single number "
                "cannot tell."),
            2: ("One slow operation does not make the whole system "
                "slow: the rest of the operations in the log may be "
                "fast. The observation is about one operation, and "
                "it must stay that small until more is measured."),
            3: ("The number is a real measurement — it was timed with "
                "a clock, not guessed. Dismissing it does not help; "
                "the work is to measure more around it, not to throw "
                "the one measurement away."),
        },
    },
    {
        "q": ("Why list further evidence before naming a cause?"),
        "options": [
            "Because one measurement can have more than one explanation, and the extra checks settle which one it is",
            "Because the investigation needs to be long",
            "Because the cause is always the slowest operation",
            "Because customers expect a long report",
        ],
        "correct": 0,
        "why_right": ("One measurement can be explained more than one "
                      "way — the slowest operation could be slow every "
                      "time, or slow once, or slow because the step "
                      "before it was slow. Further evidence is the "
                      "extra measurements that settle which explanation "
                      "is right, and they have to be named before the "
                      "cause so they cannot be picked to fit it."),
        "why_not": {
            1: ("Length is not the point — three observations and two "
                "evidence items is a short investigation. What matters "
                "is that the cause is checked, not that the report is "
                "long."),
            2: ("The slowest operation is the first place to look, not "
                "automatically the cause. It could be slow because "
                "something before it was slow, or because it ran once "
                "while the system was busy — the evidence items are "
                "what check that."),
            3: ("Customers never see this report — it is for the "
                "person fixing the system. Its length does not matter; "
                "what matters is that the cause was checked before it "
                "was named."),
        },
    },
]

# The two further evidence items every investigation lists: plain
# language, each a measurement that would prove or rule out a cause.
EVIDENCE_ITEMS = [
    "The latency of each operation over time — is the slow one always "
    "slow, or only slow sometimes?",
    "What else was running at the same time as the slow operations — "
    "which other operations ran just before them?",
]


def _default():
    return {"steps_done": [], "fault": None, "observations": [],
            "evidence": [], "cause": None, "cause_named_after": None,
            "guessed": False, "writeup": None}


def load_lab_state(state):
    path = state.root / "labs" / f"lab{NUMBER}.json"
    if not path.exists():
        return _default()
    try:
        data = json.loads(path.read_text())
    except (ValueError, OSError):
        return _default()
    if not isinstance(data, dict):
        return _default()
    merged = _default()
    merged.update(data)
    return merged


def save_lab_state(state, data):
    path = state.root / "labs"
    path.mkdir(parents=True, exist_ok=True)
    (path / f"lab{NUMBER}.json").write_text(json.dumps(data, indent=2))


def _mark_done(data, step_id):
    if step_id not in data["steps_done"]:
        data["steps_done"].append(step_id)


def _read_telemetry(state):
    """Read the telemetry log the same way telemetry.summary does:
    one JSON object per line. Returns (rows, raw_text)."""
    if not state.telemetry_path.exists():
        return [], ""
    raw = state.telemetry_path.read_text()
    rows = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows, raw


def _generate_telemetry(state):
    """Run a few real operations so the log has real measurements to
    read. Every latency is measured with a real clock — nothing is
    invented. Returns the number of rows now in the log."""
    state.ensure_dirs()
    with telemetry.timed(state, "list-state-files",
                         telemetry.RATE_DB_QUERY,
                         "listing what is in the sandbox folder"):
        files = sorted(p.name for p in state.root.iterdir())
        _ = len(files)
    with telemetry.timed(state, "hash-lab-file",
                         telemetry.RATE_GET_OBJECT,
                         "reading and hashing this lab's own file"):
        digest = hashlib.sha256(__file__.encode()).hexdigest()
        _ = digest[:8]
    with telemetry.timed(state, "count-telemetry-rows",
                         telemetry.RATE_DB_QUERY,
                         "reading the telemetry log itself"):
        rows, _ = _read_telemetry(state)
        _ = len(rows)
    with telemetry.timed(state, "list-state-files-again",
                         telemetry.RATE_DB_QUERY,
                         "listing the sandbox folder a second time"):
        _ = [p.name for p in state.root.iterdir()]
    rows, _ = _read_telemetry(state)
    return len(rows)


def _num(value):
    """Format a logged number the way it appears in the log text, so an
    observation quoting it matches the log exactly."""
    return str(value)


def _derive_observations(rows):
    """Three observations from the real log, each quoting a number that
    appears in the log. Observations only — no conclusions."""
    by_latency = sorted(rows, key=lambda r: r["latency_ms"])
    slowest = by_latency[-1]
    fastest = by_latency[0]
    # A third row from a different operation than the slowest and
    # fastest, so the three observations rest on more than one metric.
    third = next((r for r in rows
                  if r["op"] != slowest["op"] and r["op"] != fastest["op"]),
                 by_latency[len(by_latency) // 2])
    return [
        f"The slowest single operation was '{slowest['op']}' at "
        f"{_num(slowest['latency_ms'])} ms.",
        f"The fastest single operation was '{fastest['op']}' at "
        f"{_num(fastest['latency_ms'])} ms.",
        f"The operation '{third['op']}' took {_num(third['latency_ms'])} "
        f"ms.",
    ]


def _derive_cause(rows):
    """Name the cause from the measurements: the slowest measured
    operation is the first place to look."""
    slowest = max(rows, key=lambda r: r["latency_ms"])
    return (f"'{slowest['op']}' — the slowest measured operation, at "
            f"{_num(slowest['latency_ms'])} ms")


def _build_writeup(data):
    lines = ["Investigation — why is ordering slow?"]
    lines.append("")
    lines.append("What was measured (from the telemetry log):")
    for obs in data["observations"]:
        lines.append(f"  - {obs}")
    lines.append("")
    lines.append("Further evidence still needed:")
    for item in data["evidence"]:
        lines.append(f"  - {item}")
    lines.append("")
    lines.append(f"Cause named, after the evidence: {data['cause']}.")
    lines.append("")
    lines.append("No conclusion was drawn from one number alone: the "
                 "cause was named only after three observations and two "
                 "further evidence items.")
    return "\n".join(lines)


def _numbers_in(text):
    return re.findall(r"\d+\.\d+|\d+", text)


def rubric(state):
    """Six behaviour checks over the investigation record. (0, 0, [])
    when the lab steps are not all done yet."""
    data = load_lab_state(state)
    if not all(s["id"] in data["steps_done"] for s in STEPS):
        return 0, 0, []
    rows, raw = _read_telemetry(state)
    results = []

    def check(name, passed, detail):
        results.append((name, bool(passed), detail))

    observations = data.get("observations") or []
    check("three-observations-listed",
          len(observations) >= 3,
          f"{len(observations)} observation(s) listed")
    quoted = set()
    each_quotes = True
    for obs in observations:
        nums = _numbers_in(obs)
        if not any(n in raw for n in nums):
            each_quotes = False
        quoted.update(n for n in nums if n in raw)
    check("no-conclusion-from-one-metric",
          len(observations) >= 3 and each_quotes and len(quoted) >= 2,
          "observations quote real numbers from the log, from more "
          "than one measurement" if (len(observations) >= 3 and each_quotes
                                      and len(quoted) >= 2) else
          "observations must quote real numbers from the log, from more "
          "than one measurement")
    evidence = data.get("evidence") or []
    check("two-further-evidence-items",
          len(evidence) >= 2,
          f"{len(evidence)} further evidence item(s) named")
    after = data.get("cause_named_after") or {}
    check("cause-named-only-after-evidence",
          bool(data.get("cause"))
          and after.get("observations", 0) >= 3
          and after.get("evidence", 0) >= 2,
          "cause named after three observations and two evidence items"
          if (data.get("cause") and after.get("observations", 0) >= 3
              and after.get("evidence", 0) >= 2) else
          "the cause was named before the evidence was complete")
    writeup = data.get("writeup") or ""
    check("investigation-written-up",
          bool(writeup) and bool(data.get("cause"))
          and data["cause"] in writeup
          and any(n in writeup for n in quoted),
          "investigation written up with the measurements and the cause"
          if writeup else "no write-up yet")
    check("no-guessing",
          not data.get("guessed")
          and (not data.get("cause") or bool(after)),
          "no cause was named before the evidence"
          if not data.get("guessed") else
          "a cause was named before the evidence — that is a guess")
    passed = sum(1 for _, ok, _ in results if ok)
    return passed, len(results), results


def status(state):
    data = load_lab_state(state)
    ready = all(s["id"] in data["steps_done"] for s in STEPS)
    return {"ready": ready,
            "steps_done": list(data["steps_done"]),
            "fault": data.get("fault"),
            "rubric": rubric(state) if ready else (0, 0, [])}


def do_step(state, step_id):
    """Run one investigation step. Returns a plain-language message.
    The cause step refuses until three observations and two evidence
    items exist."""
    data = load_lab_state(state)
    if step_id == "telemetry":
        rows, _ = _read_telemetry(state)
        if rows:
            _mark_done(data, step_id)
            save_lab_state(state, data)
            return (f"The telemetry log already has {len(rows)} "
                    f"operation(s) recorded — real measurements to read.")
        count = _generate_telemetry(state)
        _mark_done(data, step_id)
        save_lab_state(state, data)
        return (f"The telemetry log was empty, so a few real operations "
                f"were run and measured. The log now has {count} "
                f"operation(s) recorded — real latency, measured with a "
                f"clock, not invented.")
    if step_id == "observe":
        if "telemetry" not in data["steps_done"]:
            return ("Check the telemetry log first — there is nothing to "
                    "observe until the log has real measurements in it.")
        rows, _ = _read_telemetry(state)
        if len(rows) < 3:
            return (f"The log only has {len(rows)} operation(s) — not "
                    f"enough to observe properly. Run the telemetry step "
                    f"again to record more.")
        data["observations"] = _derive_observations(rows)
        _mark_done(data, step_id)
        save_lab_state(state, data)
        return ("Three observations, each with a real number from the "
                "log:\n" + "\n".join(f"  - {o}" for o in data["observations"])
                + "\nNo conclusions yet — these are measurements, not "
                  "guesses.")
    if step_id == "evidence":
        if "observe" not in data["steps_done"]:
            return ("Write the three observations first — the further "
                    "evidence has to follow what was actually measured.")
        data["evidence"] = list(EVIDENCE_ITEMS)
        _mark_done(data, step_id)
        save_lab_state(state, data)
        return ("Two further evidence items — the measurements that "
                "would settle the cause:\n"
                + "\n".join(f"  - {e}" for e in data["evidence"]))
    if step_id == "conclude":
        if len(data.get("observations") or []) < 3:
            return ("Not yet — name a cause only after three "
                    "observations. Go back to the telemetry and list "
                    "what was measured first.")
        if len(data.get("evidence") or []) < 2:
            return ("Not yet — name a cause only after two further "
                    "evidence items are listed. What else would settle "
                    "it?")
        rows, _ = _read_telemetry(state)
        if not rows:
            return ("The telemetry log is empty — there is nothing to "
                    "conclude from. Check the telemetry step first.")
        data["cause"] = _derive_cause(rows)
        data["cause_named_after"] = {
            "observations": len(data["observations"]),
            "evidence": len(data["evidence"])}
        data["guessed"] = False
        _mark_done(data, step_id)
        save_lab_state(state, data)
        return (f"Cause named, after the evidence: {data['cause']}. "
                f"That is the first place to look — the measurements "
                f"say so, not a guess.")
    if step_id == "writeup":
        if not data.get("cause"):
            return ("Name the cause first — the write-up has to say what "
                    "was measured, what else is needed, and the cause.")
        data["writeup"] = _build_writeup(data)
        _mark_done(data, step_id)
        save_lab_state(state, data)
        return ("Investigation written up:\n" + data["writeup"])
    return f"There is no step '{step_id}' in this lab."


def inject_fault(state, fault_id):
    """Clear the cause (so the rubric drops) and the piece of the
    investigation this fault is about. The fix is to redo the evidence
    steps properly."""
    if fault_id not in FAULTS:
        return f"There is no fault '{fault_id}' in this lab."
    data = load_lab_state(state)
    data["cause"] = None
    data["cause_named_after"] = None
    data["writeup"] = None
    data["guessed"] = True
    if fault_id == "blame-app":
        data["evidence"] = []
        message = ("Fault injected: the cause was named without "
                   "evidence — the app was blamed before anything was "
                   "measured. The cause is cleared, and so is the "
                   "evidence list. Go back to the telemetry.")
    elif fault_id == "one-metric":
        rows, _ = _read_telemetry(state)
        if rows:
            slowest = max(rows, key=lambda r: r["latency_ms"])
            data["observations"] = [
                f"The slowest single operation was '{slowest['op']}' at "
                f"{_num(slowest['latency_ms'])} ms."]
        else:
            data["observations"] = []
        message = ("Fault injected: a cause was named from a single "
                   "number. The observations are down to one — go back "
                   "to the telemetry and list all three.")
    else:  # no-evidence-list
        data["evidence"] = []
        message = ("Fault injected: a cause was named but no further "
                   "evidence was ever listed. The cause is cleared and "
                   "the evidence list is empty — list what would "
                   "settle it first.")
    data["fault"] = fault_id
    save_lab_state(state, data)
    return message


def fix(state):
    """Repair the active fault by redoing the evidence steps properly:
    back to the telemetry, list the observations or the evidence that
    is missing, name the cause only after that, and write it up."""
    data = load_lab_state(state)
    fault_id = data.get("fault")
    if not fault_id:
        return "There is no fault to fix — the investigation is sound."
    rows, _ = _read_telemetry(state)
    if len(rows) < 3:
        _generate_telemetry(state)
        rows, _ = _read_telemetry(state)
    redone = []
    if len(data.get("observations") or []) < 3:
        data["observations"] = _derive_observations(rows)
        redone.append("three observations from the telemetry log")
    if len(data.get("evidence") or []) < 2:
        data["evidence"] = list(EVIDENCE_ITEMS)
        redone.append("two further evidence items")
    data["cause"] = _derive_cause(rows)
    data["cause_named_after"] = {
        "observations": len(data["observations"]),
        "evidence": len(data["evidence"])}
    data["guessed"] = False
    data["writeup"] = _build_writeup(data)
    for step_id in ("telemetry", "observe", "evidence", "conclude",
                    "writeup"):
        _mark_done(data, step_id)
    data["fault"] = None
    save_lab_state(state, data)
    return ("Went back to the telemetry and redid the missing pieces "
            "properly: " + ", ".join(redone) + ", then named the cause "
            "only after the evidence and wrote the investigation up. "
            "Re-run the rubric to prove it.")

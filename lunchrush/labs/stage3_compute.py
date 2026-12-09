"""Compute lab: run the same job three ways, compare, defend.

The app exists now — the storage lab built what it writes to — but
nothing runs it. Somebody has to keep the app awake so it can answer
when a customer asks. There are three ways to run it:

- always-on — a whole machine you rent and leave on. Always ready,
  but you pay even when nobody orders.
- container — the app packed with everything it needs. A small
  start-up, a small idle cost.
- serverless — a function that runs only when asked. You pay per use,
  but the first run waits for a cold start, and a timeout cuts a
  runaway job off.

The student registers one function, runs the SAME ordering job three
ways, reads the real latency and simulated cost side by side, and
writes a defence that names what was given up. The numbers come from
the shared compute service (``lunchrush/compute.py``): latency is real
measured local latency, cost is labelled simulated.

Lab state:

    {"steps_done": [...],
     "function": "order-app" | None,
     "runs": {"always-on": job, "container": job, "serverless": job},
     "probe": {"name", "work_ms", "timeout_ms", "status", "latency_ms"} | None,
     "timeout_enabled": True,
     "defence": str | None,
     "defence_choice": str | None,
     "fault": fault_id | None}

The timeout probe is a real run: 200 ms of work against a 50 ms
timeout. With timeouts on, the job is cut off and reported as
``timeout``; with the timeout-disabled fault, the same job runs to
completion and the probe proves nothing stops it.
"""

import json

from .. import compute

NUMBER = 3
SLUG = "compute"
TITLE = "Compute"

JOB_NAME = "order-job"
JOB_WORK_MS = 30
JOB_TIMEOUT_MS = 500
PROBE_WORK_MS = 200
PROBE_TIMEOUT_MS = 50
PROBE_NO_TIMEOUT_MS = 10000

EASE_IN = (
    "Your app needs somewhere to run. There are three ways to run it: a "
    "machine that stays on all the time, a packed-up container, or a "
    "function that only runs when someone asks. They differ in two things "
    "you can measure: how long the same job takes, and what it costs "
    "(simulated). In this lab you run one ordering job all three ways, "
    "compare the real numbers, and defend your pick — including what you "
    "give up for it."
)

# What runs here: mixed — real timings of real work, simulated machines.
LABEL = ("Mixed — the timings are real measurements of real work on this "
         "computer, but the machines, containers, functions, cold starts, "
         "and costs are simulated.")

# Per-step labels. There is no separate "probe" step: the timeout probe
# runs inside "run-three", so both its labels sit on that step.
STEP_LABELS = {
    "register": ("Simulated — no machine, container, or function is "
                 "created; only a name is recorded."),
    "run-three": [
        "Real timing of simulated work — the job is a short pause, "
        "the clock is real.",
        "Simulated timeout — the status is worked out from two numbers, "
        "not by stopping a running job.",
    ],
}

STEPS = [
    {"id": "register",
     "title": "Register one function",
     "image": "compute_decision",
     "image_alt": "Three ways to run the app on the bench — server, lightning, containers",
     "blurb": "Give the ordering app a name so the runner knows what to run.",
     "button": "Register the function"},
    {"id": "run-three",
     "title": "Run the same job three ways",
     "image": "compute_right",
     "image_alt": "The app running — the choice made, the workbench live",
     "blurb": "Run the ordering job once as always-on, once as a container, once as serverless — same job, three ways.",
     "button": "Run the job three ways"},
    {"id": "compare",
     "title": "Read the comparison",
     "image": "compute_bill",
     "image_alt": "The bill, long and late at night — what the always-on machine really costs",
     "blurb": "Look at the real latency and simulated cost side by side, for the same job.",
     "button": "Show the comparison"},
    {"id": "defend",
     "title": "Write your defence",
     "image": "capstone_tradeoff",
     "image_alt": "The scales — weighing what you give up for what you pick",
     "blurb": "Pick one way to run the app and say what you give up for it — in your own words, from the numbers.",
     "button": "Write the defence"},
]

FAULTS = {
    "timeout-disabled": {
        "label": "Timeout off",
        "blurb": "A slow job runs with no timeout — nothing stops it.",
    },
    "bill-surprise": {
        "label": "Bill surprise",
        "blurb": "The always-on machine was costed as if it were free.",
    },
    "no-comparison": {
        "label": "Defence without numbers",
        "blurb": "A defence was written with no measurements behind it.",
    },
}


def _lab_path(state):
    return state.root / "labs" / "lab3.json"


def _default_state():
    return {"steps_done": [], "function": None, "runs": {}, "probe": None,
            "timeout_enabled": True, "defence": None,
            "defence_choice": None, "fault": None}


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


def _mark_done(data, step_id):
    if step_id not in data["steps_done"]:
        data["steps_done"].append(step_id)


def _run_probe(state, data):
    """The timeout probe, run for real: 200 ms of work against a 50 ms
    timeout. With timeouts on, the job is cut off (status ``timeout``);
    with them off, it runs to completion (status ``ok``) — which is the
    proof that nothing stops it."""
    timeout = PROBE_TIMEOUT_MS if data.get("timeout_enabled", True) \
        else PROBE_NO_TIMEOUT_MS
    job = compute.run_job(state, "probe-timeout", PROBE_WORK_MS, timeout,
                          mode="serverless")
    data["probe"] = {"name": job["name"], "work_ms": PROBE_WORK_MS,
                     "timeout_ms": timeout, "status": job["status"],
                     "latency_ms": job["latency_ms"]}
    return job


def comparison_text(state):
    """Latency and simulated cost, side by side, for the same job."""
    data = load_lab_state(state)
    runs = data.get("runs") or {}
    if not runs:
        return "No runs yet — run the same job three ways first."
    lines = [f"Same job ({JOB_NAME}) run three ways — real local latency, "
             "simulated cost:"]
    for mode in compute.MODES:
        job = runs.get(mode)
        if not job:
            lines.append(f"  {mode}: not run yet")
            continue
        lines.append(f"  {mode}: latency {job['latency_ms']:.2f} ms, "
                     f"simulated cost ${job['cost_usd_simulated']:.8f}, "
                     f"status {job['status']}")
    return "\n".join(lines)


def _defence_from_numbers(state, data):
    """A defence written from the measured numbers: pick the cheapest
    way to run the job, and name what it gives up. The numbers are the
    real ones recorded in the lab state."""
    runs = data.get("runs") or {}
    if len(runs) < 3:
        return None
    cheapest = min(runs, key=lambda m: runs[m]["cost_usd_simulated"])
    slowest = max(runs, key=lambda m: runs[m]["latency_ms"])
    give_up = {
        "serverless": ("instant starts — the first run waits for a cold "
                       "start, and a slow job gets cut off by the timeout"),
        "always-on": ("paying only when someone orders — the machine costs "
                      "money all month, idle or not"),
        "container": ("the simplest setup — a container has to be packed "
                      "and started before it can answer"),
    }[cheapest]
    defence = (
        f"I choose {cheapest} for the ordering job. It cost "
        f"${runs[cheapest]['cost_usd_simulated']:.8f} (simulated) against "
        f"${runs['always-on']['cost_usd_simulated']:.8f} (simulated) for "
        f"always-on, and the same job took "
        f"{runs[cheapest]['latency_ms']:.2f} ms against "
        f"{runs[slowest]['latency_ms']:.2f} ms for the slowest way, "
        f"{slowest}. What I give up: {give_up}."
    )
    return defence


def write_defence(state, choice, tradeoff):
    """Write the defence from the numbers. ``choice`` is one of the
    three modes; ``tradeoff`` is what the student gives up for it, in
    their own words. Returns a message for the student."""
    if choice not in compute.MODES:
        raise ValueError(f"Unknown choice {choice!r} — pick one of: "
                         f"{', '.join(compute.MODES)}.")
    tradeoff = (tradeoff or "").strip()
    if not tradeoff:
        raise ValueError("The defence needs a trade-off — say what you give up for this choice.")
    data = load_lab_state(state)
    defence = (f"I choose {choice} for the ordering job. "
               f"What I give up: {tradeoff}.")
    data["defence"] = defence
    data["defence_choice"] = choice
    _mark_done(data, "defend")
    save_lab_state(state, data)
    return f"Defence recorded:\n{defence}"


def rubric(state):
    """Run the six checks. Returns (passed, total, results) with results
    as (name, ok, detail). Returns (0, 0, []) when the lab has not been
    started yet (no function registered)."""
    data = load_lab_state(state)
    if not data.get("function"):
        return 0, 0, []
    results = []

    def check(name, passed, detail):
        results.append((name, bool(passed), detail))

    runs = data.get("runs") or {}
    ok_runs = [job for job in runs.values()
               if job.get("status") == "ok" and job.get("latency_ms", 0) > 0]
    check("function-runs-and-returns",
          len(ok_runs) >= 1 and data.get("function") is not None,
          f"function {data.get('function')!r}: {len(ok_runs)} job(s) ran and returned"
          if ok_runs else "no job has run and returned yet")

    probe = data.get("probe")
    if probe is None:
        check("timeout-enforced", False,
              "no timeout probe recorded yet — run the job three ways")
    elif not data.get("timeout_enabled", True):
        check("timeout-enforced", False,
              f"timeout is off: a {probe['work_ms']} ms job against a "
              f"{PROBE_TIMEOUT_MS} ms timeout ran to completion "
              f"({probe['status']}) instead of being cut off")
    else:
        check("timeout-enforced", probe.get("status") == "timeout",
              f"probe: {probe['work_ms']} ms of work, "
              f"{probe['timeout_ms']} ms timeout → {probe.get('status')} "
              f"in {probe.get('latency_ms')} ms"
              if probe.get("status") == "timeout"
              else f"probe did not time out: {probe}")

    missing_latency = [m for m in compute.MODES
                       if not runs.get(m) or runs[m].get("latency_ms", 0) <= 0]
    check("latency-reported-each-mode", not missing_latency,
          "latency reported for always-on, container, serverless"
          if not missing_latency
          else f"latency missing for: {', '.join(missing_latency)}")

    missing_cost = [m for m in compute.MODES
                    if not runs.get(m)
                    or runs[m].get("cost_usd_simulated", 0) <= 0]
    check("simulated-cost-reported-each-mode", not missing_cost,
          "simulated cost reported for always-on, container, serverless"
          if not missing_cost
          else f"simulated cost missing or zero for: {', '.join(missing_cost)}"
               + (" — an always-on machine costed as free is not a real cost"
                  if "always-on" in missing_cost else ""))

    same_job = (len(runs) == 3
                and all(job.get("name") == JOB_NAME for job in runs.values()))
    check("three-modes-compared-same-job",
          same_job and "compare" in data["steps_done"],
          "same ordering job compared across all three modes"
          if same_job and "compare" in data["steps_done"]
          else "the three modes have not been compared on the same job yet")

    defence = data.get("defence") or ""
    choice = data.get("defence_choice") or ""
    has_tradeoff = ("give up" in defence.lower()
                    or "trade-off" in defence.lower()
                    or "tradeoff" in defence.lower())
    check("choice-defended-with-tradeoff",
          bool(defence) and bool(choice) and has_tradeoff,
          f"defended {choice!r} with a trade-off"
          if defence and choice and has_tradeoff
          else "no defence yet, or the defence names no trade-off — "
               "say what was given up")

    passed = sum(1 for _, ok, _ in results if ok)
    return passed, len(results), results


def status(state):
    """{"ready", "steps_done", "fault", "rubric"} for the lab page."""
    data = load_lab_state(state)
    ready = data.get("function") is not None
    passed, total, results = rubric(state) if ready else (0, 0, [])
    return {"ready": ready, "steps_done": list(data["steps_done"]),
            "fault": data.get("fault"),
            "rubric": (passed, total, results)}


def do_step(state, step_id, text=None):
    """Do one lab step. Returns a message for the student.

    ``text`` is only used by ``register`` (the function name, default
    ``"order-app"``) and by ``defend`` (the defence text, or a
    ``{"choice": ..., "tradeoff": ...}`` dict).
    """
    data = load_lab_state(state)
    if step_id == "register":
        name = (text.strip() if isinstance(text, str) and text.strip()
                else "order-app")
        compute.provision_pool(state, 1)
        data["function"] = name
        _mark_done(data, "register")
        save_lab_state(state, data)
        return (f"Function registered: {name}. The compute pool is ready "
                "with 1 instance — now run the ordering job three ways.")
    if step_id == "run-three":
        if not data.get("function"):
            return "Register the function first — nothing to run yet."
        runs = {}
        for mode in compute.MODES:
            runs[mode] = compute.run_job(state, JOB_NAME, JOB_WORK_MS,
                                         JOB_TIMEOUT_MS, mode=mode)
        data["runs"] = runs
        _run_probe(state, data)
        _mark_done(data, "run-three")
        save_lab_state(state, data)
        lines = ["Ran the same ordering job three ways:"]
        for mode in compute.MODES:
            job = runs[mode]
            lines.append(f"  {mode}: {job['latency_ms']:.2f} ms, simulated "
                         f"cost ${job['cost_usd_simulated']:.8f} "
                         f"({job['status']})")
        probe = data["probe"]
        lines.append(f"Timeout probe: {probe['work_ms']} ms of work, "
                     f"{probe['timeout_ms']} ms timeout → {probe['status']}.")
        return "\n".join(lines)
    if step_id == "compare":
        if not data.get("runs"):
            return "Nothing to compare yet — run the job three ways first."
        _mark_done(data, "compare")
        save_lab_state(state, data)
        return comparison_text(state)
    if step_id == "defend":
        if isinstance(text, dict):
            return write_defence(state, text.get("choice"),
                                 text.get("tradeoff"))
        if isinstance(text, str) and text.strip():
            data["defence"] = text.strip()
            for mode in compute.MODES:
                if mode in text.lower():
                    data["defence_choice"] = mode
                    break
            _mark_done(data, "defend")
            save_lab_state(state, data)
            return f"Defence recorded:\n{text.strip()}"
        return ("No defence written yet. Write one from the numbers — pick "
                "a mode and say what you give up for it:\n"
                "  write_defence(state, choice='serverless', "
                "tradeoff='instant starts — the first run waits for a cold start')")
    raise ValueError(f"Unknown step {step_id!r} — steps are: "
                     f"{', '.join(s['id'] for s in STEPS)}.")


def inject_fault(state, fault_id):
    """Break the lab on purpose, for the tutor / fix cycle."""
    if fault_id not in FAULTS:
        raise ValueError(f"Unknown fault {fault_id!r} — faults are: "
                         f"{', '.join(FAULTS)}.")
    data = load_lab_state(state)
    if data.get("fault"):
        return f"A fault is already active: {data['fault']}. Fix it first."
    if not data.get("function"):
        return "Register the function first, then inject a fault to break it."
    if fault_id == "timeout-disabled":
        data["timeout_enabled"] = False
        _run_probe(state, data)  # real run, no timeout: proves nothing stops it
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: timeout-disabled. The timeout is off — a "
                "slow job now runs to completion instead of being cut off.")
    if fault_id == "bill-surprise":
        if not data.get("runs"):
            return "Run the job three ways first, then inject a fault to break it."
        job = dict(data["runs"]["always-on"])
        job["cost_usd_simulated"] = 0.0
        job["cost_note"] = "billed as free — idle time not charged"
        data["runs"]["always-on"] = job
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: bill-surprise. The always-on machine is "
                "now costed as if it were free — its idle time is not "
                "charged at all.")
    if fault_id == "no-comparison":
        data["defence"] = "Serverless is the best."
        data["defence_choice"] = "serverless"
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: no-comparison. The defence now says "
                "'Serverless is the best.' — no numbers, no trade-off.")
    return f"Fault {fault_id!r} not handled."


def fix(state):
    """Repair the active fault, then re-run the rubric. The repair is
    the honest one for each fault: turn the timeout back on and re-run
    the probe, re-run the always-on mode so its cost is measured again,
    or re-write the defence from the numbers."""
    data = load_lab_state(state)
    fault = data.get("fault")
    if not fault:
        return "No fault is active — nothing to fix."
    if fault == "timeout-disabled":
        data["timeout_enabled"] = True
        _run_probe(state, data)
        data["fault"] = None
        save_lab_state(state, data)
        passed, total, _ = rubric(state)
        return ("Fixed: the timeout is back on — the probe job was cut off "
                f"again. Rubric now: {passed}/{total}.")
    if fault == "bill-surprise":
        job = compute.run_job(state, JOB_NAME, JOB_WORK_MS, JOB_TIMEOUT_MS,
                              mode="always-on")
        data["runs"]["always-on"] = job
        data["fault"] = None
        save_lab_state(state, data)
        passed, total, _ = rubric(state)
        return ("Fixed: the always-on mode was re-run, and its cost is "
                f"measured again: simulated "
                f"${job['cost_usd_simulated']:.8f}. Rubric now: {passed}/{total}.")
    if fault == "no-comparison":
        if len(data.get("runs") or {}) < 3:
            for mode in compute.MODES:
                data["runs"][mode] = compute.run_job(
                    state, JOB_NAME, JOB_WORK_MS, JOB_TIMEOUT_MS, mode=mode)
            _run_probe(state, data)
        defence = _defence_from_numbers(state, data)
        if defence is None:
            return "Could not re-write the defence — run the job three ways first."
        data["defence"] = defence
        data["defence_choice"] = min(
            data["runs"], key=lambda m: data["runs"][m]["cost_usd_simulated"])
        data["fault"] = None
        save_lab_state(state, data)
        passed, total, _ = rubric(state)
        return ("Fixed: the defence was re-written from the numbers:\n"
                f"{defence}\nRubric now: {passed}/{total}.")
    data["fault"] = None
    save_lab_state(state, data)
    return f"Fault {fault!r} cleared."


TUTOR_QUESTIONS = {
    "timeout-disabled": [
        {
            "q": ("A slow job runs with no timeout. What stops a job that "
                  "never finishes?"),
            "options": [
                "Nothing — that is the problem. A timeout is the limit that cuts a runaway job off",
                "The job stops itself when it gets bored",
                "The customer cancels it from their phone",
                "The bill stops it — it gets too expensive to continue",
            ],
            "correct": 0,
            "why_right": ("A job with no timeout has nothing watching it. "
                          "The timeout is the limit you set in advance: "
                          "if the job runs past it, it is cut off. The "
                          "probe proved it — 200 ms of work against a "
                          "50 ms timeout ran to completion, because the "
                          "timeout was off."),
            "why_not": {
                1: ("A job does not get bored — it does what it was told "
                    "to do until something stops it. With no timeout, "
                    "there is nothing to stop it, so it keeps going "
                    "for as long as the work takes, however long that is."),
                2: ("The customer has no way to reach into the runner and "
                    "stop a job. The customer only sees that their "
                    "order never comes back. Stopping a runaway job is "
                    "the runner's job, and the runner's tool for it is "
                    "the timeout."),
                3: ("A bill arrives after the fact — it does not stop "
                    "anything while it is happening. And the bill here "
                    "is simulated anyway. Cost is a reason to want a "
                    "timeout, not a thing that enforces one."),
            },
        },
        {
            "q": ("The probe job was given 200 ms of work and a 50 ms "
                  "timeout, and it ran to completion. What does that tell "
                  "you?"),
            "options": [
                "The timeout is not working — the job should have been cut off at 50 ms",
                "The job was too small to need a timeout",
                "The timeout only applies to fast jobs",
                "The job finished early, before 50 ms",
            ],
            "correct": 0,
            "why_right": ("200 ms of work against a 50 ms timeout must end "
                          "in a cut-off at 50 ms — that is what a timeout "
                          "is. The probe ran to completion, so the "
                          "timeout is not being enforced at all."),
            "why_not": {
                1: ("200 ms of work is not small — it is four times the "
                    "timeout. A timeout exists precisely for jobs like "
                    "this one, the ones that run long. Size is not the "
                    "reason it was not cut off."),
                2: ("A timeout applies to every job, fast or slow — it is "
                    "a limit, not a speed filter. A fast job finishes "
                    "before the limit and never notices it; a slow job "
                    "hits it and gets cut off. This job was slow, and "
                    "it was not cut off."),
                3: ("The job had 200 ms of work to do — it cannot have "
                    "finished before 50 ms. It ran to completion "
                    "because nothing cut it off, not because it was "
                    "quick."),
            },
        },
    ],
    "bill-surprise": [
        {
            "q": ("The always-on machine was costed as if it were free. "
                  "What do you pay for an always-on machine when nobody "
                  "orders?"),
            "options": [
                "You still pay — it stays on all month, idle or not",
                "Nothing — no orders means no cost",
                "Only the electricity for your own laptop",
                "Half price, because it is idle",
            ],
            "correct": 0,
            "why_right": ("Always-on means the machine is rented and left "
                          "running. Rent is charged for the time the "
                          "machine exists, not for the orders it handles "
                          "— so a quiet month costs nearly as much as a "
                          "busy one. That is the bill surprise the story "
                          "warned about."),
            "why_not": {
                1: ("No orders means no work, not no cost. The machine is "
                    "still there, still on, still rented. Paying only "
                    "when someone orders is what serverless does — "
                    "always-on is the opposite of that."),
                2: ("Your own laptop is not the machine being rented. The "
                    "always-on machine is a rented computer that stays "
                    "on in the cloud — its cost has nothing to do with "
                    "your laptop's electricity."),
                3: ("There is no half price for idle. The machine costs "
                    "the same whether it handles a hundred orders or "
                    "none — idle time is charged at the full rate, "
                    "which is exactly why the bill surprises people."),
            },
        },
        {
            "q": ("The bill for the always-on machine is much bigger than "
                  "expected. What was given up by choosing always-on?"),
            "options": [
                "Paying only when someone orders — always-on charges for idle time too",
                "Speed — always-on is the slowest way to run a job",
                "Reliability — always-on machines stop when idle",
                "Nothing — always-on has no downside",
            ],
            "correct": 0,
            "why_right": ("Every choice gives something up, and always-on "
                          "gives up pay-per-use. You gain a machine that "
                          "is always ready, and you give up the chance to "
                          "pay nothing when nobody orders. The comparison "
                          "shows it: always-on costs the most when the "
                          "job is the same."),
            "why_not": {
                1: ("Always-on is the fastest way in the comparison — it "
                    "has no cold start, because it is already awake. "
                    "Speed is what always-on gains, not what it gives "
                    "up."),
                2: ("Always-on machines do not stop when idle — staying on "
                    "is the whole point. Reliability is what always-on "
                    "is good at; the downside is the bill, not the "
                    "uptime."),
                3: ("Every choice has a downside — that is why the "
                    "defence has to name a trade-off. Always-on's "
                    "downside is the one on the bill: you pay for idle "
                    "time as well as busy time."),
            },
        },
    ],
    "no-comparison": [
        {
            "q": ("A defence was written with no measurements behind it. "
                  "Why is a defence without numbers not enough?"),
            "options": [
                "The numbers are the evidence — without them the choice is a guess, not a defence",
                "Numbers make the defence longer",
                "The rubric counts numbers, not words",
                "A defence without numbers is still fine if it sounds confident",
            ],
            "correct": 0,
            "why_right": ("A defence says 'I chose this because…' — and "
                          "the 'because' has to be something measured. "
                          "'Serverless is the best' is an opinion; "
                          "'serverless cost this much and took this long "
                          "on the same job' is evidence. The comparison "
                          "is what turns a guess into a defence."),
            "why_not": {
                1: ("Length is not the point — a short defence with real "
                    "numbers beats a long one with none. The rubric "
                    "does not count words; it checks whether the choice "
                    "is backed by measurements."),
                2: ("The rubric checks behaviour, not arithmetic. It "
                    "asks whether the same job was measured three ways "
                    "and whether the defence names a trade-off — the "
                    "numbers matter because they are the evidence, not "
                    "because the rubric likes counting."),
                3: ("Confidence is not evidence. A confident guess is "
                    "still a guess, and it falls apart the moment "
                    "someone asks 'what did the numbers say?' The "
                    "defence has to survive that question."),
            },
        },
        {
            "q": ("You ran the same ordering job three ways. What makes "
                  "the comparison fair?"),
            "options": [
                "The job is the same every time — only the way it runs changes",
                "Each way runs a different job",
                "The fastest way runs first",
                "The cheapest way is tested twice",
            ],
            "correct": 0,
            "why_right": ("A fair comparison changes one thing at a time. "
                          "The job — the same ordering job, the same "
                          "work — stays fixed, and only the way it runs "
                          "changes. Then any difference in latency or "
                          "cost belongs to the way it runs, not to the job."),
            "why_not": {
                1: ("Different jobs would make the comparison meaningless "
                    "— a fast time might mean an easy job, not a good "
                    "way of running it. The whole point is the same "
                    "job, three ways."),
                2: ("Order does not matter here — each run is measured on "
                    "its own clock. Running the fastest way first "
                    "would not make it faster, and it would not make "
                    "the comparison any fairer."),
                3: ("Testing one way twice does not make it cheaper — it "
                    "just repeats the same measurement. Fairness comes "
                    "from the job being the same, not from counting one "
                    "way twice."),
            },
        },
    ],
}

GENERIC_QUESTIONS = [
    {
        "q": ("The rubric is green. The same job took longer as serverless "
              "on its first run than as always-on. Why?"),
        "options": [
            "Cold start — the first serverless run waits while the function wakes up",
            "Serverless is always slower than always-on",
            "The job was bigger the second time",
            "Always-on skips the work",
        ],
        "correct": 0,
        "why_right": ("The first serverless run pays a cold start: the "
                      "function has to wake up before it can do the "
                      "work, and those extra milliseconds are measured. "
                      "The next serverless run is already warm, so it "
                      "does not pay it again — only the first run does."),
        "why_not": {
            1: ("Serverless is not always slower — only the first run "
                "pays the cold start. A warm serverless run does the "
                "same work in about the same time. 'Always' is doing "
                "too much work in that answer."),
            2: ("The job was the same every time — the same ordering job, "
                "the same work. The difference was not the job; it was "
                "the first run waiting for the function to wake up."),
            3: ("Always-on does the same work — it just skips the "
                "waking-up, because it never went to sleep. Nothing "
                "skips the work itself; the difference is only the "
                "start-up."),
        },
    },
    {
        "q": ("Your traffic is spiky — quiet most of the day, then a rush. "
              "Which way of running the app fits, and what do you give up?"),
        "options": [
            "Serverless — you pay per use, and you give up instant starts on the first run",
            "Always-on — you pay per use, and you give up nothing",
            "A container — it is free when idle",
            "None of them — spiky traffic cannot be served",
        ],
        "correct": 0,
        "why_right": ("Spiky traffic means long quiet stretches, and "
                      "serverless charges nothing for quiet — you pay "
                      "only when an order arrives. The price is the cold "
                      "start: the first run after a quiet stretch waits "
                      "for the function to wake up."),
        "why_not": {
            1: ("Always-on never pays per use — it charges all month, "
                "quiet or busy. And it does give something up: the "
                "chance to pay nothing when nobody orders. An answer "
                "that claims 'nothing' given up is not a defence."),
            2: ("A container is not free when idle — it has a small idle "
                "cost, between always-on and serverless. Nothing in "
                "this lab is free when idle except serverless, which "
                "runs only when asked."),
            3: ("Spiky traffic is exactly what serverless is for — quiet "
                "most of the day, then a rush, and you pay only for "
                "the rush. Saying none of them fit gives up before "
                "the comparison has even been read."),
        },
    },
]

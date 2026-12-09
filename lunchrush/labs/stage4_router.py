"""Networking lab: how does an order travel?

A customer places an order and the right service has to receive it. The
student resolves the ordering service's name to its address, sends a
real request, reads the hop log, then deliberately sends one to a wrong
name and watches it fail cleanly. Every hop is logged with its real,
measured latency; the log reads name, then address, then answer.

Self-contained: own state file, own rubric, own faults, own tutor
questions. Plain language throughout; latency is real measured local
latency; cost is labelled simulated wherever it appears.
"""

import json

from .. import router

NUMBER = 4
SLUG = "networking"
TITLE = "Networking"

ORDERING_SERVICE = router.ORDERING_SERVICE
WRONG_NAME = "wrong-name"
ORDER_PAYLOAD = "1x burger"

EASE_IN = (
    "Your business takes orders from customers, and each order has to "
    "reach the right service — the one that handles orders. Think of it "
    "like a letter: the name on the envelope is what you remember, the "
    "address is where it actually has to go, and you write down every "
    "stop the letter makes on its way there. In this lab you send a "
    "simulated order, watch it travel hop by hop, and read the log that "
    "records where it went."
)

# What runs here: cloud-service simulation — only the latencies are real.
LABEL = ("Cloud-service simulation — no real network is used. Names, "
         "addresses, and hops are lookups and timed pauses in a local "
         "file; only the latencies are real measurements.")

# Per-step labels: none — no step in this lab needs one.
STEP_LABELS = {}

STEPS = [
    {"id": "resolve",
     "title": "Turn the name into an address",
     "image": "request_journey",
     "image_alt": "The signpost turning a name into a direction — name, address, service",
     "blurb": ("Look up the ordering service by name and see the address "
               "it turns into. A name is not an address — it has to be "
               "turned into one first."),
     "button": "Resolve the name"},
    {"id": "send",
     "title": "Send a simulated order",
     "image": "request_hops",
     "image_alt": "The order travelling the dotted path to the door",
     "blurb": ("Send an order to the ordering service and watch it arrive. "
               "It is sent twice, so you can check the second trip takes "
               "the same path as the first."),
     "button": "Send the order"},
    {"id": "read-log",
     "title": "Read the hop log",
     "image": "request_hops",
     "image_alt": "The hops themselves are the log — every stop on the path",
     "blurb": ("Open the log and read the journey: name, then address, "
               "then answer — every hop written down, each with the time "
               "it really took."),
     "button": "Read the log"},
    {"id": "wrong-name",
     "title": "Send one to a wrong name",
     "image": "request_wrong_name",
     "image_alt": "The red X — a name nobody knows, delivery refused",
     "blurb": ("Now send an order to a name nobody knows, on purpose. "
               "Watch it fail in the open — no crash, and nothing sent to "
               "the wrong place."),
     "button": "Send to a wrong name"},
]

FAULTS = {
    "wrong-name": {
        "label": "Request sent to a guessed name",
        "blurb": ("An order went to a name nobody knows. Nothing arrived "
                  "anywhere — the name has no address to turn into."),
    },
    "hop-not-logged": {
        "label": "A hop missing from the log",
        "blurb": ("One stop on the journey was never written down. The "
                  "order arrived, but the log cannot prove every hop "
                  "happened."),
    },
    "misdelivered": {
        "label": "Request reached the wrong service",
        "blurb": ("An order arrived — but at the wrong service. The name "
                  "it was sent to pointed at the wrong address."),
    },
}

TUTOR_QUESTIONS = {
    "wrong-name": [
        {
            "q": ("You sent a request to a name and it failed cleanly — "
                  "nothing arrived anywhere. What does a name have to turn "
                  "into before the request can travel?"),
            "options": [
                "An address — where the service actually lives",
                "Another name",
                "A log entry",
                "Nothing — a name is enough on its own",
            ],
            "correct": 0,
            "why_right": ("A name is only what you remember; the request "
                          "can only travel to an address. Until the name "
                          "turns into an address there is nowhere to send "
                          "anything — which is why the request failed "
                          "instead of going somewhere wrong."),
            "why_not": {
                1: ("Another name is still just a name. Turning one name "
                    "into a different name leaves you with the same "
                    "problem: no address, nowhere to send the request."),
                2: ("A log entry is only a written record of a trip that "
                    "already happened. Writing something down does not "
                    "create an address for the request to travel to."),
                3: ("If a name were enough, this request would have "
                    "arrived somewhere. It did not — it failed, because "
                    "there was no address behind the name."),
            },
        },
        {
            "q": ("The request to the wrong name failed in the open "
                  "instead of vanishing. Why is failing in the open better "
                  "than the request quietly going to the wrong service?"),
            "options": [
                "You can see it failed, so you know to fix the name",
                "Failing is faster than arriving",
                "The wrong service would have answered anyway",
                "A failed request costs less",
            ],
            "correct": 0,
            "why_right": ("A failure you can see tells you exactly what "
                          "went wrong: the name has no address. You can "
                          "fix the name and send again. A request that "
                          "quietly went to the wrong service would look "
                          "fine while the order sat in the wrong place."),
            "why_not": {
                1: ("Speed is not the point — a fast failure and a slow "
                    "failure both leave the order unsent. What matters is "
                    "that you can see the failure and know what to fix."),
                2: ("The wrong service is the wrong place for the order. "
                    "An answer from it would not be the order being "
                    "handled — it would be the order landing where it does "
                    "not belong."),
                3: ("Cost is not what is being measured here, and a "
                    "failed request still used time and work. The gain is "
                    "not money — it is knowing the request did not arrive."),
            },
        },
    ],
    "hop-not-logged": [
        {
            "q": ("The order arrived, but one hop is missing from the log. "
                  "If an order went missing on its journey, how would you "
                  "know where it stopped?"),
            "options": [
                "From the log — but only if every hop is written down",
                "From the order itself — it remembers where it stopped",
                "From the address — it lists every hop",
                "You would not need to know",
            ],
            "correct": 0,
            "why_right": ("The log is the only written record of the "
                          "journey. If a hop is missing from it, there is "
                          "a gap nobody can explain — the order may have "
                          "passed through, or it may have stopped there, "
                          "and the record cannot tell you which."),
            "why_not": {
                1: ("The order is just the message — '1x burger'. It "
                    "carries no record of where it has been. Only the log "
                    "writes the journey down, hop by hop."),
                2: ("An address is one place, the destination. It says "
                    "nothing about the stops on the way there — that is "
                    "what the log is for."),
                3: ("You would need to know. An order that stops halfway "
                    "is an order a customer never gets, and finding where "
                    "it stopped is the first step to fixing it."),
            },
        },
        {
            "q": ("Every hop is supposed to be logged with the time it "
                  "really took. What does a hop with no recorded time "
                  "prove?"),
            "options": [
                "Nothing — an unlogged hop cannot be proven at all",
                "That the hop was the fastest one",
                "That the hop never happened",
                "That the log is finished",
            ],
            "correct": 0,
            "why_right": ("A hop with no entry and no time is a gap in "
                          "the record. It might have happened quickly, or "
                          "slowly, or not at all — the log cannot say. "
                          "Proof needs the entry; without it there is only "
                          "a guess."),
            "why_not": {
                1: ("No time was recorded, so there is no evidence it was "
                    "fast. Fast is a measurement, and no measurement was "
                    "written down."),
                2: ("The order arrived, so the journey did happen. A "
                    "missing log entry does not mean the hop did not "
                    "happen — it means nobody wrote it down."),
                3: ("A log with a hole in it is not finished. Finished "
                    "means every hop is there, in order, each with its "
                    "real time."),
            },
        },
    ],
    "misdelivered": [
        {
            "q": ("An order arrived — but at the wrong service. Which name "
                  "was it sent to, and what did that name turn into?"),
            "options": [
                "The ordering name, but it turned into the menu service's address",
                "A name nobody knows",
                "The right name and the right address",
                "No name at all",
            ],
            "correct": 0,
            "why_right": ("The request was sent to the ordering name, "
                          "which is the right name — but the table turned "
                          "it into the menu service's address, the wrong "
                          "place. The name was right; the address it "
                          "pointed to was wrong."),
            "why_not": {
                1: ("A name nobody knows fails cleanly — nothing is sent "
                    "anywhere. This request did arrive somewhere, so its "
                    "name did turn into an address, just the wrong one."),
                2: ("If both had been right, the order would be at the "
                    "ordering service. It is at the menu service instead, "
                    "so something between the name and the address is "
                    "wrong."),
                3: ("A request always carries a name — that is how it "
                    "finds its address. With no name there would be "
                    "nothing to turn into an address at all."),
            },
        },
        {
            "q": ("How can you tell which service actually answered the "
                  "request — the ordering service or some other service?"),
            "options": [
                "The log shows the address the request was sent to",
                "The order itself says who answered",
                "The request always reaches the right service",
                "The time it took tells you",
            ],
            "correct": 0,
            "why_right": ("The log writes down the address for every "
                          "request. Read it: if the address is the "
                          "ordering service's address, the right service "
                          "answered; if it is another service's address, "
                          "the order went to the wrong place."),
            "why_not": {
                1: ("The order is only the message — '1x burger'. It does "
                    "not record who received it. The log is the record of "
                    "where the request went."),
                2: ("It does not — that is what this fault is. A request "
                    "can reach the wrong service when the name points at "
                    "the wrong address, and nothing stops it on the way."),
                3: ("Time is only how long a hop took. A fast trip to the "
                    "wrong service is still a trip to the wrong service — "
                    "the time cannot tell you where it went."),
            },
        },
    ],
}

GENERIC_QUESTIONS = [
    {
        "q": ("A customer places an order. What is the difference between "
              "the name of the service and its address?"),
        "options": [
            "The name is what you call it; the address is where it lives",
            "They are the same thing, just two words for it",
            "The name is the address written backwards",
            "The address is only needed when the name is wrong",
        ],
        "correct": 0,
        "why_right": ("You remember a name — 'orders' — because names are "
                      "easy to remember. But a request can only travel to "
                      "an address, the place the service actually lives. "
                      "The name has to turn into the address first; that "
                      "turning is the whole first hop of the journey."),
        "why_not": {
            1: ("If they were the same thing, a wrong name could never "
                "fail — it would just be an address. But a wrong name "
                "fails cleanly, precisely because there is no address "
                "behind it."),
            2: ("An address is not a name written backwards — it is a "
                "different kind of thing, a location rather than a label. "
                "Reversing letters would not find any service."),
            3: ("The address is needed every time, right or wrong. Even "
                "a correct name has to turn into an address before the "
                "request can travel anywhere at all."),
        },
    },
    {
        "q": ("The log for a good request reads name, then address, then "
              "answer. Why does the order of those three hops matter?"),
        "options": [
            "Each hop depends on the one before it",
            "The order is only a tidy habit",
            "The answer has to come first to be fast",
            "The address hop can be skipped when the name is right",
        ],
        "correct": 0,
        "why_right": ("You cannot travel to an address you do not have "
                      "yet, and there is no answer before the request "
                      "arrives. The name turns into the address, the "
                      "request travels to that address, and only then does "
                      "an answer come back — each hop needs the one before "
                      "it."),
        "why_not": {
            1: ("It is not just tidy. If the hops were out of order, the "
                "journey would make no sense — an answer before a request "
                "arrived would be an answer to nothing."),
            2: ("An answer cannot come first: there is nothing to answer "
                "until the request has travelled to the service. Speed "
                "does not change the order — the journey still has to "
                "happen in sequence."),
            3: ("The address hop is the travel itself. Skipping it would "
                "mean the request never went anywhere — the name alone "
                "cannot carry it."),
        },
    },
]


# --- Lab state ---------------------------------------------------------------

def _lab_path(state):
    return state.root / "labs" / f"lab{NUMBER}.json"


def _default_state():
    return {"steps_done": [], "fault": None, "resolved": None,
            "sends": [], "log_entries": 0, "wrong_attempt": None,
            "saved_routes": None, "saved_hops": None,
            "saved_hop_index": None}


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


# --- Rubric ------------------------------------------------------------------

def rubric(state):
    """Real behavioural checks. (0, 0, []) when the lab is not ready."""
    data = load_lab_state(state)
    if not _all_steps_done(data):
        return 0, 0, []
    results = []

    def check(name, passed, detail):
        results.append((name, bool(passed), detail))

    # 1. The request reaches the correct service.
    try:
        address = router.resolve(state, ORDERING_SERVICE)
        correct_address = address == "svc-orders"
    except KeyError:
        address, correct_address = None, False
    last_ok = None
    for sent in data.get("sends", []):
        if sent.get("status") == "ok":
            last_ok = sent
    reached = (correct_address and last_ok is not None
               and last_ok.get("address") == "svc-orders")
    check("request-reaches-service", reached,
          f"name {ORDERING_SERVICE!r} resolves to {address!r}; "
          f"last sent request reached "
          f"{last_ok.get('address') if last_ok else 'nothing'}")

    # 2. Every hop logged (each successful request has all three hops).
    entries = router.log(state)
    ok_entries = [e for e in entries if e.get("status") == "ok"]
    hops_complete = bool(ok_entries) and all(
        len(e.get("hops", [])) == len(router.HOP_NAMES) for e in ok_entries)
    check("every-hop-logged", hops_complete,
          f"{len(ok_entries)} successful request(s) logged; "
          f"{sum(1 for e in ok_entries if len(e.get('hops', [])) == 3)} "
          "with all three hops")

    # 3. A request to a wrong name fails cleanly.
    wrong = data.get("wrong_attempt") or {}
    clean_fail = (wrong.get("status") == "failed"
                  and wrong.get("address") is None
                  and bool(wrong.get("detail")))
    check("wrong-name-fails-cleanly", clean_fail,
          "wrong-name request failed with no address and no delivery"
          if clean_fail else "no clean failed attempt to a wrong name recorded")

    # 4. Latency recorded per hop (real measured local latency).
    latencies = [h.get("latency_ms") for e in ok_entries
                 for h in e.get("hops", [])]
    latency_ok = bool(latencies) and all(
        isinstance(v, (int, float)) and v > 0 for v in latencies)
    check("latency-recorded-per-hop", latency_ok,
          f"{len(latencies)} hop(s) with measured latency"
          if latency_ok else "a hop is missing a measured latency")

    # 5. The log reads name, then address, then answer, in order.
    order_ok = bool(ok_entries) and all(
        [h.get("hop") for h in e.get("hops", [])] == router.HOP_NAMES
        for e in ok_entries)
    check("log-reads-name-address-answer", order_ok,
          "hops in order: name, address, answer"
          if order_ok else "a logged journey is out of order or incomplete")

    # 6. A second request takes the same path.
    ok_sends = [s for s in data.get("sends", []) if s.get("status") == "ok"]
    same_path = False
    if len(ok_sends) >= 2:
        paths = [[h.get("hop") for h in s.get("hops", [])] for s in ok_sends]
        addrs = {s.get("address") for s in ok_sends}
        same_path = len(set(tuple(p) for p in paths)) == 1 and len(addrs) == 1
    check("second-request-same-path", same_path,
          f"{len(ok_sends)} successful request(s); paths match"
          if same_path else "fewer than two matching requests recorded")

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
    detail = (f"Networking — orders travel by name to address. "
              f"{len(data['steps_done'])}/{len(STEPS)} steps done · "
              f"rubric {passed}/{total}")
    if data.get("fault"):
        detail += f" · fault active: {FAULTS[data['fault']]['label']}"
    else:
        detail += " · no fault active"
    return {"ready": ready, "steps_done": list(data["steps_done"]),
            "fault": data.get("fault"),
            "rubric": (passed, total, results), "detail": detail}


# --- Steps -------------------------------------------------------------------

def do_step(state, step_id):
    """Carry out one lab step. Returns a plain-language message."""
    data = load_lab_state(state)
    if step_id == "resolve":
        try:
            address = router.resolve(state, ORDERING_SERVICE)
        except KeyError as e:
            return f"Could not resolve the name: {e}"
        data["resolved"] = address
        _mark_done(data, step_id)
        save_lab_state(state, data)
        return (f"The name {ORDERING_SERVICE!r} turns into the address "
                f"{address!r}. A name is not an address — it had to be "
                "turned into one first.")
    if step_id == "send":
        first = router.send(state, ORDERING_SERVICE, ORDER_PAYLOAD)
        second = router.send(state, ORDERING_SERVICE, ORDER_PAYLOAD)
        data["sends"] = [first, second]
        _mark_done(data, step_id)
        save_lab_state(state, data)
        if first.get("status") != "ok" or second.get("status") != "ok":
            return ("The order did not reach the ordering service — check "
                    "the name and try again.")
        return ("Sent twice. Both simulated orders reached "
                f"{first['address']} and the log records each trip.")
    if step_id == "read-log":
        entries = router.log(state)
        data["log_entries"] = len(entries)
        _mark_done(data, step_id)
        save_lab_state(state, data)
        lines = []
        for e in entries:
            hops = " -> ".join(
                f"{h['hop']} ({h['latency_ms']} ms)" for h in e.get("hops", []))
            lines.append(f"{e['name']} -> {e.get('address')}: {hops} "
                         f"[{e['status']}]")
        detail = "\n".join(lines) if lines else "The log is empty."
        return f"Read {len(entries)} logged request(s):\n{detail}"
    if step_id == "wrong-name":
        result = router.send(state, WRONG_NAME, ORDER_PAYLOAD)
        data["wrong_attempt"] = result
        _mark_done(data, step_id)
        save_lab_state(state, data)
        return ("Sent to a name nobody knows. It failed cleanly: "
                f"{result.get('detail')} Nothing was delivered anywhere.")
    return f"Unknown step: {step_id!r}. The steps are: " + ", ".join(
        s["id"] for s in STEPS) + "."


# --- Faults ------------------------------------------------------------------

def inject_fault(state, fault_id):
    """Break the lab on purpose, so the rubric can go red."""
    data = load_lab_state(state)
    if fault_id == "wrong-name":
        data["saved_routes"] = router.load_routes(state)
        routes = router.load_routes(state)
        routes.pop(ORDERING_SERVICE, None)
        router.save_routes(state, routes)
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: the ordering service's name no longer "
                "turns into any address. Try sending an order and watch "
                "what happens.")
    if fault_id == "hop-not-logged":
        entries = router.log(state)
        ok_indexes = [i for i, e in enumerate(entries)
                      if e.get("status") == "ok" and e.get("hops")]
        if not ok_indexes:
            return ("Nothing to break yet — send an order first, so there "
                    "is a logged journey to lose a hop from.")
        index = ok_indexes[-1]
        data["saved_hops"] = list(entries[index]["hops"])
        data["saved_hop_index"] = index
        router.relog(state, index, entries[index]["hops"][:-1])
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: the last hop of the most recent journey "
                "was never written down. Read the log and see what is "
                "missing.")
    if fault_id == "misdelivered":
        data["saved_routes"] = router.load_routes(state)
        routes = router.load_routes(state)
        routes[ORDERING_SERVICE] = "svc-menu"
        router.save_routes(state, routes)
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: the ordering name now points at the menu "
                "service's address. Send an order and read the log to see "
                "where it really went.")
    return f"Unknown fault: {fault_id!r}. The faults are: " + ", ".join(
        FAULTS) + "."


def fix(state, what=None):
    """Repair the active fault, then re-run the rubric to prove it.

    ``what`` is accepted for the shared contract and ignored: the fault
    to repair is the active one in lab state.
    """
    data = load_lab_state(state)
    fault = data.get("fault")
    if not fault:
        return "Nothing is broken right now — the rubric is the proof."
    if fault == "wrong-name":
        if data.get("saved_routes"):
            router.save_routes(state, data["saved_routes"])
        else:
            router.seed_routes(state)
        first = router.send(state, ORDERING_SERVICE, ORDER_PAYLOAD)
        second = router.send(state, ORDERING_SERVICE, ORDER_PAYLOAD)
        data["sends"] = [first, second]
    elif fault == "hop-not-logged":
        if data.get("saved_hops") is not None and data.get("saved_hop_index") is not None:
            router.relog(state, data["saved_hop_index"], data["saved_hops"])
        router.send(state, ORDERING_SERVICE, ORDER_PAYLOAD)
        data["saved_hops"] = None
        data["saved_hop_index"] = None
    elif fault == "misdelivered":
        if data.get("saved_routes"):
            router.save_routes(state, data["saved_routes"])
        else:
            router.seed_routes(state)
        first = router.send(state, ORDERING_SERVICE, ORDER_PAYLOAD)
        second = router.send(state, ORDERING_SERVICE, ORDER_PAYLOAD)
        data["sends"] = [first, second]
    else:
        return f"Unknown fault: {fault!r} — nothing was repaired."
    data["fault"] = None
    data["saved_routes"] = None
    save_lab_state(state, data)
    passed, total, _ = rubric(state)
    return (f"Repaired: sent again with the right name and the log written "
            f"in full. Rubric now {passed}/{total}.")

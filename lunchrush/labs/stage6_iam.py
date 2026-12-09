"""IAM lab: who can change what?

Staff need different levels of access: somebody updates the menu,
somebody else drives orders, and nobody should be able to touch the
money except the owner. The student writes the permissions table as
code, then tries a read and a write as each role and records which ones
the policy allows and which it denies. A denied attempt is a polite
policy error, never a crash.

Self-contained: own state file, own rubric, own faults, own tutor
questions. The lab works on the same policy file the storage lab uses,
so every fault saves the policy first and the fix puts it back — the
storage lab's checks still pass afterwards.
"""

import copy
import json

from .. import iam

NUMBER = 6
SLUG = "iam"
TITLE = "IAM"

ROLES = ["owner", "app", "content", "driver"]
PERMISSIONS = ["bucket:read", "bucket:write", "db:read", "db:write"]
READ_PERMISSIONS = ["bucket:read", "db:read"]
WRITE_PERMISSIONS = ["bucket:write", "db:write"]

# The written table, from the lesson: owner can do everything; the app
# can do everything it needs to run; content (menu) can read and write
# the bucket but never touch the database; the driver can read orders
# but change nothing.
EXPECTED_TABLE = copy.deepcopy(iam.DEFAULT_POLICY)

EASE_IN = (
    "Your business is no longer just you. Somebody updates the menu, "
    "somebody else drives orders out — and nobody should be able to "
    "touch the money except the owner. Think of it like a locked cabinet "
    "with a ring of different keys: each person gets only the keys their "
    "job needs. In this lab you write down who can do what as a table, "
    "then try each action as each person and record which ones are "
    "allowed and which are denied. A 'no' should be a polite policy "
    "error, never a crash."
)

# What runs here: cloud-service simulation — a local JSON policy table.
LABEL = ("Cloud-service simulation — permissions live in a local JSON "
         "file, not a cloud identity service. The attempts never touch a "
         "real bucket or database; they only look up the table.")

STEP_LABELS = {
    "encode-table": ("Simulated authoring — the correct table is filled in "
                     "for you; you do not write it."),
}

STEPS = [
    {"id": "encode-table",
     "title": "Write the permissions table as code",
     "image": "iam_decision",
     "image_alt": "The permission tags on their hooks, and the list — who can do what, written down",
     "blurb": ("Write down who can do what — one row per person, one "
               "column per action — and save it as the policy the sandbox "
               "enforces."),
     "button": "Write the table"},
    {"id": "attempt-reads",
     "title": "Try reading as each person",
     "image": "iam_mistake",
     "image_alt": "Everyone at the shelves, reaching — each person trying",
     "blurb": ("Try reading the menu photos and the order records as the "
               "owner, the app, the menu person, and the driver. Record "
               "which reads are allowed and which are denied."),
     "button": "Try the reads"},
    {"id": "attempt-writes",
     "title": "Try writing as each person",
     "image": "iam_mistake",
     "image_alt": "Everyone at the shelves, reaching — each person trying to touch things",
     "blurb": ("Try changing the menu and writing order records as each "
               "person. The money and the menu are the two things that "
               "must stay with the right hands only."),
     "button": "Try the writes"},
    {"id": "compare",
     "title": "Compare the policy with the table",
     "image": "iam_right",
     "image_alt": "The enforced list on the table, with the record — policy against the table",
     "blurb": ("Put the enforced policy next to the table you wrote and "
               "check they match exactly — every row, every column."),
     "button": "Compare policy and table"},
]

FAULTS = {
    "everyone-admin": {
        "label": "Everyone can do everything",
        "blurb": ("Every person holds every key. The driver can change "
                  "the menu and the menu person can touch the money — the "
                  "table says no, but the policy says yes."),
    },
    "deny-crashes": {
        "label": "A denied action crashes",
        "blurb": ("Saying 'no' breaks instead of answering politely. A "
                  "denied attempt should come back as a policy error, not "
                  "a crash."),
    },
    "policy-drift": {
        "label": "The enforced policy drifted from the table",
        "blurb": ("What the sandbox enforces no longer matches the table "
                  "that was written down. One permission is wrong — the "
                  "menu person can write to the database, which the table "
                  "forbids."),
    },
}

TUTOR_QUESTIONS = {
    "everyone-admin": [
        {
            "q": ("Every person can do everything right now — the driver "
                  "can change the menu and the menu person can touch the "
                  "money. Which key should the driver not hold?"),
            "options": [
                "The key that changes the menu",
                "The key that reads the orders",
                "The key the owner holds",
                "No key at all — the driver needs nothing",
            ],
            "correct": 0,
            "why_right": ("The driver's job is deliveries: read the "
                          "orders, drive them out. Changing the menu is "
                          "not part of that job, so the driver should not "
                          "hold that key. The table gives the driver order "
                          "reads only — everything else is a key too many."),
            "why_not": {
                1: ("The driver needs to read the orders — that is the "
                    "job. Taking away the order reads would leave the "
                    "driver unable to do any deliveries at all."),
                2: ("The owner holds every key because the owner is "
                    "responsible for everything, including the money. The "
                    "problem is not the owner's keys — it is the extra "
                    "keys everyone else is holding."),
                3: ("The driver does need something: the orders to "
                    "deliver. 'No key at all' would stop the business — "
                    "the point is the right keys, not no keys."),
            },
        },
        {
            "q": ("If everyone holds every key, what is the first thing "
                  "that can go wrong?"),
            "options": [
                "Someone changes something their job never needed them to touch",
                "Nobody can do their own job any more",
                "The cabinet locks itself",
                "The table disappears",
            ],
            "correct": 0,
            "why_right": ("Extra keys are extra chances to break things. "
                          "The driver never needs to change the menu, so "
                          "the day the menu is wrong, the driver is one of "
                          "the people who could have changed it — and "
                          "nobody can tell who did. Least access means "
                          "fewer hands on things that are not theirs."),
            "why_not": {
                1: ("Everyone can still do their own job — that is not "
                    "what breaks. What breaks is that they can also do "
                    "everyone else's job, including the parts that should "
                    "be off limits."),
                2: ("The cabinet does not lock itself. The keys all still "
                    "work — that is the problem. Nothing is locked that "
                    "should be locked."),
                3: ("The table is still there, written down and correct. "
                    "The problem is that what the sandbox enforces no "
                    "longer matches it."),
            },
        },
    ],
    "deny-crashes": [
        {
            "q": ("A denied action crashed instead of answering. What "
                  "should 'no' look like when someone tries something "
                  "their job does not allow?"),
            "options": [
                "A plain policy error: the action is not allowed, and work goes on",
                "A crash that stops everything",
                "Silence — nothing happens at all",
                "A 'yes' this once, to keep things moving",
            ],
            "correct": 0,
            "why_right": ("A 'no' is an answer, not a failure of the "
                          "system. A policy error says which action was "
                          "refused and why, and everything else keeps "
                          "working — the driver can still read the next "
                          "order, the owner can still do everything."),
            "why_not": {
                1: ("A crash stops everything, not just the one refused "
                    "action. One person trying something they may not do "
                    "should never bring down the work of everyone else."),
                2: ("Silence tells nobody anything. The person would not "
                    "know whether the action worked, failed, or was never "
                    "tried — and a silent failure looks exactly like a "
                    "silent success."),
                3: ("A 'yes' this once is not a 'no' at all — it is the "
                    "permission being given away. The policy means nothing "
                    "if it bends every time someone asks."),
            },
        },
        {
            "q": ("The driver tried to change the menu and the whole thing "
                  "crashed. Whose job is it to make a 'no' polite — the "
                  "driver's, or the policy's?"),
            "options": [
                "The policy's — it answers every attempt, allowed or denied",
                "The driver's — they should never try",
                "Nobody's — crashes are normal",
                "The owner's — they should watch everyone",
            ],
            "correct": 0,
            "why_right": ("The policy is the thing that answers. It says "
                          "yes to what a job allows and no — politely, as "
                          "a policy error — to what it does not. People "
                          "will try things; the policy's job is to answer "
                          "every try without breaking."),
            "why_not": {
                1: ("People try things they may not do — that is how "
                    "mistakes happen, and how the policy gets tested. A "
                    "system that only works when nobody ever tries the "
                    "wrong thing is not a working system."),
                2: ("Crashes are not normal here. A denied action is an "
                    "ordinary event — the driver trying the menu is "
                    "expected — and ordinary events should get ordinary "
                    "answers."),
                3: ("The owner cannot watch every attempt, and should not "
                    "have to. The policy answers on its own, every time, "
                    "whether or not anyone is watching."),
            },
        },
    ],
    "policy-drift": [
        {
            "q": ("The enforced policy no longer matches the table you "
                  "wrote. Which one is the truth — the written table, or "
                  "what the sandbox enforces?"),
            "options": [
                "The written table — it is what was agreed, and the sandbox must match it",
                "What the sandbox enforces — whatever it does is the truth",
                "Neither — both are just guesses",
                "Whichever one is newer",
            ],
            "correct": 0,
            "why_right": ("The table is the agreement: who can do what, "
                          "decided on purpose. The sandbox is supposed to "
                          "enforce that agreement, so when the two disagree "
                          "the sandbox is the one that is wrong — the "
                          "table is what you fix the sandbox to match."),
            "why_not": {
                1: ("What the sandbox enforces is only the truth if it "
                    "matches the agreement. Right now it lets the menu "
                    "person write to the database, which nobody agreed to "
                    "— that is drift, not truth."),
                2: ("They are not guesses. The table was written down "
                    "deliberately, and the sandbox was set up to enforce "
                    "it. One of them changed without the other — and the "
                    "change is the problem to find."),
                3: ("Newer does not mean righter. A recent accidental "
                    "change is still an accident. The question is which "
                    "one matches what was decided, not which one changed "
                    "last."),
            },
        },
        {
            "q": ("The attempt record shows the menu person can write to "
                  "the database, but the table says they cannot touch it. "
                  "Where did the extra permission come from?"),
            "options": [
                "The enforced policy changed without the table changing",
                "The table was written wrong",
                "The menu person earned the permission by trying",
                "The database gave itself away",
            ],
            "correct": 0,
            "why_right": ("The table still says the menu person cannot "
                          "touch the database — read it, it has not "
                          "changed. But the attempts prove the sandbox "
                          "allows the write, so the enforced policy is the "
                          "thing that moved. The table and the policy "
                          "drifted apart; only one of them changed."),
            "why_not": {
                1: ("Read the table again: the menu person's row says no "
                    "to both database actions. The table is exactly as it "
                    "was written — the drift is in what is enforced, not "
                    "in what was written."),
                2: ("Trying does not grant permission. If it did, every "
                    "denied attempt would turn into an allowed one, and "
                    "the policy would mean nothing at all."),
                3: ("The database does not hand out permissions — the "
                    "policy does. The database only holds the records; "
                    "who may write to it is decided by the table the "
                    "sandbox enforces."),
            },
        },
    ],
}

GENERIC_QUESTIONS = [
    {
        "q": ("The owner can do everything, the driver can only read "
              "orders, and the menu person can only touch the menu. Why "
              "not just give everyone every key and be done with it?"),
        "options": [
            "Extra keys are extra chances to break things that are not yours to touch",
            "Because keys are expensive to make",
            "Because the cabinet only holds four keys",
            "Because the owner likes keeping secrets",
        ],
        "correct": 0,
        "why_right": ("Every key is a chance to change something. The "
                      "driver never needs the menu, and the menu person "
                      "never needs the money — so giving them those keys "
                      "only adds ways for the menu or the money to be "
                      "changed by the wrong hands, by mistake or on "
                      "purpose. The fewest keys that still let each job "
                      "get done is the safest shape."),
        "why_not": {
            1: ("Keys here cost nothing — they are rows in a table. The "
                "cost is not in making them; it is in what happens when "
                "the wrong hands hold them."),
            2: ("The cabinet is not the limit. The table can hold as many "
                "rows as you write — the question is which rows should "
                "say yes, not how many rows fit."),
            3: ("It is not about secrets. The menu person knows the menu "
                "exists; the driver knows the orders exist. The point is "
                "who may change what, not who may know what."),
        },
    },
    {
        "q": ("A denied attempt comes back as a policy error. Why is a "
              "clear 'no' better than the attempt quietly doing nothing?"),
        "options": [
            "A clear 'no' says what was refused, so the person knows and the record shows it",
            "A quiet nothing is faster",
            "A clear 'no' is kinder to the computer",
            "It makes no difference either way",
        ],
        "correct": 0,
        "why_right": ("A policy error names the action and the refusal, "
                      "so the person knows the attempt did not go through "
                      "— and the attempt record shows it, which is how the "
                      "rubric proves denied actions fail safely. A quiet "
                      "nothing looks the same as a success that did "
                      "nothing, and nobody can tell the difference."),
        "why_not": {
            1: ("Faster is not better when nobody knows what happened. A "
                "quiet nothing saves a moment and costs the truth about "
                "whether the action went through."),
            2: ("Kindness to the computer is not the question. The "
                "question is whether the people using the system can tell "
                "what happened — and a clear error is the only answer "
                "that tells them."),
            3: ("It makes all the difference. A clear 'no' can be logged, "
                "checked, and proven; a quiet nothing cannot be proven "
                "at all — and the rubric checks exactly that."),
        },
    },
]


# --- Lab state ---------------------------------------------------------------

def _lab_path(state):
    return state.root / "labs" / f"lab{NUMBER}.json"


def _default_state():
    return {"steps_done": [], "fault": None, "table": None,
            "attempts": [], "saved_policy": None}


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


# --- Attempts ----------------------------------------------------------------

def attempt(state, role, permission):
    """Try one action as one role, through the policy.

    Returns {"role", "permission", "allowed", "error"}: a denied attempt
    returns a policy error, never a crash. (While the deny-crashes fault
    is active, a denied attempt raises PermissionError instead — that is
    the fault being simulated, and the rubric catches it.)
    """
    data = load_lab_state(state)
    allowed = iam.allowed(state, role, permission)
    if not allowed and data.get("fault") == "deny-crashes":
        raise PermissionError(
            f"role {role!r} may not {permission} — policy says no")
    if allowed:
        return {"role": role, "permission": permission,
                "allowed": True, "error": None}
    return {"role": role, "permission": permission, "allowed": False,
            "error": f"policy error: role {role!r} is not allowed "
                     f"{permission}"}


def run_attempts(state, permissions):
    """Try every role for the given permissions; record each outcome.

    A crashing denial is recorded as a crash, not hidden: the record
    shows exactly which attempts failed with a policy error and which
    crashed instead.
    """
    data = load_lab_state(state)
    attempts = data.get("attempts", [])
    crashed = 0
    for role in ROLES:
        for permission in permissions:
            try:
                record = attempt(state, role, permission)
            except PermissionError as e:
                record = {"role": role, "permission": permission,
                          "allowed": False, "error": str(e),
                          "crashed": True}
                crashed += 1
            # One record per role + permission: a fresh run replaces the
            # old record for the same pair.
            attempts = [a for a in attempts
                        if not (a["role"] == role
                                and a["permission"] == permission)]
            attempts.append(record)
    data["attempts"] = attempts
    save_lab_state(state, data)
    return attempts, crashed


# --- Rubric ------------------------------------------------------------------

def rubric(state):
    """Real behavioural checks. (0, 0, []) when the lab is not ready."""
    data = load_lab_state(state)
    if not _all_steps_done(data):
        return 0, 0, []
    results = []

    def check(name, passed, detail):
        results.append((name, bool(passed), detail))

    # 1. The owner can do everything.
    owner_all = all(iam.allowed(state, "owner", p) for p in PERMISSIONS)
    check("owner-can-do-everything", owner_all,
          "owner allowed all four actions"
          if owner_all else "owner is missing a permission")

    # 2. The menu person cannot touch finances (the database).
    content_db_write = iam.allowed(state, "content", "db:write")
    check("content-cannot-touch-finances", not content_db_write,
          "content db:write = false"
          if not content_db_write else "content db:write = true — over-permissioned")

    # 3. The driver cannot change the menu (the bucket).
    driver_bucket_write = iam.allowed(state, "driver", "bucket:write")
    check("driver-cannot-change-menu", not driver_bucket_write,
          "driver bucket:write = false"
          if not driver_bucket_write else "driver bucket:write = true — over-permissioned")

    # 4. Denied actions fail with a policy error, not a crash.
    denied = [a for a in data.get("attempts", []) if not a.get("allowed")]
    recorded_clean = bool(denied) and all(
        a.get("error") and not a.get("crashed") for a in denied)
    live_clean = True
    live_detail = ""
    for role in ROLES:
        for permission in PERMISSIONS:
            if iam.allowed(state, role, permission):
                continue
            try:
                attempt(state, role, permission)
            except PermissionError:
                live_clean = False
                live_detail = (f"denied attempt as {role!r} for "
                               f"{permission} crashed")
                break
        if not live_clean:
            break
    check("denied-actions-fail-with-policy-error",
          recorded_clean and live_clean,
          live_detail or f"{len(denied)} denied attempt(s), each with a "
          "policy error" if recorded_clean else
          "a denied attempt crashed, or has no policy error recorded")

    # 5. Every attempt logged.
    pairs = {(a["role"], a["permission"]) for a in data.get("attempts", [])}
    expected = {(r, p) for r in ROLES for p in PERMISSIONS}
    check("every-attempt-logged", pairs == expected,
          f"{len(pairs)}/16 role + action attempts recorded")

    # 6. The enforced policy matches the written table exactly.
    table = data.get("table")
    enforced = iam.load(state)
    matches = table is not None and enforced == table
    check("policy-matches-table", matches,
          "enforced policy matches the written table"
          if matches else "enforced policy differs from the written table")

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
    detail = (f"IAM — who can change what. "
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
    if step_id == "encode-table":
        table = copy.deepcopy(EXPECTED_TABLE)
        data["table"] = table
        iam.save(state, table)
        _mark_done(data, step_id)
        save_lab_state(state, data)
        return ("Table written as code and saved as the policy: owner and "
                "app can do everything; the menu person can read and "
                "write the bucket but never touch the database; the driver "
                "can read orders but change nothing.")
    if step_id == "attempt-reads":
        attempts, crashed = run_attempts(state, READ_PERMISSIONS)
        data = load_lab_state(state)
        _mark_done(data, step_id)
        save_lab_state(state, data)
        allowed = sum(1 for a in attempts
                      if a["permission"] in READ_PERMISSIONS and a["allowed"])
        denied = sum(1 for a in attempts
                     if a["permission"] in READ_PERMISSIONS and not a["allowed"])
        note = (f" ({crashed} denied read(s) crashed instead of "
                "answering with a policy error)" if crashed else "")
        return (f"Reads tried as all four roles: {allowed} allowed, "
                f"{denied} denied with a policy error.{note}")
    if step_id == "attempt-writes":
        attempts, crashed = run_attempts(state, WRITE_PERMISSIONS)
        data = load_lab_state(state)
        _mark_done(data, step_id)
        save_lab_state(state, data)
        allowed = sum(1 for a in attempts
                      if a["permission"] in WRITE_PERMISSIONS and a["allowed"])
        denied = sum(1 for a in attempts
                     if a["permission"] in WRITE_PERMISSIONS and not a["allowed"])
        note = (f" ({crashed} denied write(s) crashed instead of "
                "answering with a policy error)" if crashed else "")
        return (f"Writes tried as all four roles: {allowed} allowed, "
                f"{denied} denied with a policy error.{note}")
    if step_id == "compare":
        data = load_lab_state(state)
        table = data.get("table")
        enforced = iam.load(state)
        _mark_done(data, step_id)
        save_lab_state(state, data)
        if table is not None and enforced == table:
            return ("Compared: the enforced policy matches the written "
                    "table exactly — every role, every action.")
        diffs = []
        for role in ROLES:
            for permission in PERMISSIONS:
                want = (table or {}).get(role, {}).get(permission)
                got = enforced.get(role, {}).get(permission)
                if want != got:
                    diffs.append(f"{role} {permission}: table says "
                                 f"{want}, policy says {got}")
        return ("Compared: the enforced policy does NOT match the table.\n"
                + "\n".join(diffs))
    return f"Unknown step: {step_id!r}. The steps are: " + ", ".join(
        s["id"] for s in STEPS) + "."


# --- Faults ------------------------------------------------------------------

def inject_fault(state, fault_id):
    """Break the lab on purpose, so the rubric can go red.

    Every fault that changes the policy saves the policy first, so the
    fix can put it back exactly — the storage lab shares this policy
    file, and its checks must still pass after the fix.
    """
    data = load_lab_state(state)
    if fault_id == "everyone-admin":
        data["saved_policy"] = iam.load(state)
        policy = {role: {p: True for p in PERMISSIONS} for role in ROLES}
        iam.save(state, policy)
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: every role can now do everything. Try "
                "the reads and writes again and watch what the record "
                "says.")
    if fault_id == "deny-crashes":
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: a denied attempt now crashes instead of "
                "answering with a policy error. Try a denied action and "
                "watch what happens.")
    if fault_id == "policy-drift":
        data["saved_policy"] = iam.load(state)
        # The seeded over-permission: the menu person can write to the
        # database, which the table forbids. Find it in the attempt
        # record, then remove it.
        iam.set_permission(state, "content", "db:write", True)
        data["fault"] = fault_id
        save_lab_state(state, data)
        return ("Fault injected: the enforced policy drifted from the "
                "table. Try the attempts again and compare the record "
                "with the table to find what changed.")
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
    if fault in ("everyone-admin", "policy-drift"):
        if data.get("saved_policy") is not None:
            iam.save(state, data["saved_policy"])
        elif data.get("table") is not None:
            iam.save(state, data["table"])
        data["saved_policy"] = None
    elif fault == "deny-crashes":
        # Nothing in the policy changed — only the way denials are
        # answered. Clearing the fault restores the polite policy error.
        pass
    else:
        return f"Unknown fault: {fault!r} — nothing was repaired."
    data["fault"] = None
    save_lab_state(state, data)
    # Re-run every attempt against the repaired policy, so the record
    # proves the fix instead of remembering the fault.
    run_attempts(state, READ_PERMISSIONS)
    run_attempts(state, WRITE_PERMISSIONS)
    passed, total, _ = rubric(state)
    return (f"Repaired: the policy is back to the written table and every "
            f"attempt was tried again. Rubric now {passed}/{total}.")

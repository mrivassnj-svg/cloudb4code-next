"""Shared helpers that drive a lab module through its full cycle.

Every lab module exposes the same contract (see
lunchrush/labs/stage2_storage.py), but the step mechanics differ per
lab — the step plans below encode, per lab, the exact ``do_step``
calls (and arguments) that complete it. The plans are the *student*
path: the same steps, in the same order, with the same inputs the lab
page / CLI would supply.
"""

from lunchrush import tutor

LETTERS = "ABCD"

# The boundary triple used by the Boundary lab's "record" step.
BOUNDARY_TRIPLE = {
    "client": "customer phone",
    "server": "ordering app",
    "cloud": "cloud, not used yet",
}

# The Scaling lab's reflection must name both what got faster and what
# stayed slow (>= 40 chars, no absolute "fixes everything" claim).
SCALING_REFLECTION = (
    "Adding copies made the rush faster, but the database write "
    "still stayed slow."
)

# step_id -> kwargs for do_step(state, step_id, **kwargs), in order.
STEP_PLANS = {
    "boundary": [
        ("venture", {}),
        ("record", {"text": BOUNDARY_TRIPLE}),
        ("read-back", {}),
    ],
    "storage": [
        ("provision", {}),
        ("store-photos", {}),
        ("store-orders", {}),
        ("rubric", {}),
    ],
    "compute": [
        ("register", {}),
        ("run-three", {}),
        ("compare", {}),
        ("defend", {"text": {
            "choice": "serverless",
            "tradeoff": ("instant starts — the first run waits for "
                         "a cold start"),
        }}),
    ],
    "networking": [
        ("resolve", {}),
        ("send", {}),
        ("read-log", {}),
        ("wrong-name", {}),
    ],
    "scaling": [
        ("replay-one", {}),
        ("replay-three", {}),
        ("name-bottleneck", {"answer": "database"}),
        ("reflect", {"text": SCALING_REFLECTION}),
    ],
    "iam": [
        ("encode-table", {}),
        ("attempt-reads", {}),
        ("attempt-writes", {}),
        ("compare", {}),
    ],
    "cicd": [
        ("good-change", {}),
        ("approve", {}),
        ("verify", {}),
        ("bad-change", {}),
        ("rollback", {}),
    ],
    "monitoring": [
        ("telemetry", {}),
        ("observe", {}),
        ("evidence", {}),
        ("conclude", {}),
        ("writeup", {}),
    ],
}


def run_steps(module, state):
    """Run every step of the lab's plan, in order. Returns the messages."""
    messages = []
    for step_id, kwargs in STEP_PLANS[module.SLUG]:
        messages.append(module.do_step(state, step_id, **kwargs))
    return messages


def assert_rubric(module, state, expected=(6, 6)):
    """Assert rubric(state) is exactly ``expected`` (passed, total)."""
    passed, total, results = module.rubric(state)
    detail = "; ".join(f"{name}={'ok' if ok else 'FAIL'}"
                       for name, ok, _ in results)
    assert (passed, total) == expected, (
        f"{module.SLUG} rubric is {passed}/{total}, "
        f"expected {expected[0]}/{expected[1]}: {detail}")
    return passed, total, results


def completed_state(module, state):
    """Drive the lab to green (6/6) and return the state."""
    run_steps(module, state)
    assert_rubric(module, state, (6, 6))
    return state


def run_full_cycle(module, state):
    """The full student cycle: all steps, then the rubric is 6/6."""
    return completed_state(module, state)


def assert_module_contract(module, slug, number):
    """(a) The shared contract every lab module must expose."""
    assert module.SLUG == slug
    assert module.NUMBER == number
    assert isinstance(module.TITLE, str) and module.TITLE.strip()
    assert isinstance(module.EASE_IN, str) and module.EASE_IN.strip()
    assert isinstance(module.STEPS, list) and module.STEPS
    step_ids = [s["id"] for s in module.STEPS]
    assert len(step_ids) == len(set(step_ids)), "duplicate step ids"
    for step in module.STEPS:
        assert isinstance(step["id"], str) and step["id"].strip()
        assert isinstance(step.get("title", ""), str) and step["title"].strip()
        assert isinstance(step.get("blurb", ""), str) and step["blurb"].strip()
    assert isinstance(module.FAULTS, dict) and module.FAULTS
    for fault_id, fault in module.FAULTS.items():
        assert isinstance(fault.get("label", ""), str) and fault["label"].strip()
        assert isinstance(fault.get("blurb", ""), str) and fault["blurb"].strip()
    # Every fault has a tutor question set — and no orphan question sets.
    assert set(module.TUTOR_QUESTIONS) == set(module.FAULTS), (
        f"tutor question sets {sorted(module.TUTOR_QUESTIONS)} do not "
        f"match faults {sorted(module.FAULTS)}")
    assert isinstance(module.GENERIC_QUESTIONS, list) and module.GENERIC_QUESTIONS


def assert_mcq_shape(question):
    """One MCQ: 4 options, exactly one correct index, a why_right and a
    why_not paragraph for every wrong option."""
    assert isinstance(question["q"], str) and question["q"].strip()
    assert isinstance(question["options"], list) and len(question["options"]) == 4
    assert all(isinstance(o, str) and o.strip() for o in question["options"])
    correct = question["correct"]
    assert isinstance(correct, int) and 0 <= correct <= 3
    assert isinstance(question["why_right"], str) and question["why_right"].strip()
    wrong = set(range(4)) - {correct}
    assert set(question["why_not"]) == wrong, (
        f"why_not keys {sorted(question['why_not'])} do not match the "
        f"wrong options {sorted(wrong)}")
    for i in wrong:
        assert isinstance(question["why_not"][i], str)
        assert question["why_not"][i].strip()


def drive_mcq_wrong_then_correct(question):
    """Simulate a student picking a wrong option, then the right one.

    Wrong pick: the tutor explains why that pick cannot be right and
    does not advance. Correct pick: "Correct.", the why_right, and a
    why_not for every wrong option.
    """
    correct = question["correct"]
    wrong = next(i for i in range(4) if i != correct)

    picked, reply = tutor.check_mcq(question, LETTERS[wrong])
    assert picked == wrong
    assert "Not quite" in reply
    assert question["why_not"][wrong] in reply

    picked, reply = tutor.check_mcq(question, LETTERS[correct])
    assert picked == correct
    assert reply.startswith("Correct")
    assert question["why_right"] in reply
    for i in sorted(question["why_not"]):
        assert question["why_not"][i] in reply
    # A number pick (1-4) resolves to the same option as the letter.
    picked, _ = tutor.check_mcq(question, str(correct + 1))
    assert picked == correct
    return reply


def assert_all_mcq(module):
    """Shape + wrong-then-correct drive for every tutor question the
    lab owns (per fault, plus the generic set)."""
    for fault_id, questions in module.TUTOR_QUESTIONS.items():
        assert questions, f"no tutor questions for fault {fault_id}"
        for question in questions:
            assert_mcq_shape(question)
            drive_mcq_wrong_then_correct(question)
    for question in module.GENERIC_QUESTIONS:
        assert_mcq_shape(question)
        drive_mcq_wrong_then_correct(question)

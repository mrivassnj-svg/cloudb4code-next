"""Lab modules, one per stage — each a self-contained build lab.

Every module exposes the same contract (see lunchrush/labs/stage2_storage.py):
SLUG, TITLE, NUMBER, EASE_IN, STEPS, FAULTS, TUTOR_QUESTIONS,
GENERIC_QUESTIONS, and status(state) / rubric(state) / do_step(state, step_id)
/ inject_fault(state, fault_id) / fix(state). web.py imports them lazily by
concept slug, so the app works before a module lands — a missing module
shows an honest "not built yet" card instead of a crash.
"""

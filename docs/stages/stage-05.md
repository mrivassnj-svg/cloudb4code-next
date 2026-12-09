# Stage 5 — What Happens During the Lunch Rush? [LESSON PACK]

**Business problem:** More customers order at once during peak hours. One order at a time works fine — Stage 4 proved that. But at noon the orders arrive faster than one copy of the app can handle, and the business starts losing them.

**Where the story comes from:** the story continues straight out of `request_hops`: the order travels cleanly, hop by hop, one at a time — and then the rush arrives (`rush`). The student's own venture already foreshadowed this: a business with spiky traffic was warned about rush hour back in Stage 1, and a steady one was not. The student tries the obvious fix — more copies of the app (`rush_more_instances`) — and it does not help, because the copies all wait on the same one place to write the records. The story then asks the student to name the slow part (`rush_bottleneck`) — and the obvious answers are both wrong: blaming the photos (`rush_wrong_guess`) does not help either. The bottleneck is the database (`rush_fixed`), the one place adding copies never fixes. That discovery is the whole lesson, and it is the setup for Stage 6: when the system is under load is exactly when who-can-change-what matters most.

**Paper artifact it replaces:** Scaling model (cards) + reflection note — the student used to lay out cards for "one instance, then three" and write what they thought would happen. The working piece replaces the guess with a real replay and a reflection written from measurements.

**Lesson flow — the five steps:** story (the rush, the copies that do not help, the wrong guess, the real bottleneck) → explore (the student replays the same rush with one instance and then three, and watches the latency numbers) → vocabulary (only now are the words named: *instance* — one copy of the app running; *distributor* — the piece that spreads orders across the copies; *bottleneck* — the one slow part everything waits on; *latency* — how long an order waits) → activity (the build below) → explain it twice (to Jordan, no jargon: "adding more cooks doesn't help if there's only one till — the till is the slow part"; to Alex, with the vocabulary: "three instances behind a distributor, but the database is the bottleneck, so latency only falls until the database saturates").

**Theory first, then build:** before touching the sandbox, the student can already say the trap in plain words: more copies of the fast part never fixes the slow part, and the slow part is usually the one place everything has to write to. The build then measures it: the same rush, one instance and then three, latency falling — and then not falling any further, because the database is the wall. If the student cannot name the bottleneck before replaying, the replay is just numbers — the theory comes first, the measurements prove it.

**Build step:** Replay a peak rush against the sandbox: one instance, then three behind a distributor. Watch latency fall — then find the bottleneck that adding instances does NOT fix.

**Sandbox services:** `compute` pool (from Stage 3) + `distributor` + `metrics` — new. The distributor spreads orders across instances; metrics records latency per replay.

**Commands (built):** the Scaling lab (on top of the `compute` service).
```
python -m lunchrush rush-replay --instances 1 --orders 30
python -m lunchrush rush-replay --instances 3 --orders 30
python -m lunchrush rush-bottleneck        # names the slow part, with evidence
python -m lunchrush rush-reflect           # what scaling fixed, what it did not
```

**Rubric (behavior, not existence):** latency improves with more instances; the database bottleneck is identified, with evidence; no claim that scaling fixes everything; the distributor spreads the load (all three instances serve orders); measurements recorded for both replays; reflection written (what scaling fixed, what it did not).

**Faults (for the tutor / fix cycle):** `more-instances` (the student adds copies of the fast part and expects the rush to clear — the tutor asks what all the copies are waiting on); `blame-photos` (the student names the photos as the cause — the tutor asks what the measurements say is slow); `no-measurement` (scaling claimed without numbers — the tutor asks what the latency was before and after).

**Lab spec (built — `lunchrush/labs/stage5_rush.py`, GUI /lab/scaling):** the student replays the rush with one instance, then three, reads both latency numbers, names the bottleneck from the evidence, and writes the reflection. The tutor asks diagnostic questions when the rubric fails ("Which part got faster? Which part stayed slow?"), never the answer. The fix is to re-run the replay that is missing or re-name the bottleneck from the measurements, then re-run the rubric.

**Explain it twice:** to Jordan — "Adding more cooks doesn't help if there's only one till — the till is the slow part." To Alex — "Three instances behind a distributor, but the database is the bottleneck, so latency only falls until the database saturates."

**Status:** lesson pack + runnable lab — the Scaling lab is built (`lunchrush/labs/stage5_rush.py`, GUI /lab/scaling). The story scenes for this stage already run.

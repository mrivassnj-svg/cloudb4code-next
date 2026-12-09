# Stage 8 — Why Are Orders Slow? [LESSON PACK]

**Business problem:** Customers report slow ordering. Nothing visibly broke — the app runs, releases go out, orders still arrive — but ordering is slow, and guessing why will waste the whole week.

**Where the story comes from:** the story continues straight out of `release_gate`: releases work, the pipeline holds, and now the complaint arrives from the outside — customers saying it is slow. The student has spent seven stages building the system piece by piece, and this stage turns that knowledge around: instead of building something new, the student reads what the system already recorded. The wrong turns are both about guessing: blaming the app without evidence (`slowdown_wrong_guess`), and naming a cause that ignores the evidence (`slowdown_wrong_cause`). The right move is the slow one — `slowdown_evidence`: list what was observed, name what else is needed, and only then name a cause. This stage is the last lesson because it uses everything before it: the telemetry from Stage 2, the latency numbers from Stages 3 and 5, the hop log from Stage 4, the pipeline log from Stage 7. And it hands straight to the capstone: the student who can investigate the system can defend it.

**Paper artifact it replaces:** Investigation worksheet (observations vs conclusions) — the student used to fill in two columns, observations on one side and conclusions on the other, and was marked down for putting a guess in the observations column. The working piece replaces the worksheet with a real investigation against the sandbox's own telemetry: the observations are measurements, not opinions.

**Lesson flow — the five steps:** story (the complaint, the blamed app, the measurements, the wrong cause) → explore (the student reads the telemetry and separates what was measured from what was guessed) → vocabulary (only now are the words named: *observation* — something measured, with a number and a time; *conclusion* — what you think it means, which needs more than one measurement; *evidence* — the extra measurements that would settle it; *metric* — one number the system reports, like latency; *telemetry* — the system's own written record) → activity (the build below) → explain it twice (to Jordan, no jargon: "we don't know yet — we measured this much, and here is what we still need to check before we blame anything"; to Alex, with the vocabulary: "three observations from telemetry, no conclusion from a single metric, two further evidence items before naming a cause").

**Theory first, then build:** before touching the sandbox, the student can already say the rule in plain words: one number never names a cause, and an observation is not a conclusion. The build then makes the student live it: a real slowdown is in the telemetry, the measurements name one slow step, and the cause is only named after the evidence is listed. If the student cannot list three observations without sneaking in a conclusion, the investigation has not started — the theory comes first, the evidence proves it.

**Build step:** Investigate a real slowdown in the sandbox using its telemetry: separate observations from conclusions, list the extra evidence needed, and only then name a cause.

**Sandbox services:** `metrics` (latency, cost, counts) + telemetry log — the telemetry log already exists from Stage 2; this stage adds the metrics readout and the investigation record. The slowdown under investigation is real: it is the system's own recorded latency, not an invented number.

**Commands (built):** the Monitoring lab (readout over the existing telemetry).
```
python -m lunchrush investigate-observe          # three observations, from telemetry
python -m lunchrush investigate-evidence         # two further evidence items needed
python -m lunchrush investigate-conclude --cause "database writes"   # only after the evidence
python -m lunchrush investigate-report           # the written investigation
```

**Rubric (behavior, not existence):** three observations listed; no conclusion drawn from one metric; two further evidence items named; cause named only after evidence; investigation written up; no guessing (no cause named before evidence).

**Faults (for the tutor / fix cycle):** `blame-app` (the cause named without evidence — the tutor asks what was measured); `one-metric` (a conclusion from a single number — the tutor asks what else could explain it); `no-evidence-list` (no further evidence named — the tutor asks what would settle it).

**Lab spec (built — `lunchrush/labs/stage8_investigation.py`, GUI /lab/monitoring):** the student reads the telemetry, writes three observations, lists two further evidence items, and only then names a cause and writes the investigation up. The tutor asks diagnostic questions when the rubric fails ("What did you measure? What else could it be?"), never the answer. The fix is to go back to the telemetry and list the observations or the evidence that is missing, then re-run the rubric.

**Explain it twice:** to Jordan — "We don't know yet — we measured this much, and here is what we still need to check before we blame anything." To Alex — "Three observations from telemetry, no conclusion from a single metric, two further evidence items before naming a cause."

**Status:** lesson pack + runnable lab — the Monitoring lab is built (`lunchrush/labs/stage8_investigation.py`, GUI /lab/monitoring). The story scenes for this stage already run.

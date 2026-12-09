# Stage 7 — How Do We Release an Update? [LESSON PACK]

**Business problem:** LunchRush adds a menu feature and must release it safely. The app changes — it always will — and a bad change pushed live in a hurry can break ordering for every customer at once.

**Where the story comes from:** the story continues straight out of `iam_right`: permissions are settled, the policy is an enforced list, and now the app itself changes. The question is no longer who may change what — it is *how* a change gets out without breaking what already works. The scene `release` puts the student in front of a failing test: ship or fix? Shipping past it is the wrong turn (`release_fail`), and the lesson is the gate (`release_gate`): delivery stops at a human who says yes, deployment does not — and knowing which one you are doing is the whole stage. What the student builds here is what Stage 8 will investigate when it goes wrong: every release leaves a record, and that record is the first thing the investigation reads.

**Paper artifact it replaces:** Ordered pipeline diagram (delivery vs deployment) — the student used to draw the pipeline steps in order and label which ones need a human. The working piece replaces the drawing with a real pipeline that refuses to ship past a failing test.

**Lesson flow — the five steps:** story (the failing test, the shipped mistake, the gate) → explore (the student runs a change through the pipeline and watches where it stops) → vocabulary (only now are the words named: *build* — turning the change into something runnable; *test* — the check that says whether the change works; *approval gate* — the human who says yes before anything goes live; *deploy* — putting the change where customers can reach it; *delivery* — a change ready to go, waiting on a human; *deployment* — a change going out on its own after the tests pass; *rollback* — putting the old version back) → activity (the build below) → explain it twice (to Jordan, no jargon: "nothing goes live until the checks pass and you say yes — and if it breaks, we put the old version back"; to Alex, with the vocabulary: "build, test, gate, deploy, verify — delivery stops at approval, deployment is automatic after green tests, rollback is recorded").

**Theory first, then build:** before touching the sandbox, the student can already say the rule in plain words: a failing test means the change does not go out, and the difference between delivery and deployment is whether a human says yes. The build then enforces it: the pipeline runs a change through every step, stops dead on a failing test, waits at the gate for approval, and records the rollback when a bad version has to come back. If the student cannot say which step needs a human, the pipeline is not understood yet — the theory comes first, the pipeline proves it.

**Build step:** Run a real pipeline: change → build → test → approval gate → deploy → verify. A failing test must stop the pipeline before anything goes live; delivery stops at the human gate, deployment does not.

**Sandbox service:** `pipeline` (build → test → gate → deploy → verify) — new. It writes every run to the telemetry log so Stage 8 can investigate it later.

**Commands (built):** the `pipeline` service + the CI/CD lab.
```
python -m lunchrush pipeline-run --change "add seasonal special"
python -m lunchrush pipeline-run --change "break the menu on purpose"   # test must fail, deploy must stop
python -m lunchrush pipeline-approve --run 2
python -m lunchrush pipeline-rollback --run 2
python -m lunchrush pipeline-log                                        # every run, every step
```

**Rubric (behavior, not existence):** failing test blocks deploy; delivery requires approval; deployment is automatic after tests pass; rollback recorded; verify step confirms the live version; pipeline log complete (every run, every step).

**Faults (for the tutor / fix cycle):** `ship-past-fail` (a deploy despite a failing test — the tutor asks what the test said); `gate-skipped` (a delivery with no approval — the tutor asks who said yes); `no-rollback` (a bad deploy with no way back — the tutor asks what the old version was).

**Lab spec (built — `lunchrush/labs/stage7_pipeline.py`, GUI /lab/cicd):** the student runs a good change through the pipeline to the gate, approves it, and verifies it live; then runs a bad change and watches the pipeline stop at the failing test; then rolls back a bad deploy. The tutor asks diagnostic questions when the rubric fails ("Which step stopped it? Who approved it?"), never the answer. The fix is to re-run the pipeline with the test fixed or the approval given, then re-run the rubric.

**Explain it twice:** to Jordan — "Nothing goes live until the checks pass and you say yes — and if it breaks, we put the old version back." To Alex — "Build, test, gate, deploy, verify — delivery stops at approval, deployment is automatic after green tests, rollback is recorded."

**Status:** lesson pack + runnable lab — the CI/CD lab is built (`lunchrush/labs/stage7_pipeline.py`, GUI /lab/cicd). The story scenes for this stage already run.

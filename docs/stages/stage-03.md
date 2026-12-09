# Stage 3 — How Will Our Application Run? [LESSON PACK]

**Business problem:** LunchRush needs a way to run its ordering application. The app exists now — Stage 2 built the storage it writes to — but nothing runs it. Somebody has to keep the app awake so it can answer when a customer asks.

**Where the story comes from:** the story continues straight out of the Stage 2 handoff (`handoff`): "now build it for real" is done, the bucket and the database hold the business's data, and the next question arrives in the same breath — the app has to *run* somewhere. The student already felt the cost question in Stage 1 (`budget_check`), and it comes back here as a real choice: the budget they named in the venture changes which compute choice the story surfaces first (a low budget is shown the pay-per-use way first). The scene `compute_decision` offers three ways to run the app; picking the always-on machine leads to the wrong turn `compute_bill` — the shocking bill — and back to choose again. The decision the student makes here is the one Stage 4 has to live with: the app they chose how to run is the app the order must travel to.

**Paper artifact it replaces:** Decision cards (VM / Container / Serverless) + written defense — the student used to sort three cards and write a paragraph defending one. The working piece replaces the paragraph with measured numbers and a defense written from them.

**Lesson flow — the five steps:** story (the three compute choices, the bill shock, the trade-off) → explore (the student runs the same job three ways and watches what each one costs in time and money) → vocabulary (only now are the words named: *virtual machine* — a whole computer you rent and leave on; *container* — the app packed with everything it needs; *serverless / function* — the app runs only when asked, and you pay per use; *timeout* — a limit that stops a runaway job) → activity (the build below) → explain it twice (to Jordan, no jargon: "we pay a little every time someone orders, instead of paying all month for a machine that sits idle"; to Alex, with the vocabulary: "serverless, pay-per-use, with a timeout, because our traffic is spiky").

**Theory first, then build:** before touching the sandbox, the student can already say the trade-off in plain words: an always-on machine is simple and always ready but you pay even when nobody orders; a function costs nothing when idle but starts cold and must finish before its timeout. The build then measures it: the same ordering job, three ways, real local latency and simulated cost side by side. If the student cannot name what they would give up for their choice, the defense is not written yet — the theory comes first, the numbers prove it.

**Build step:** Run the ordering app as a local function: register a function, run it with a timeout, compare the three compute choices by measuring real local latency and simulated cost on the same job, and defend the choice in writing.

**Sandbox service:** `compute` (local function runner with timeout) — new. It reuses the telemetry log from Stage 2 for latency and simulated cost.

**Commands (built):** the `compute` service + the Compute lab.
```
python -m lunchrush compute-register --name order-app
python -m lunchrush compute-run --mode vm          # always-on machine
python -m lunchrush compute-run --mode container    # packed app
python -m lunchrush compute-run --mode serverless   # runs only when asked
python -m lunchrush compute-compare                # latency + simulated cost, side by side
python -m lunchrush compute-defend --choice serverless --tradeoff "..."
```

**Rubric (behavior, not existence):** function runs and returns a result; timeout enforced (a slow function is cut off, not left running); latency reported for each of the three modes; simulated cost reported for each of the three modes; all three modes compared on the same job; choice defended with a trade-off (names what was given up).

**Faults (for the tutor / fix cycle):** `timeout-disabled` (a slow function runs forever — the tutor asks what stops a job that never finishes); `bill-surprise` (the always-on machine costed as if it were free — the tutor asks what you pay when nobody orders); `no-comparison` (a defense written without measurements — the tutor asks what the numbers said).

**Lab spec (built — `lunchrush/labs/stage3_compute.py`, GUI /lab/compute):** the student registers one function, runs the same ordering job three ways, reads the comparison, then writes the defense. The tutor asks diagnostic questions when the rubric fails ("Which mode was slowest? Which cost most when idle?"), never the answer. The fix is to re-run the missing mode or re-write the defense from the numbers, then re-run the rubric.

**Explain it twice:** to Jordan — "We pay a little every time someone orders, instead of paying all month for a machine that mostly sits idle." To Alex — "Serverless for spiky traffic, with a timeout, because we pay per use and a stuck job gets cut off."

**Status:** lesson pack + runnable lab — the Compute lab is built (`lunchrush/labs/stage3_compute.py`, GUI /lab/compute). The story scenes for this stage already run.

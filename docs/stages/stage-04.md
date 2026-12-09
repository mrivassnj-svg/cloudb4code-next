# Stage 4 — How Does an Order Travel? [LESSON PACK]

**Business problem:** A customer submits an order and the correct service must receive it. The app runs now — Stage 3 chose how — but an order placed by a customer is useless if it never arrives at the app that handles it.

**Where the story comes from:** the story continues straight out of `compute_right`: the app runs, the choice is made and defended as a trade-off, and the very next scene asks the question that choice created — when a customer places an order, how does it *find* the app at all? The student follows one order (`request_journey`) from its name to the service that answers it, and the wrong turn is right there waiting: guessing a name (`request_wrong_name`) fails cleanly, and the student watches the order travel hop by hop (`request_hops`), each hop written in a log. What the student learns here is the setup for Stage 5: orders travel fine one at a time — the trouble starts when they all arrive at once.

**Paper artifact it replaces:** Ordered journey diagram (DNS → HTTP → API) — the student used to draw the three hops on paper in order. The working piece replaces the drawing with a real routed request and a log that proves each hop happened.

**Lesson flow — the five steps:** story (one order's journey, the wrong name, the hop-by-hop log) → explore (the student sends a request and reads the log to see where it went) → vocabulary (only now are the words named: *name* — what you call a service, the thing you remember; *address* — where it actually lives, the thing the name turns into; *request* — a formatted message asking for something; *service* — the app that answers; *hop* — one step of the journey; *log* — the written record of every hop) → activity (the build below) → explain it twice (to Jordan, no jargon: "your order is like a letter — it needs the right name on it, and we write down every stop it makes"; to Alex, with the vocabulary: "the name resolves to an address, the request travels hop by hop, and every hop is logged").

**Theory first, then build:** before touching the sandbox, the student can already say the journey in plain words: a name is not an address, the name has to turn into an address first, and only then can the message travel to the right place. The build then makes the journey visible: the request is sent, the log shows name → address → answer, and a wrong name fails in the open instead of vanishing. If the student cannot say what happens when the name is wrong, the build has nothing to prove — the theory comes first, the log proves it.

**Build step:** Route a request through the sandbox: resolve a name to an address, send a formatted request, have the right service answer. Log each hop with its latency.

**Sandbox service:** `router` (name resolution + request/response log) — new. It reuses the telemetry log from Stage 2 for per-hop latency.

**Commands (built):** the `router` service + the Networking lab.
```
python -m lunchrush route-resolve --name ordering-service
python -m lunchrush route-send --name ordering-service --order "1x burger"
python -m lunchrush route-send --name wrong-name --order "1x burger"   # must fail cleanly
python -m lunchrush route-log                                          # every hop, with latency
```

**Rubric (behavior, not existence):** request reaches the correct service; every hop logged; a request to a wrong name fails cleanly (no crash, no silent misdelivery); latency recorded per hop; the log reads name → address → answer in order; a second request takes the same path.

**Faults (for the tutor / fix cycle):** `wrong-name` (a request sent to a guessed name — the tutor asks what the name has to turn into first); `hop-not-logged` (a hop missing from the log — the tutor asks how you would know where a lost order stopped); `misdelivered` (a request reaches the wrong service — the tutor asks which name it was sent to).

**Lab spec (built — `lunchrush/labs/stage4_router.py`, GUI /lab/networking):** the student resolves the ordering service's name, sends a real request, reads the log, then deliberately sends one to a wrong name and watches it fail cleanly. The tutor asks diagnostic questions when the rubric fails ("Which hop is missing? What did the wrong name turn into?"), never the answer. The fix is to re-send with the right name or re-log the missing hop, then re-run the rubric.

**Explain it twice:** to Jordan — "Your order is like a letter — it needs the right name on it, and we write down every stop it makes." To Alex — "The name resolves to an address, the request travels hop by hop, and every hop is logged with its latency."

**Status:** lesson pack + runnable lab — the Networking lab is built (`lunchrush/labs/stage4_router.py`, GUI /lab/networking). The story scenes for this stage already run.

# Stage 1 — What Does Our Online Business Need? [LESSON PACK]

**Business problem:** LunchRush wants customers to order online. Right now the business is a name in the owner's head: no way for customers to reach it, nothing for them to see, no record of what anything costs.

**Where the story comes from:** this stage *is* the start of the story — it grows straight out of the venture the student just built. The student named their business, said what they sell and who buys it, and then the story opens on the first morning (`day_one`) and asks: what do you do first? Their answer picks their first move — reach customers (`getting_online`), show what they sell (`catalog_first`), or work out the cost (`budget_check`). There is no previous stage to continue from; the venture is the previous step, and the story carries its answers forward (channel, business type, budget) into every scene after this one.

**Paper artifact it replaces:** Annotated diagram (client, server, cloud) — the student used to draw the three boxes on paper and label them. The working piece replaces the drawing with a real, recorded boundary in the sandbox.

**Lesson flow — the five steps:** story (the first-morning scenes) → explore (the student feels the problem first: customers cannot reach the business, cannot see what it sells) → vocabulary (only now are the words named: *client* — the customer asking; *server* — the app that answers; *cloud* — someone else's computers, named but not used) → activity (the build below) → explain it twice (to Jordan the owner, no jargon: "your customers talk to your app, and your app lives on a computer"; to Alex the technical helper, with the vocabulary: "the client is the customer's phone, the server is our ordering app").

**Theory first, then build:** before touching the sandbox, the student can already say, in their own words, who asks and who answers — the customer asks, the app answers, and the two are separate things that talk to each other. The build then makes that separation real: the boundary is written down in state, not just drawn. If the student cannot say who the client is, the build has nothing to record — the theory comes first, the build proves it.

**Build step:** Stand up the local sandbox and draw the system map as a living diagram: register the business, create the project directory, and record the client/server boundary in state — who the client is, what the server is, and where the cloud would sit (named, never created).

**Sandbox service:** `state` (project directory + metadata). The venture profile already exists by this point; this stage adds the boundary record to it.

**Commands (built):** the `boundary` command (CLI) + the Boundary lab (GUI).
```
python -m lunchrush venture                  # already exists: register the business
python -m lunchrush boundary --client "customer phone" --server "ordering app"
python -m lunchrush status                   # shows the recorded boundary
```

**Rubric (behavior, not existence):** project directory exists; venture profile saved; boundary recorded in state; boundary names a client and a server; boundary says where the cloud would sit (named, not created); no cloud account created.

**Faults (for the tutor / fix cycle):** `boundary-missing` (no boundary recorded — the rubric fails and the tutor asks what the client and the server are); `boundary-backwards` (client and server swapped — the tutor asks who asks and who answers); `cloud-created` (a real cloud account was made — the lab flags it: this course builds local first, the cloud is named, not used).

**Lab spec (built — `lunchrush/labs/stage1_boundary.py`, GUI /lab/boundary):** the student runs `venture` (already works), then records the boundary with one command, then reads it back with `status`. The tutor asks diagnostic questions when the rubric fails ("Who asks for something? Who answers?"), never the answer. The fix is to re-record the boundary the right way round, then re-run the rubric.

**Explain it twice:** to Jordan — "Your customers talk to your app, and your app is a separate thing that answers them." To Alex — "The client is the customer's phone, the server is the ordering app, and the cloud is a named place we are not using yet."

**Status:** lesson pack + runnable lab — the Boundary lab is built (`lunchrush/labs/stage1_boundary.py`, GUI /lab/boundary). The story scenes for this stage already run.

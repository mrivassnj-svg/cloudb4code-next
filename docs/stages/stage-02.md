# Stage 2 — Where Should Our Information Go? [RUNNABLE]

**Business problem:** LunchRush needs to store menu photos and organized order information.

**Where the story comes from:** the story continues straight out of `first_customer` — the first order arrives, the student writes it down *somewhere*, and the storage question is already in their hands before the lesson even names it. The scenes walk the question to its answer: two kinds of information (`storage_decision`), the wrong turn of putting everything in one place (`storage_mistake`), the difference between whole files and searchable records (`storage_explain`), and the split done right (`storage_right`). Between the split and the handoff, the story also plants a question for later (`iam_foreshadow`): a locked cabinet, a ring of different keys — who can change what? That question waits until Stage 6. Then the story stops being a story (`handoff`): everything the student just decided, they now build for real. The decision made in the story — split storage — is the system built in the lab, and the next stage starts from the system the student just built.

**Lesson flow — the five steps:** story (the storage decision, the wrong turn, the explanation, the right split) → explore (the student sorts the 12 data cards into Object Storage / Database before any vocabulary is given) → vocabulary (only now are the words named: *object storage / bucket* — a box that holds whole files; *database* — a table of searchable records; *record* — one row you can find by time or customer) → activity (the build below) → explain it twice (to Jordan, no jargon: "your photos live in a box, your orders live in a list you can search"; to Alex, with the vocabulary: "media as whole objects in the bucket, order records as queryable rows in the database").

**Theory first, then build:** before touching the sandbox, the student can already say the split in plain words: whole files belong in one place, searchable records in another, and mixing them means you can neither find a photo whole nor search an order. The build then proves it: photos retrieved whole with matching hashes, orders queried by time and customer, and the rubric failing the moment either kind of data lands in the wrong place. If the student cannot say why the orders do not belong in the bucket, the build has nothing to prove — the theory comes first, the rubric proves it.

**Paper artifact it replaces:** Storage-sort worksheet (12 data cards into Object Storage / Database).

**Build step:** Provision a bucket and a database. Store menu photos as whole objects in the bucket; store order records as searchable rows in the database. Retrieve and query both. Then inject a fault, diagnose it with the tutor, repair it, and prove it with the rubric.

**Sandbox services:** `bucket` + `orders` database + `iam` + `telemetry` + `rubric` + `tutor`.

**Commands:**
```
python -m lunchrush provision
python -m lunchrush store-photos
python -m lunchrush store-orders
python -m lunchrush get-photo photos/burger.png
python -m lunchrush query-orders --customer Jordan
python -m lunchrush rubric
python -m lunchrush inject-fault orders-in-bucket
python -m lunchrush tutor
python -m lunchrush fix orders
python -m lunchrush rubric
```

**Rubric (behavior, not existence):** photos retrievable whole; orders queryable by time and customer; photos not in the database; orders not in the bucket; app can read the bucket.

**Faults:** `orders-in-bucket` (records misplaced into the bucket), `revoke-read` (app's bucket:read permission revoked).

**Explain it twice:** to Jordan — "Your photos live in a box, your orders live in a list you can search." To Alex — "Media as whole objects in the bucket, order records as queryable rows in the database."

**Status:** fully runnable — this is the proof of the design.

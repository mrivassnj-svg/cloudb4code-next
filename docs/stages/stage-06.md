# Stage 6 — Who Can Change What? [LESSON PACK]

**Business problem:** Staff members need different levels of access. The business is no longer just the owner: somebody updates the menu, somebody else drives orders, and nobody should be able to touch the money except the owner.

**Where the story comes from:** the story continues straight out of `rush_fixed` — and out of a question asked much earlier. Stage 2 already planted it (`iam_foreshadow`): a locked cabinet, a ring of different keys, the owner holding one key and thinking. Now the business has staff and the question returns for real. The student's own venture decides the shape of it: a solo owner gets the customer-data version ("there is no staff yet — it is just you, protecting customer data"), while a team gets the staff-permissions version. The scene `iam_decision` asks the student to write down who can do what; the wrong turn is giving everyone every key (`iam_mistake`); the fix is permissions as an enforced list, with a record (`iam_right`). What the student writes here is the policy Stage 7 has to live under: the release pipeline can only do what the policy allows.

**Paper artifact it replaces:** Permissions table for Jordan, Sam, Riley, Alex — the student used to fill in a table of who may do what. The working piece replaces the table with policy as code: the same table, written so the sandbox enforces it, and every attempt recorded.

**Lesson flow — the five steps:** story (the locked cabinet, everyone holding every key, the enforced list) → explore (the student tries reads and writes as each role and watches which ones are allowed and which are denied) → vocabulary (only now are the words named: *role* — a job, like owner or driver; *permission* — one thing a role may do; *policy* — the whole list of roles and permissions, written down; *allow / deny* — what the policy says when someone tries) → activity (the build below) → explain it twice (to Jordan, no jargon: "the driver can see the orders but cannot change the menu, and the till is yours alone"; to Alex, with the vocabulary: "the policy is a table of roles to permissions, enforced on every read and write, and every denied attempt is logged").

**Theory first, then build:** before touching the sandbox, the student can already say the rule in plain words: nobody gets a key they do not need, and a denied attempt should be a polite "no", not a crash. The build then enforces it: the table becomes code, each role is tried, and the record shows exactly which attempts were allowed and which were denied. If the student cannot say what the driver must *not* be able to do, the policy is not written yet — the theory comes first, the attempts prove it.

**Build step:** Write the IAM policy as code: encode the permissions table, then attempt reads and writes as each role and record which ones the policy allows and denies.

**Sandbox service:** `iam` policy table (already in the sandbox — Stage 2 provisions it and enforces it on every read/write; this stage uses it fully). The lab adds the role-attempt harness that tries actions as each role and records the result.

**Commands (built):** the IAM lab (on top of the existing `iam` service).
```
python -m lunchrush iam-encode --table permissions.json   # the Jordan/Sam/Riley/Alex table, as code
python -m lunchrush iam-attempt --role driver --action change-menu
python -m lunchrush iam-attempt --role owner --action read-finances
python -m lunchrush iam-check                             # every attempt, allowed or denied
```

**Rubric (behavior, not existence):** owner can do everything; content role cannot touch finances; driver cannot change the menu; denied actions fail with a policy error, not a crash; every attempt logged; policy matches the table exactly.

**Faults (for the tutor / fix cycle):** `everyone-admin` (all roles can do everything — the tutor asks which key the driver should not hold); `deny-crashes` (a denied action crashes instead of returning a policy error — the tutor asks what "no" should look like); `policy-drift` (the enforced policy does not match the written table — the tutor asks which one is the truth).

**Lab spec (built — `lunchrush/labs/stage6_iam.py`, GUI /lab/iam):** the student encodes the permissions table as code, attempts a read and a write as each role, reads the allow/deny record, and compares it against the table. The tutor asks diagnostic questions when the rubric fails ("Which role did that? What did the policy say?"), never the answer. The fix is to re-encode the table or re-attempt as the right role, then re-run the rubric.

**Explain it twice:** to Jordan — "The driver can see the orders but cannot change the menu, and the till is yours alone." To Alex — "The policy is a table of roles to permissions, enforced on every read and write, and every denied attempt is logged."

**Status:** lesson pack + runnable lab — the IAM lab is built (`lunchrush/labs/stage6_iam.py`, GUI /lab/iam). The story scenes for this stage already run.

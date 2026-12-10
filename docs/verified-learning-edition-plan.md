# CloudB4Code Next: Verified Learning Edition — Plan

Milestone: prove the system is reliable and prove the student understands
why it works. No new features. This is the next milestone after the
Dec 9, 2026 initial commit (`39d1ee9`, `mrivassnj-svg/cloudb4code-next`).

Source: external review of the Dec 9 repository snapshot, Dec 9, 2026.
The review is fair. Its three "do not claim yet" points are correct:
the platform has not been validated with real learners, it does not
teach real cloud operations end to end, and the reported 142 checks
were a scratch-state run, not a reproducible test suite. The README
already labels the 142-check run "scratch state" — honest, but not a
substitute for committed tests.

Second review, Dec 9, 2026, also of the `39d1ee9` snapshot: it calls
the project "a local, interactive cloud-architecture learning
simulator with a browser interface and CLI" — not a functioning
cloud-training platform yet — and confirms the eight lab modules are
genuinely present, the CLI and browser share application logic, and
the tutor's multiple-choice diagnostic approach is a good design
decision. Its testing/CI findings are SUPERSEDED by Milestone 1
(done, unpushed): the suite and workflow exist in the working copy.
Its development order matches this plan (baseline → distinctions →
student experience → harden browser → real CI/CD → cloud
integrations), except it puts the terminology labels second, before
the two-scores work. Its new contributions folded in below: the exact
three label names (Milestone 3), the real CI/CD pipeline exercise
(Milestone 7), and the browser specifics (Milestone 4).

## Baseline (established Dec 9, 2026)

- Commit: `39d1ee9` on `main`, public repo.
- Python: 3.12.3 here. App is standard-library only; no dependencies.
- Scene rendering needs Blender 5.2.2 (headless Workbench).
- Verified end to end once, scratch state, live server: 142 checks,
  0 failures (README line 317). Every lab: steps → rubric 6/6 →
  fault → rubric drops → fix → 6/6, tutor MCQ wrong-then-correct.
- Known honest limits (unchanged): terminal drills verify Storage
  only; bounty verification covers only the Storage sandbox; seeded
  practice bounties, not live submissions; no real money, escrow, or
  email; legal drafts need a lawyer; E&O/cyber insurance must be
  bought by the operator; no live student run-through or pilot.

## Milestones, in order

### 1. Test suite + CI (Priority 1 — Critical)

- `tests/` directory: unit tests per lab (rubric + fault handling),
  integration tests for CLI and browser workflows, clean-state init,
  repeated execution, malformed/missing state files.
- `.github/workflows/tests.yml`: run on every push.
- Suggested layout from the review:
  `tests/unit/` (one file per lab), `tests/integration/`
  (`test_cli.py`, `test_web.py`, `test_learning_paths.py`),
  `tests/fixtures/`.
- Acceptance: `pytest` green from a clean checkout; CI badge passing;
  the old 142-check scratch run is replaced by a committed suite.

### 2. Two scores per lab (Priority 2 — Critical)

- Separate **system verification** (did the implementation work?)
  from **conceptual understanding** (can the student explain why?).
- Add short written explanations, prediction questions, and transfer
  scenarios. First transfer question (from the review):
  "Your business now stores 50,000 product images and 10 million
  searchable order records. Explain why you would not put both into
  the same storage system." The student defends the decision, not
  just selects an answer.
- Acceptance: every lab reports both scores; a student cannot reach
  full marks on system checks alone.

### 3. Simulated-vs-real labels in the learning material (Priority 3 — High)

- Every activity carries a visible implementation label, using the
  second review's exact three categories:
  - **Local implementation** — what actually runs here: Python,
    SQLite, file storage, measured wall-clock time.
  - **Cloud-service simulation** — what the local code stands in
    for: IAM policy decisions, illustrative billing, cloud service
    behavior.
  - **Real external cloud integration** — actual AWS services, when
    eventually introduced.
- Specific corrections the second review calls out: the bucket is a
  local filesystem directory, not an S3 bucket; the database is
  SQLite, not a managed cloud database; IAM is a locally enforced
  JSON permissions table, not AWS IAM; compute compares locally
  simulated execution modes; CI/CD maintains a local pipeline
  record, it does not build and deploy to a cloud environment.
- The distinction must appear in the lab pages, not only the README.
- Acceptance: no lab page lets a student mistake local SQLite for
  DynamoDB, a JSON IAM policy for AWS IAM, or the local router for a
  cloud network.

### 4. Browser robustness boundary (Priority 4 — High)

- Keep the stdlib HTTP server for the prototype. Before hosting for
  a classroom: per-student state separation, request validation,
  CSRF protection, resource limits. Server stays `127.0.0.1` until
  then. Second review specifics: the server uses ThreadingHTTPServer
  but wraps every GET and POST in a shared lock, which effectively
  serializes requests; the form parser shows no request-body size
  limit; there is no visible authentication or individual student
  sessions; shared application state would let students interfere
  with each other's progress.
- Acceptance: a written security model (`docs/security-model.md`)
  stating exactly what the local server does and does not protect,
  and the checks that must pass before any hosted deployment.

### 5. Bounty Board repositioned (Priority 5 — High)

- Bounty Board becomes an advanced capstone / optional extension,
  not a central learning requirement. Home and stage flows stop
  presenting it as the next step after the labs.
- Legal docs stay clearly labeled DRAFT; real paid work would need
  actual legal, insurance, privacy, payment, and operational review.
- Acceptance: a student can complete the full 8-stage course without
  ever touching the Bounty Board.

### 6. Learning orchestration layer (architecture)

- Formalize the layer between labs and students: what was learned,
  attempted, misunderstood, demonstrated independently, and what
  comes next. Currently the project has strong technical activities
  but no formal record of the learner's understanding over time.
- This is milestone 2's data model, grown up — do it after the two
  scores exist.

### 7. Per-lab enhancements (after the suite)

- Boundary: students draw and defend their own architecture.
- Storage: compare object storage vs relational databases and their
  appropriate uses.
- Compute: repeatable workloads, cost/latency comparison report.
- Networking: visual request-path diagram with failure points.
- Scaling: adjustable workload size and concurrency. (Key lesson:
  more resources do not automatically fix a bottleneck.)
- IAM: least-privilege challenges with unexpected access attempts.
- CI/CD: replace the Boolean `tests_pass` state machine with a real
  implementation exercise (second review): the student changes a
  Python application; the pipeline executes a syntax check; the
  pipeline runs automated tests; a failing test blocks deployment;
  a passing test reaches an approval gate; approved code deploys to
  a local staging directory; a health check verifies the
  deployment; rollback restores the previous working version.
- Monitoring: evidence-based incident reports with measured
  observations. (Key lesson: measurements do not automatically
  establish a cause.)

### 8. Documentation tidy-up

- Add `pyproject.toml` (Python versions, Blender requirement) even
  though the app is stdlib-only.
- Add `docs/architecture.md`, `docs/instructor-guide.md`,
  `docs/student-guide.md`, `docs/evaluation-framework.md`,
  `docs/cloud-service-mapping.md`, `docs/security-model.md`,
  `docs/stages/`, `examples/`.
- Label the Gradio references in `lunchrush/scene_studio/` as legacy
  (the current browser is the stdlib server) or update them.

### 9. Pilot, then real cloud

- Small supervised pilot: measure task completion, misconceptions,
  independence, learning gains. Only after the local simulation is
  reliable, introduce optional AWS exercises with explicit cost and
  security controls.

## Out of scope for this milestone

- No new labs, no new features, no new story lines.
- No real company submissions, payments, escrow, or email.
- No hosted deployment until milestone 4's boundary is met.

## Status

- [x] Milestone 1 — test suite + CI — DONE Dec 9, 2026: 157 tests, all passing in ~25 s (two independent full runs after the bug fixes). CI workflow `.github/workflows/tests.yml` runs pytest on Python 3.11/3.12/3.13 on every push/PR to main; badge added to README. The 2 bugs the suite found are FIXED Dec 9, 2026: (1) corrupt shared JSON (state.json, venture.json, iam.json — plus bounties.json and the record lists, same class) now degrades to the default instead of crashing, same pattern as the per-lab loaders; (2) bounties.verify_fix now refuses without an accepted scope, so no payout without authorization (web endpoint fixed too — it calls verify_fix). The 9 strict-xfail markers were removed; 4 of the 9 tests also needed corrected assertions — their (0, 0, []) guesses were wrong (the fallback evaluates the surviving state: corrupt iam.json falls back to the default policy, which passes; corrupt meta drops only the meta-dependent check) — plus a test-setup bug where the corrupt-web test never created its state dir and xfailed before exercising the web path. Also noted: status() has no "detail" key in Boundary/Compute/CI-CD/Monitoring though the lab contract documents it; Storage STEPS ids are display ids, not do_step ids. FIRST CI RUN (commit 726cc83, Dec 9): 3.11 job failed, pytest exit 4 — `lunchrush/web.py` line 192 had backslashes inside an f-string expression (`_why_not_html` img tag), legal in 3.12 (PEP 701) but a SyntaxError on 3.11, so the module would not import and conftest failed to load; 3.12/3.13 jobs were auto-cancelled by fail-fast. FIXED same day: img tag built by a small helper outside any f-string, plus new regression test `tests/unit/test_py311_compat.py` scanning all source for backslashes inside f-string groups (verified it flags the old line and passes on the fix). Suite now 170 passed, 0 failed, twice. Fix pushed Dec 9 as ce976b9. SECOND CI RUN (same day) failed differently: test (3.12) exit 1 — 4 Scaling tests failed, all on the database-bottleneck check: the mean of twelve ~1 ms DB writes is dominated by rare scheduler spikes (one-copy mean 2.52 ms with 51/16/15 ms spikes vs three-copy 1.14 ms), so the 0.5 ratio on means failed. FIXED same day: the bottleneck comparison now uses the MEDIAN write time (new median_db_ms on each replay record, _db_typical() helper with mean fallback for old saved state; _derive_bottleneck 0.8 and rubric check 2 0.5 both on medians; test asserts medians). Scaling tests pass 15/15 five times in a row; full suite 170 passed, 0 failed, twice. Median-fix pushed Dec 9 as c379921; CI run 48393130426 GREEN — test (3.11), (3.12) and (3.13) all success, 170 tests.
- [ ] Milestone 2 — two scores per lab
- [x] Milestone 3 — simulated-vs-real labels — DONE Dec 9, 2026: every lab page, stage page, terminal drill, and the Bounty Board carries a visible "What runs here" label using the exact three categories; nothing is labelled "Real external cloud integration" (nothing in the app is that yet). Classification verified from code: Boundary/Storage/Monitoring = Local implementation; Networking/IAM/CI-CD = Cloud-service simulation; Compute/Scaling = Mixed. Per-step labels where a step differs (Compute register/run-three/probe, Scaling replay-one/replay-three, IAM encode-table, CI/CD verify, Monitoring telemetry/conclude). Reworded the fiction-as-fact strings the labels would have contradicted: Networking "Send a real order" → "Send a simulated order", "an answer came back" → log-records wording, Boundary "A real cloud account was made" → "A pretend cloud account was made" (fault blurb + tutor question). Deliberately left: the Boundary inject_fault message "The record now says a real cloud account was made" — it describes what the broken record says, lowercase, renders only in Last action after injecting the fault. One deviation: Compute has no separate "probe" step, so the probe label rides on run-three as a second line. Suite now 169 passed, 0 failed (157 + 12 new label tests), twice, verified independently; live pages checked (lab/stage/terminal/bounty labels render).
- [ ] Milestone 4 — browser robustness boundary
- [ ] Milestone 5 — Bounty Board repositioned
- [ ] Milestone 6 — learning orchestration layer
- [ ] Milestone 7 — per-lab enhancements
- [ ] Milestone 8 — documentation tidy-up
- [ ] Milestone 9 — pilot, then real cloud
  - Course rubric (Dec 10, 2026): host in cloud; security VPC; containerize;
    Kubernetes cluster, serverless OK. This is the graded core now, not a
    later nice-to-have.
  - DONE Dec 10, 2026 — containerize (first half): `Dockerfile` +
    `.dockerignore` written (python:3.12-slim, stdlib only, state on a
    volume). The server needed a real change to run in a container: it
    bound 127.0.0.1, which accepts no traffic from a container's network
    interface, so `web serve` and `lunchrush web` now take `--host`
    (default 127.0.0.1; containers pass 0.0.0.0). Verified: 170 tests
    green; smoke test with `--host 0.0.0.0` serves HTTP 200. The
    `docker build` itself has NOT been run — no Docker on this machine.
  - DECIDED Dec 10, 2026 — serverless on AWS Lambda (Michael picked it
    over ECS/EKS). Design: Lambda container image + Lambda Web Adapter
    (no app code changes — the adapter proxies Function URL events to
    the app's own server), state on EFS (the app is file-based: JSON
    files, a SQLite orders DB, a bucket folder — EFS is the documented
    way to give Lambda a shared POSIX file system, so no storage
    rewrite). VPC: private subnets only, no internet gateway, no NAT;
    function SG allows out only NFS 2049 to EFS and HTTPS 443 to the
    CloudWatch Logs VPC endpoint. Built: `Dockerfile.lambda` (base
    images verified live against public ECR: lambda/python:3.12 and
    awsguru/aws-lambda-adapter:0.9.1), `deploy/cloudb4code-next.yaml`
    (20 resources, YAML-checked), `deploy/README.md` (full runbook).
    NOT deployed: no AWS account here; the build, push and deploy
    steps need Michael's AWS account + Docker. Expected cost about
    $15/month while the stack stands (two Logs endpoints dominate).
    Honest limits: Function URL has no auth; two simultaneous users
    can lose each other's JSON update; no Blender in Lambda so
    shopkeeper scenes fall back to generic pictures.

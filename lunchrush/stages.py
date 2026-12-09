"""Stage catalog: the 8 LunchRush lessons as 8 build stages.

Course week = build stage. Each lesson's paper artifact becomes the real
working piece the student builds that week. All 8 stages are fully runnable:
each has a full lesson pack in docs/stages/ (narrative continuation, five-step
lesson flow, theory-first-then-build arc, build step, sandbox service, rubric,
fault ideas, lab spec) and its own runnable lab under lunchrush/labs/. The
track is complete: one story, eight lessons, one build per lesson, each lesson
continuing the same narrative from theory toward practice.
"""

STAGES = [
    {
        "number": 1,
        "title": "What Does Our Online Business Need?",
        "business_problem": "LunchRush wants customers to order online.",
        "paper_artifact": "Annotated diagram (client, server, cloud).",
        "build_step": "Stand up the local sandbox and draw the system map as a "
                      "living diagram: register the business, create the project "
                      "directory, and record the client/server boundary in state.",
        "sandbox_service": "state (project directory + metadata)",
        "rubric_idea": "Project directory exists; client/server boundary documented; "
                       "no cloud account created.",
        "status": "RUNNABLE",
        "lab_label": "Lab runnable — Boundary lab in the Lab tab"
    },
    {
        "number": 2,
        "title": "Where Should Our Information Go?",
        "business_problem": "LunchRush needs to store menu photos and organized order information.",
        "paper_artifact": "Storage-sort worksheet (12 data cards into Object Storage / Database).",
        "build_step": "Provision a bucket and a database. Store menu photos as whole "
                      "objects in the bucket; store order records as searchable rows "
                      "in the database. Retrieve and query both. Then inject a fault, "
                      "diagnose it with the tutor, repair it, and prove it with the rubric.",
        "sandbox_service": "bucket + orders database + IAM + telemetry + rubric + tutor",
        "rubric_idea": "Photos retrievable whole; orders queryable by time and customer; "
                       "photos not in DB; orders not in bucket; app can read the bucket.",
        "status": "RUNNABLE",
        "lab_label": "Lab runnable — build it for real"
    },
    {
        "number": 3,
        "title": "How Will Our Application Run?",
        "business_problem": "LunchRush needs a way to run its ordering application.",
        "paper_artifact": "Decision cards (VM / Container / Serverless) + written defense.",
        "build_step": "Run the ordering app as a local function: register a function, "
                      "run it with a timeout, compare the three compute choices by "
                      "measuring real local latency and simulated cost, and defend "
                      "the choice in writing.",
        "sandbox_service": "compute (local function runner with timeout)",
        "rubric_idea": "Function runs and returns; timeout enforced; latency and "
                       "simulated cost reported; choice defended with a trade-off.",
        "status": "RUNNABLE",
        "lab_label": "Lab runnable — Compute lab in the Lab tab"
    },
    {
        "number": 4,
        "title": "How Does an Order Travel?",
        "business_problem": "A customer submits an order and the correct service must receive it.",
        "paper_artifact": "Ordered journey diagram (DNS → HTTP → API).",
        "build_step": "Route a request through the sandbox: resolve a name to an "
                      "address, send a formatted request, have the right service "
                      "answer. Log each hop with its latency.",
        "sandbox_service": "router (name resolution + request/response log)",
        "rubric_idea": "Request reaches the correct service; every hop logged; "
                       "a request to the wrong name fails cleanly.",
        "status": "RUNNABLE",
        "lab_label": "Lab runnable — Networking lab in the Lab tab"
    },
    {
        "number": 5,
        "title": "What Happens During the Lunch Rush?",
        "business_problem": "More customers order at once during peak hours.",
        "paper_artifact": "Scaling model (cards) + reflection note.",
        "build_step": "Replay a peak rush against the sandbox: one instance, then "
                      "three behind a distributor. Watch latency fall — then find "
                      "the bottleneck that adding instances does NOT fix.",
        "sandbox_service": "compute pool + distributor + metrics",
        "rubric_idea": "Latency improves with more instances; the database bottleneck "
                       "is identified; no claim that scaling fixes everything.",
        "status": "RUNNABLE",
        "lab_label": "Lab runnable — Scaling lab in the Lab tab"
    },
    {
        "number": 6,
        "title": "Who Can Change What?",
        "business_problem": "Staff members need different levels of access.",
        "paper_artifact": "Permissions table for Jordan, Sam, Riley, Alex.",
        "build_step": "Write the IAM policy as code: encode the permissions table, "
                      "then attempt reads and writes as each role and record which "
                      "ones the policy allows and denies.",
        "sandbox_service": "IAM policy table (already in the sandbox; this stage uses it fully)",
        "rubric_idea": "Owner can do everything; content role cannot touch finances; "
                       "driver cannot change the menu; denied actions fail with a "
                       "policy error, not a crash.",
        "status": "RUNNABLE",
        "lab_label": "Lab runnable — IAM lab in the Lab tab"
    },
    {
        "number": 7,
        "title": "How Do We Release an Update?",
        "business_problem": "LunchRush adds a menu feature and must release it safely.",
        "paper_artifact": "Ordered pipeline diagram (delivery vs deployment).",
        "build_step": "Run a real pipeline: change → build → test → approval gate → "
                      "deploy → verify. A failing test must stop the pipeline before "
                      "anything goes live; delivery stops at the human gate, "
                      "deployment does not.",
        "sandbox_service": "pipeline (build → test → gate → deploy → verify)",
        "rubric_idea": "Failing test blocks deploy; delivery requires approval; "
                       "deployment is automatic after tests pass; rollback recorded.",
        "status": "RUNNABLE",
        "lab_label": "Lab runnable — CI/CD lab in the Lab tab"
    },
    {
        "number": 8,
        "title": "Why Are Orders Slow?",
        "business_problem": "Customers report slow ordering.",
        "paper_artifact": "Investigation worksheet (observations vs conclusions).",
        "build_step": "Investigate a real slowdown in the sandbox using its telemetry: "
                      "separate observations from conclusions, list the extra "
                      "evidence needed, and only then name a cause.",
        "sandbox_service": "metrics (latency, cost, counts) + telemetry log",
        "rubric_idea": "Three observations listed; no conclusion drawn from one metric; "
                       "two further evidence items named.",
        "status": "RUNNABLE",
        "lab_label": "Lab runnable — Monitoring lab in the Lab tab"
    },
]


def describe(number):
    """Return the stage dict for a lesson number, or None."""
    for stage in STAGES:
        if stage["number"] == number:
            return stage
    return None

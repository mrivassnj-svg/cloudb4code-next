"""Milestone 3 — Bridge simulation to real cloud services.

Each exercise runs the SAME operation twice:
  1. Against the local simulation (always available, no credentials needed).
  2. Against a real AWS service (requires ``AWS_*`` environment variables).

The comparison output is printed side-by-side so the student can see
exactly where the simulation is faithful and where it diverges.

Design rules
------------
- Stdlib-only: boto3 is imported lazily and gracefully absent.
- Safe: exercises only READ from real AWS or perform benign write-then-
  delete operations on caller-supplied resource names.
- No secrets in state: AWS credentials come from environment variables
  only, never from files the course writes.
- Each exercise is a plain function that returns a CompareResult.

CompareResult
-------------
  local_label:   str   -- name of the local simulation
  real_label:    str   -- name of the real AWS service
  local_result:  str   -- output of the local operation
  real_result:   str   -- output of the real operation (or skip reason)
  real_ran:      bool  -- True when the real call actually executed
  divergences:   list  -- ["field: local=X real=Y", ...]
  notes:         str   -- human-readable commentary on the differences
"""

import os
import time
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------------

@dataclass
class CompareResult:
    local_label: str
    real_label: str
    local_result: str
    real_result: str
    real_ran: bool
    divergences: list = field(default_factory=list)
    notes: str = ""

    def format(self):
        lines = [
            f"{'Local simulation':>22}: {self.local_label}",
            f"{'Real AWS service':>22}: {self.real_label}",
            "",
            f"{'Local result':>22}:",
        ]
        for line in self.local_result.splitlines():
            lines.append(f"  {line}")
        lines += [
            "",
            f"{'Real result':>22}:"
            + (" (did not run — see below)" if not self.real_ran else ""),
        ]
        for line in self.real_result.splitlines():
            lines.append(f"  {line}")
        if self.divergences:
            lines += ["", "Divergences:"]
            for d in self.divergences:
                lines.append(f"  {d}")
        if self.notes:
            lines += ["", "Notes:", f"  {self.notes}"]
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Credential helpers
# ---------------------------------------------------------------------------

def _have_aws_creds():
    """True when the basic AWS credential variables are set."""
    return bool(os.environ.get("AWS_ACCESS_KEY_ID")
                or os.environ.get("AWS_PROFILE")
                or os.environ.get("AWS_ROLE_ARN"))


def _region():
    return os.environ.get("AWS_DEFAULT_REGION", "us-east-1")


def _skip_reason(service):
    return (
        f"Skipped — no AWS credentials found in the environment.\n"
        f"Set AWS_ACCESS_KEY_ID + AWS_SECRET_ACCESS_KEY (or AWS_PROFILE) to run\n"
        f"the real {service} call.  The local simulation ran regardless."
    )


# ---------------------------------------------------------------------------
# Exercise 1 — S3 versus the local bucket
# ---------------------------------------------------------------------------

def s3_vs_local(state, bucket_name=None):
    """Compare: local bucket directory vs AWS S3.

    Local operation: list all keys in the local bucket.
    Real operation:  list up to 10 keys in the named S3 bucket (read-only).

    ``bucket_name`` must be supplied for the real call; without it the
    real call is skipped with an explanation.
    """
    from . import bucket as bucket_mod

    # --- local ---
    keys = bucket_mod.list_keys(state)
    local_result = (
        f"Local bucket directory: {state.bucket_dir}\n"
        f"Keys ({len(keys)}): {', '.join(keys) if keys else '(empty)'}"
    )

    # --- real ---
    if not bucket_name:
        real_result = (
            "Skipped — no bucket_name supplied.\n"
            "Call s3_vs_local(state, bucket_name='your-bucket') to compare."
        )
        return CompareResult(
            local_label="local filesystem directory (lunchrush_state/bucket/)",
            real_label="AWS S3 bucket",
            local_result=local_result,
            real_result=real_result,
            real_ran=False,
            notes=(
                "The local bucket is a plain directory. Each key is a file path. "
                "S3 uses the same key/value API but stores objects in a distributed "
                "object store: no filesystem, no inodes, eventual consistency on "
                "some older operations, and a flat namespace (slashes in keys are "
                "just characters, not real directories)."
            ),
        )
    if not _have_aws_creds():
        return CompareResult(
            local_label="local filesystem directory (lunchrush_state/bucket/)",
            real_label=f"AWS S3 bucket {bucket_name!r}",
            local_result=local_result,
            real_result=_skip_reason("S3"),
            real_ran=False,
        )
    try:
        import boto3
        s3 = boto3.client("s3", region_name=_region())
        resp = s3.list_objects_v2(Bucket=bucket_name, MaxKeys=10)
        s3_keys = [obj["Key"] for obj in resp.get("Contents", [])]
        real_result = (
            f"S3 bucket: {bucket_name}\n"
            f"Keys (up to 10): {', '.join(s3_keys) if s3_keys else '(empty)'}"
        )
        real_ran = True
    except Exception as e:
        real_result = f"Real S3 call failed: {e}"
        real_ran = False

    divergences = []
    local_set = set(keys)
    real_set = set(s3_keys) if real_ran else set()
    if real_ran and local_set != real_set:
        divergences.append(
            f"key sets differ: local has {len(local_set)}, S3 has {len(real_set)}")

    return CompareResult(
        local_label="local filesystem directory (lunchrush_state/bucket/)",
        real_label=f"AWS S3 bucket {bucket_name!r}",
        local_result=local_result,
        real_result=real_result,
        real_ran=real_ran,
        divergences=divergences,
        notes=(
            "The key difference: local uses OS file I/O (synchronous, single-node). "
            "S3 is an HTTP API: each operation is a network call with latency, "
            "rate limits, and IAM authorization that the local bucket omits."
        ),
    )


# ---------------------------------------------------------------------------
# Exercise 2 — Lambda versus the local compute simulation
# ---------------------------------------------------------------------------

def lambda_vs_local(state, function_name=None, payload=None):
    """Compare: local compute simulation vs AWS Lambda.

    Local operation: run the compute simulation's 'run-three' step and
                     measure wall-clock time.
    Real operation:  invoke a Lambda function with a small payload and
                     measure round-trip time.
    """
    from .labs import stage3_compute as compute_lab

    # --- local ---
    t0 = time.monotonic()
    try:
        local_out = str(compute_lab.do_step(state, "run-three"))
    except Exception as e:
        local_out = f"Local compute error: {e}"
    local_ms = round((time.monotonic() - t0) * 1000, 1)
    local_result = (
        f"Local compute simulation\n"
        f"Mode: serverless\n"
        f"Output: {local_out[:200]}\n"
        f"Wall-clock: {local_ms} ms"
    )

    # --- real ---
    if not function_name:
        real_result = (
            "Skipped — no function_name supplied.\n"
            "Call lambda_vs_local(state, function_name='my-function') to compare."
        )
        return CompareResult(
            local_label="local compute simulation (time.sleep mock)",
            real_label="AWS Lambda",
            local_result=local_result,
            real_result=real_result,
            real_ran=False,
            notes=(
                "The local simulation uses time.sleep to fake execution time. "
                "Real Lambda runs your code in a managed container: cold starts "
                "add 100ms–2 s on first invocation, billing is per 1 ms of "
                "execution, and you get real network, real I/O, and real "
                "concurrency limits — none of which the simulation models."
            ),
        )
    if not _have_aws_creds():
        return CompareResult(
            local_label="local compute simulation (time.sleep mock)",
            real_label=f"AWS Lambda function {function_name!r}",
            local_result=local_result,
            real_result=_skip_reason("Lambda"),
            real_ran=False,
        )
    try:
        import boto3, json as _json
        client = boto3.client("lambda", region_name=_region())
        t1 = time.monotonic()
        resp = client.invoke(
            FunctionName=function_name,
            Payload=_json.dumps(payload or {"ping": True}).encode(),
        )
        real_ms = round((time.monotonic() - t1) * 1000, 1)
        body = resp["Payload"].read().decode("utf-8", "replace")
        billed = resp.get("ResponseMetadata", {}).get("HTTPHeaders", {}).get(
            "x-amz-executed-version", "unknown")
        real_result = (
            f"Lambda function: {function_name}\n"
            f"Status: {resp.get('StatusCode')}\n"
            f"Response: {body[:200]}\n"
            f"Round-trip: {real_ms} ms"
        )
        real_ran = True
        divergences = [
            f"wall-clock: local {local_ms} ms vs Lambda round-trip {real_ms} ms",
        ]
    except Exception as e:
        real_result = f"Real Lambda call failed: {e}"
        real_ran = False
        divergences = []

    return CompareResult(
        local_label="local compute simulation (time.sleep mock)",
        real_label=f"AWS Lambda function {function_name!r}",
        local_result=local_result,
        real_result=real_result,
        real_ran=real_ran,
        divergences=divergences,
        notes=(
            "Cold-start latency, billed duration, and VPC attachment overhead "
            "are real Lambda concerns the local simulation cannot reproduce. "
            "The simulation's mock timing is a teaching aid, not a benchmark."
        ),
    )


# ---------------------------------------------------------------------------
# Exercise 3 — Real DNS and HTTP versus simulated networking
# ---------------------------------------------------------------------------

def dns_vs_local(state, hostname=None):
    """Compare: local networking simulation vs real DNS + HTTP.

    Local operation: run the networking lab's 'resolve' step.
    Real operation:  resolve ``hostname`` with socket.getaddrinfo and
                     send one HTTP HEAD request.
    """
    import socket, urllib.request, urllib.error

    from .labs import stage4_router as net_mod

    # --- local ---
    try:
        local_out = str(net_mod.do_step(state, "resolve"))
    except Exception as e:
        local_out = f"Local resolve error: {e}"
    local_result = (
        f"Local networking simulation\n"
        f"Step: resolve\n"
        f"Output: {local_out[:300]}"
    )

    # --- real ---
    target = hostname or "httpbin.org"
    t0 = time.monotonic()
    try:
        addrs = socket.getaddrinfo(target, 80, proto=socket.IPPROTO_TCP)
        ip = addrs[0][4][0] if addrs else "unresolved"
        dns_ms = round((time.monotonic() - t0) * 1000, 1)
        t1 = time.monotonic()
        req = urllib.request.Request(
            f"http://{target}/",
            headers={"User-Agent": "cloudb4code-next-exercise/1.0"},
            method="HEAD")
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                http_status = resp.status
        except urllib.error.HTTPError as e:
            http_status = e.code
        http_ms = round((time.monotonic() - t1) * 1000, 1)
        real_result = (
            f"Real DNS + HTTP\n"
            f"Hostname: {target}\n"
            f"Resolved to: {ip}\n"
            f"DNS round-trip: {dns_ms} ms\n"
            f"HTTP HEAD {target}/: {http_status}\n"
            f"HTTP round-trip: {http_ms} ms"
        )
        real_ran = True
        divergences = [
            "local: simulated fixed addresses; real: live DNS from your network",
            f"real DNS latency: {dns_ms} ms (not modelled locally)",
        ]
    except Exception as e:
        real_result = f"Real DNS/HTTP call failed: {e}"
        real_ran = False
        divergences = []

    return CompareResult(
        local_label="simulated DNS + request log (stage4_router)",
        real_label=f"real DNS + HTTP HEAD to {target!r}",
        local_result=local_result,
        real_result=real_result,
        real_ran=real_ran,
        divergences=divergences,
        notes=(
            "The local simulation uses a fixed address table and an in-memory log. "
            "Real DNS traverses resolvers, caches, and TTLs. Real HTTP adds TLS "
            "handshake time, server processing, and network hops — none of which "
            "the simulation captures."
        ),
    )


# ---------------------------------------------------------------------------
# Exercise 4 — Actual IAM policies versus the local permission table
# ---------------------------------------------------------------------------

def iam_vs_local(state, role_arn=None, action="s3:ListBuckets", resource="*"):
    """Compare: local IAM simulation vs AWS IAM policy simulation.

    Local operation: check the local IAM policy for an action/role.
    Real operation:  call iam.simulate_principal_policy for the action.
    """
    from . import iam as iam_mod

    # --- local ---
    try:
        policy = iam_mod.load(state)
        # Check whether the app role is allowed to read.
        app_read = iam_mod.allowed(state, "app", "read") if policy else None
        local_result = (
            f"Local IAM policy file: {state.iam_path}\n"
            f"Policy loaded: {'yes' if policy else 'no'}\n"
            f"app / read allowed: {app_read}"
        )
    except Exception as e:
        local_result = f"Local IAM read error: {e}"

    # --- real ---
    if not role_arn:
        real_result = (
            "Skipped — no role_arn supplied.\n"
            "Call iam_vs_local(state, role_arn='arn:aws:iam::123456789:role/MyRole')"
            " to compare."
        )
        return CompareResult(
            local_label="local JSON permission table (lunchrush_state/iam.json)",
            real_label="AWS IAM simulate_principal_policy",
            local_result=local_result,
            real_result=real_result,
            real_ran=False,
            notes=(
                "The local policy is a plain JSON dict: {role: {action: allow|deny}}. "
                "AWS IAM evaluates a full policy document with Statements, Conditions, "
                "wildcards, SCPs, and resource-level permissions — none of which the "
                "local table models. The local version teaches the concept; AWS IAM "
                "enforces it in production."
            ),
        )
    if not _have_aws_creds():
        return CompareResult(
            local_label="local JSON permission table (lunchrush_state/iam.json)",
            real_label=f"AWS IAM simulate_principal_policy for {role_arn!r}",
            local_result=local_result,
            real_result=_skip_reason("IAM"),
            real_ran=False,
        )
    try:
        import boto3
        client = boto3.client("iam", region_name=_region())
        resp = client.simulate_principal_policy(
            PolicySourceArn=role_arn,
            ActionNames=[action],
            ResourceArns=[resource],
        )
        results = resp.get("EvaluationResults", [])
        decisions = {r["EvalActionName"]: r["EvalDecision"] for r in results}
        real_result = (
            f"AWS IAM simulate_principal_policy\n"
            f"Role: {role_arn}\n"
            f"Action: {action}\n"
            f"Decision: {decisions.get(action, 'unknown')}"
        )
        real_ran = True
        divergences = [
            "local: single-level {role: {action: allow|deny}}",
            "real: full IAM policy evaluation with Conditions and SCPs",
        ]
    except Exception as e:
        real_result = f"Real IAM call failed: {e}"
        real_ran = False
        divergences = []

    return CompareResult(
        local_label="local JSON permission table (lunchrush_state/iam.json)",
        real_label=f"AWS IAM simulate_principal_policy",
        local_result=local_result,
        real_result=real_result,
        real_ran=real_ran,
        divergences=divergences,
        notes=(
            "Real IAM adds Conditions (MFA required, source IP, time of day), "
            "resource-level restrictions, permission boundaries, and Service "
            "Control Policies.  The local table is a teaching simplification."
        ),
    )


# ---------------------------------------------------------------------------
# Exercise 5 — GitHub Actions versus the simulated CI/CD pipeline
# ---------------------------------------------------------------------------

def cicd_vs_local(state, repo=None, workflow_file=".github/workflows/tests.yml",
                  gh_token=None):
    """Compare: local CI/CD pipeline state vs a GitHub Actions workflow run.

    Local operation: read the local pipeline record (stage7_pipeline).
    Real operation:  fetch the latest workflow run from the GitHub API.
    """
    import urllib.request, urllib.error, json as _json

    from .labs import stage7_pipeline as pipe_mod

    # --- local ---
    try:
        st = pipe_mod.status(state)
        local_result = (
            f"Local CI/CD pipeline state\n"
            f"Stage: {st.get('stage', 'none')}\n"
            f"Live version: {st.get('live_version', 'none')}\n"
            f"Tests pass: {st.get('tests_pass', False)}\n"
            f"Fault: {st.get('fault', 'none')}"
        )
    except Exception as e:
        local_result = f"Local pipeline read error: {e}"

    # --- real ---
    if not repo:
        real_result = (
            "Skipped — no repo supplied.\n"
            "Call cicd_vs_local(state, repo='owner/repo') to compare."
        )
        return CompareResult(
            local_label="local pipeline state file (stage7_pipeline)",
            real_label="GitHub Actions workflow run",
            local_result=local_result,
            real_result=real_result,
            real_ran=False,
            notes=(
                "The local pipeline is a state machine with four Boolean flags. "
                "GitHub Actions runs real jobs on GitHub-hosted runners: each job "
                "is a fresh VM, steps share a workspace, and the YAML defines real "
                "dependency graphs, matrix builds, secrets injection, and artifact "
                "uploads — none of which the local pipeline models."
            ),
        )
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "cloudb4code-next-exercise/1.0",
    }
    if gh_token:
        headers["Authorization"] = f"Bearer {gh_token}"
    elif os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]

    url = (f"https://api.github.com/repos/{repo}/actions/workflows/"
           f"{workflow_file}/runs?per_page=1")
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = _json.loads(resp.read().decode())
        runs = body.get("workflow_runs", [])
        if runs:
            run = runs[0]
            real_result = (
                f"GitHub Actions: {repo}/{workflow_file}\n"
                f"Run #{run['run_number']}: {run['conclusion'] or run['status']}\n"
                f"Branch: {run['head_branch']}\n"
                f"Triggered: {run['event']}\n"
                f"Started: {run['created_at']}"
            )
        else:
            real_result = f"No runs found for {repo}/{workflow_file}."
        real_ran = True
        divergences = [
            "local: single Boolean tests_pass; real: per-step logs and exit codes",
            "local: no actual code executed; real: Python, linters, test runners",
            "local: instant; real: queued, then runs on a fresh VM",
        ]
    except Exception as e:
        real_result = f"GitHub API call failed: {e}"
        real_ran = False
        divergences = []

    return CompareResult(
        local_label="local pipeline state file (stage7_pipeline)",
        real_label=f"GitHub Actions {repo!r}",
        local_result=local_result,
        real_result=real_result,
        real_ran=real_ran,
        divergences=divergences,
        notes=(
            "Every CI/CD system (GitHub Actions, CircleCI, Jenkins) runs your "
            "commands in a clean environment and records pass/fail per step. "
            "The local simulation teaches the concept — gate, approve, deploy, "
            "rollback — without the overhead of a real runner."
        ),
    )

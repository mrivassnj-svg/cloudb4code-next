"""Terminal drills for the LunchRush parallel-build track.

Each stage gets a short drill: a few real AWS CLI commands to read, type,
and understand, next to the matching local sandbox command. The AWS CLI
is open-source software under the Apache License 2.0, so teaching its
commands is fine — and nothing here runs against real AWS. The sandbox is
local, on this computer; there is no real AWS account and no cloud bill.

Honesty rule, enforced in the data: ONLY Stage 2 steps are "verifiable",
because the terminal's check runs the Storage rubric (bucket + orders
database). Every other stage's steps are "read-only": the check does not
cover their labs yet, so the drill is read the AWS command, type it, and
understand it — no check is pretended to run. (The labs themselves are
runnable in the Lab tab; only the terminal check is Stage 2 only.)
"""

import hashlib
import html

from . import bucket, orders as orders_mod
from . import stages as stages_mod

READ_ONLY_MSG = ("read-only drill — no sandbox check exists for this stage yet")

APACHE_NOTE = (
    "The AWS CLI is open-source software under the Apache License 2.0 — "
    "its commands are taught here for learning. Nothing on this page runs "
    "against real AWS: there is no real AWS account, and the sandbox is "
    "local, on this computer."
)

# One-line drill summaries for the index page.
SUMMARIES = {
    1: "Who asks, who answers — identity, buckets, and names.",
    2: "Buckets and tables — store photos whole, query orders by customer.",
    3: "Running the app — functions, machines, and what each one costs.",
    4: "One order's journey — names turning into addresses, hop by hop.",
    5: "The lunch rush — more copies of the app, and the bottleneck they cannot fix.",
    6: "Who can change what — roles, permissions, and the polite \"no\".",
    7: "Releasing an update — build, test, gate, deploy, and the way back.",
    8: "Why are orders slow? — observations first, conclusions only with evidence.",
    "capstone": "The whole system, week by week — defend every trade-off.",
}

# Drill data. Keys 1-8 are stages; "capstone" is the review drill.
# Each step: {"aws", "local", "what", "check"} where "check" is
# "verifiable" (Stage 2 only) or "read-only" (every other stage).
DRILLS = {
    1: [
        {
            "aws": "aws sts get-caller-identity",
            "local": "python -m lunchrush venture",
            "what": "Asks AWS who is signed in — the identity check every session starts with.",
            "check": "read-only",
        },
        {
            "aws": "aws s3 ls",
            "local": "python -m lunchrush status",
            "what": "Lists the buckets in the account — the boxes that hold whole files.",
            "check": "read-only",
        },
        {
            "aws": "aws route53 list-hosted-zones",
            "local": 'python -m lunchrush boundary --client "customer phone" --server "ordering app"',
            "what": "Lists the named places customers reach — the names that turn into addresses.",
            "check": "read-only",
        },
    ],
    2: [
        {
            "aws": "aws s3 mb s3://my-bucket",
            "local": "python -m lunchrush provision",
            "what": "Creates a new bucket — a box that holds whole files.",
            "check": "verifiable",
        },
        {
            "aws": "aws s3 cp photo.png s3://my-bucket/photos/",
            "local": "python -m lunchrush store-photos",
            "what": "Uploads a photo, whole, into the bucket.",
            "check": "verifiable",
        },
        {
            "aws": "aws dynamodb put-item --table-name orders "
                   "--item '{\"id\": {\"S\": \"1\"}}'",
            "local": "python -m lunchrush store-orders",
            "what": "Writes one order record as a searchable row in the orders table.",
            "check": "verifiable",
        },
        {
            "aws": "aws s3 cp s3://my-bucket/photos/photo.png .",
            "local": "python -m lunchrush get-photo photos/burger.png",
            "what": "Downloads a photo back out of the bucket, whole.",
            "check": "verifiable",
        },
        {
            "aws": "aws dynamodb query --table-name orders "
                   "--key-condition-expression \"customer = :c\" "
                   "--expression-attribute-values '{\":c\": {\"S\": \"Jordan\"}}'",
            "local": "python -m lunchrush query-orders --customer Jordan",
            "what": "Finds all the order records for one customer, by name.",
            "check": "verifiable",
        },
    ],
    3: [
        {
            "aws": "aws lambda create-function --function-name order-app "
                   "--runtime python3.12 "
                   "--role arn:aws:iam::123456789012:role/lambda-role "
                   "--handler app.handler --zip-file fileb://order-app.zip",
            "local": "python -m lunchrush compute-register --name order-app",
            "what": "Registers the ordering app as a function — code that runs only when asked.",
            "check": "read-only",
        },
        {
            "aws": "aws lambda invoke --function-name order-app out.json",
            "local": "python -m lunchrush compute-run --mode serverless",
            "what": "Runs the function once and saves its answer in out.json.",
            "check": "read-only",
        },
        {
            "aws": "aws ec2 run-instances --image-id ami-0123456789abcdef0 "
                   "--instance-type t3.micro --count 1",
            "local": "python -m lunchrush compute-run --mode vm",
            "what": "Starts one always-on virtual machine — a whole computer you rent and leave on.",
            "check": "read-only",
        },
        {
            "aws": "aws cloudwatch get-metric-statistics --namespace AWS/Lambda "
                   "--metric-name Duration "
                   "--dimensions Name=FunctionName,Value=order-app "
                   "--start-time 2026-12-08T00:00:00Z --end-time 2026-12-08T23:59:59Z "
                   "--period 3600 --statistics Average",
            "local": "python -m lunchrush compute-compare",
            "what": "Reads how long the function actually took to run, so the three ways of running it can be compared by real numbers.",
            "check": "read-only",
        },
    ],
    4: [
        {
            "aws": "aws route53 list-hosted-zones",
            "local": "python -m lunchrush route-resolve --name ordering-service",
            "what": "Shows the zones where a name is turned into an address.",
            "check": "read-only",
        },
        {
            "aws": "aws apigateway get-rest-apis",
            "local": 'python -m lunchrush route-send --name ordering-service --order "1x burger"',
            "what": "Lists the front doors (APIs) that receive customer requests and pass them to a service.",
            "check": "read-only",
        },
        {
            "aws": "aws logs filter-log-events --log-group-name /aws/apigateway/ordering-service "
                   "--start-time 1765152000000",
            "local": "python -m lunchrush route-log",
            "what": "Reads the written record of every hop a request took, in order.",
            "check": "read-only",
        },
    ],
    5: [
        {
            "aws": "aws autoscaling describe-auto-scaling-groups",
            "local": "python -m lunchrush rush-replay --instances 1 --orders 30",
            "what": "Shows the groups of app copies and how many copies of the app are running in each.",
            "check": "read-only",
        },
        {
            "aws": "aws autoscaling set-desired-capacity "
                   "--auto-scaling-group-name order-app --desired-capacity 3",
            "local": "python -m lunchrush rush-replay --instances 3 --orders 30",
            "what": "Tells the group to run three copies of the app instead of one.",
            "check": "read-only",
        },
        {
            "aws": "aws cloudwatch get-metric-statistics --namespace AWS/ApplicationELB "
                   "--metric-name TargetResponseTime "
                   "--start-time 2026-12-08T11:00:00Z --end-time 2026-12-08T13:00:00Z "
                   "--period 300 --statistics Average",
            "local": "python -m lunchrush rush-bottleneck",
            "what": "Reads how long orders waited during the rush, so you can see which part stayed slow.",
            "check": "read-only",
        },
    ],
    6: [
        {
            "aws": "aws iam list-users",
            "local": "python -m lunchrush iam-encode --table permissions.json",
            "what": "Lists every user (person or role) the account knows about.",
            "check": "read-only",
        },
        {
            "aws": "aws iam simulate-principal-policy "
                   "--policy-source-arn arn:aws:iam::123456789012:user/driver "
                   "--action-names s3:PutObject",
            "local": "python -m lunchrush iam-attempt --role driver --action change-menu",
            "what": "Asks AWS \"would the driver be allowed to do this?\" — without actually trying it.",
            "check": "read-only",
        },
        {
            "aws": "aws iam list-policies --scope Local",
            "local": "python -m lunchrush iam-check",
            "what": "Lists the policies written in this account, so the written table can be checked against what is enforced.",
            "check": "read-only",
        },
    ],
    7: [
        {
            "aws": "aws codepipeline list-pipelines",
            "local": 'python -m lunchrush pipeline-run --change "add seasonal special"',
            "what": "Lists the pipelines that carry a change from code to live.",
            "check": "read-only",
        },
        {
            "aws": "aws codebuild start-build --project-name order-app-build",
            "local": 'python -m lunchrush pipeline-run --change "break the menu on purpose"',
            "what": "Starts a build of the change — turning code into something runnable, and running its tests.",
            "check": "read-only",
        },
        {
            "aws": "aws codepipeline get-pipeline-state --name order-app",
            "local": "python -m lunchrush pipeline-approve --run 2",
            "what": "Shows where each change is in the pipeline, and whether it is waiting at the human gate.",
            "check": "read-only",
        },
        {
            "aws": "aws codepipeline list-pipeline-executions --pipeline-name order-app",
            "local": "python -m lunchrush pipeline-log",
            "what": "Lists every run of the pipeline, step by step, so a bad release can be traced.",
            "check": "read-only",
        },
    ],
    8: [
        {
            "aws": "aws cloudwatch get-metric-statistics --namespace AWS/ApplicationELB "
                   "--metric-name TargetResponseTime "
                   "--start-time 2026-12-08T11:00:00Z --end-time 2026-12-08T13:00:00Z "
                   "--period 300 --statistics Average",
            "local": "python -m lunchrush investigate-observe",
            "what": "Reads the average time orders waited — one measured number, with a time on it.",
            "check": "read-only",
        },
        {
            "aws": "aws logs filter-log-events --log-group-name /aws/lambda/order-app "
                   "--start-time 1765152000000",
            "local": "python -m lunchrush investigate-evidence",
            "what": "Reads the app's own written log lines, to find what else was slow at the same time.",
            "check": "read-only",
        },
        {
            "aws": "aws cloudwatch get-metric-statistics --namespace AWS/DynamoDB "
                   "--metric-name ConsumedWriteCapacityUnits --table-name orders "
                   "--start-time 2026-12-08T11:00:00Z --end-time 2026-12-08T13:00:00Z "
                   "--period 300 --statistics Sum",
            "local": 'python -m lunchrush investigate-conclude --cause "database writes"',
            "what": "Reads how much database writing happened — the extra evidence before naming a cause.",
            "check": "read-only",
        },
    ],
    "capstone": [
        {
            "aws": "aws s3 mb s3://my-bucket",
            "local": "python -m lunchrush provision",
            "what": "Review, Stage 2: the bucket — whole files in one place, searchable records in another.",
            "check": "read-only",
        },
        {
            "aws": "aws lambda invoke --function-name order-app out.json",
            "local": "python -m lunchrush compute-run --mode serverless",
            "what": "Review, Stage 3: the function — the app runs only when asked, and you pay per use.",
            "check": "read-only",
        },
        {
            "aws": "aws iam simulate-principal-policy "
                   "--policy-source-arn arn:aws:iam::123456789012:user/driver "
                   "--action-names s3:PutObject",
            "local": "python -m lunchrush iam-check",
            "what": "Review, Stage 6: the policy — nobody gets a key they do not need.",
            "check": "read-only",
        },
        {
            "aws": "aws codepipeline list-pipelines",
            "local": "python -m lunchrush pipeline-log",
            "what": "Review, Stage 7: the pipeline — nothing goes live until the checks pass and someone says yes.",
            "check": "read-only",
        },
    ],
}


def drill_key_from(value):
    """Parse "1".."8" or "capstone" into a drill key, or None.

    Accepts a string (as it arrives from a URL) or an int 1-8.
    """
    if isinstance(value, int) and not isinstance(value, bool):
        return value if value in DRILLS else None
    if isinstance(value, str):
        v = value.strip().lower()
        if v == "capstone":
            return "capstone"
        if v.isdigit():
            n = int(v)
            return n if n in DRILLS else None
    return None


def _stage_title(key):
    if key == "capstone":
        return "Capstone — Defend the Architecture"
    stage = stages_mod.describe(key)
    if stage:
        return f"Stage {stage['number']} — {stage['title']}"
    return f"Stage {key}"


def _verify_stage2(state, step_index):
    """Run the real sandbox check for one Stage 2 drill step.

    Returns (ok, detail) with ok True/False. Every check reads the
    sandbox's actual state — nothing here is pretended.
    """
    meta = state.load_meta()
    if step_index == 0:  # provision — aws s3 mb
        if state.is_provisioned():
            return True, (f"sandbox provisioned in {state.root} "
                          f"for {meta.get('business', 'LunchRush')}")
        return False, "sandbox not provisioned yet — run: python -m lunchrush provision"
    if step_index == 1:  # store-photos — aws s3 cp (upload)
        photos = meta.get("photos", [])
        if not photos:
            return False, "no photos stored yet — run: python -m lunchrush store-photos"
        bad = []
        for photo in photos:
            try:
                data = bucket.get(state, photo["key"])
                if hashlib.sha256(data).hexdigest() != photo["sha256"]:
                    bad.append(f"{photo['key']}: hash mismatch")
            except PermissionError as e:
                bad.append(f"{photo['key']}: {e}")
            except FileNotFoundError:
                bad.append(f"{photo['key']}: missing from bucket")
        if bad:
            return False, "; ".join(bad)
        return True, f"{len(photos)} photo(s) in the bucket, each retrievable whole"
    if step_index == 2:  # store-orders — aws dynamodb put-item
        n = orders_mod.count(state)
        expected = meta.get("orders_expected", 0)
        if n == 0:
            return False, "no orders in the database yet — run: python -m lunchrush store-orders"
        if expected and n != expected:
            return False, f"{n} order(s) in the database, expected {expected}"
        return True, f"{n} order(s) in the database"
    if step_index == 3:  # get-photo — aws s3 cp (download)
        photos = meta.get("photos", [])
        if not photos:
            return False, "no photos stored yet — run: python -m lunchrush store-photos"
        photo = photos[0]
        try:
            data = bucket.get(state, photo["key"])
        except PermissionError as e:
            return False, str(e)
        except FileNotFoundError:
            return False, f"{photo['key']}: missing from bucket"
        if hashlib.sha256(data).hexdigest() != photo["sha256"]:
            return False, f"{photo['key']}: retrieved bytes do not match the stored hash"
        return True, (f"{photo['key']}: retrieved whole, "
                      f"{len(data)} bytes, hash matches")
    if step_index == 4:  # query-orders — aws dynamodb query
        customer = meta.get("sample_customer", "Jordan")
        try:
            rows = orders_mod.query_by_customer(state, customer)
        except PermissionError as e:
            return False, str(e)
        if not rows:
            return False, (f"no orders found for {customer} — "
                           "run: python -m lunchrush store-orders")
        return True, f"{len(rows)} order(s) found for {customer}"
    return False, "no such drill step"


def verify_step(state, stage_key, step_index):
    """Check one drill step against the sandbox.

    Stage 2 steps run the real check and return (True/False, detail).
    Read-only steps return (None, READ_ONLY_MSG) — no check exists.
    An unknown stage or step returns (False, detail).
    """
    key = drill_key_from(stage_key)
    if key is None or key not in DRILLS:
        return False, "no such drill"
    steps = DRILLS[key]
    if not isinstance(step_index, int) or not 0 <= step_index < len(steps):
        return False, "no such drill step"
    if steps[step_index]["check"] != "verifiable":
        return None, READ_ONLY_MSG
    return _verify_stage2(state, step_index)


def terminal_html(key, state):
    """Page-body HTML for one drill (plain string; user-derived text escaped)."""
    key = drill_key_from(key)
    if key is None or key not in DRILLS:
        return ("<h2>Terminal drills</h2>"
                "<p>No such drill. Pick a stage from the terminal index.</p>")
    meta = state.load_meta()
    business = html.escape(str(meta.get("business", "LunchRush")))
    title = html.escape(_stage_title(key))
    steps = DRILLS[key]

    parts = [f"<h2>Terminal drill — {title}</h2>",
             f"<p>{html.escape(APACHE_NOTE)}</p>",
             "<p>What runs here: the AWS commands are real syntax, but "
             "they are never sent to any cloud — this drill is a "
             "cloud-service simulation you read and type. The local "
             "sandbox command beside each one is the real one, and it "
             "runs on this computer.</p>",
             f"<p>Business: {business}</p>"]
    parts.append("<ol>")
    for i, step in enumerate(steps):
        aws = html.escape(step["aws"])
        local = html.escape(step["local"])
        what = html.escape(step["what"])
        if step["check"] == "verifiable":
            ok, detail = verify_step(state, key, i)
            if ok:
                status = f"&#10003; verified — {html.escape(detail)}"
            else:
                status = f"&#10007; not yet — {html.escape(detail)}"
        else:
            status = READ_ONLY_MSG
        parts.append(
            f"<li><p>{what}</p>"
            f"<pre>{aws}</pre>"
            f"<p>Local sandbox equivalent:</p>"
            f"<pre>{local}</pre>"
            f"<p>Status: {status}</p></li>")
    parts.append("</ol>")
    parts.append("<p><a href=\"/terminal\">All terminal drills</a></p>")
    return "\n".join(parts)


def terminal_index_html():
    """Page-body HTML listing all 8 stage drills + the capstone review."""
    parts = ["<h2>Terminal drills</h2>",
             f"<p>{html.escape(APACHE_NOTE)}</p>",
             "<p>Each drill teaches the real AWS CLI commands for one stage, "
             "next to the matching local sandbox command.</p>",
             "<ol>"]
    for key in list(range(1, 9)) + ["capstone"]:
        title = html.escape(_stage_title(key))
        summary = html.escape(SUMMARIES[key])
        href = f"/terminal/{key}"
        parts.append(
            f"<li><p><a href=\"{href}\">{title}</a> — {summary}</p></li>")
    parts.append("</ol>")
    return "\n".join(parts)

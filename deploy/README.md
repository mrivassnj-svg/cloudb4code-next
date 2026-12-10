# Deploying CloudB4Code Next to AWS Lambda (serverless)

The app runs as a container image on Lambda, behind a public Function
URL, inside a private VPC, with student state on EFS. Nothing here has
been deployed yet: there is no AWS account on the machine that built
these files, so the steps below are untested against real AWS. Run
them once, in order, and report what happens.

## What you need first

- An AWS account. If you use a student/educator account, check its
  limits before you start.
- AWS CLI v2, signed in (`aws sts get-caller-identity` should print
  your account). Pick a region and use it for every command below;
  `us-east-1` is the example.
- Docker, to build the image.
- About $15/month while the stack stands (see Costs). Delete the stack
  when you are not demoing.

## 1. Create the ECR repository (once)

The CloudFormation stack does not create this; the function needs an
image URI at creation time, so the repo comes first.

```bash
aws ecr create-repository --repository-name cloudb4code-next --region us-east-1
```

## 2. Build and push the image

```bash
cd cloudb4code_next
docker build -f Dockerfile.lambda -t cloudb4code-next .
aws ecr get-login-password --region us-east-1 \
  | docker login --username AWS --password-stdin \
    123456789012.dkr.ecr.us-east-1.amazonaws.com
docker tag cloudb4code-next:latest \
  123456789012.dkr.ecr.us-east-1.amazonaws.com/cloudb4code-next:latest
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/cloudb4code-next:latest
```

Replace `123456789012` with your account ID in all three places.
The build itself has not been run yet (no Docker on the build
machine), so the first build may surface a problem — read the error,
it is usually a missing file in the build context.

## 3. Deploy the stack

```bash
aws cloudformation deploy \
  --template-file deploy/cloudb4code-next.yaml \
  --stack-name cloudb4code-next \
  --parameter-overrides \
    ImageUri=123456789012.dkr.ecr.us-east-1.amazonaws.com/cloudb4code-next:latest \
  --capabilities CAPABILITY_IAM \
  --region us-east-1
```

Then get the URL:

```bash
aws cloudformation describe-stacks --stack-name cloudb4code-next \
  --region us-east-1 --query 'Stacks[0].Outputs'
```

Open the `FunctionUrl` in a browser. First load can take a few
seconds (cold start: the container starts, the adapter waits for the
app server, EFS mounts). Build a business, play a scene, run the
Storage lab — then check the state survived by reloading the page.

## 4. Update after a code change

Rebuild and push the image with a new tag (or the same `latest`
tag), then either re-run the deploy command with the new `ImageUri`,
or update the function directly:

```bash
aws lambda update-function-code \
  --function-name cloudb4code-next \
  --image-uri 123456789012.dkr.ecr.us-east-1.amazonaws.com/cloudb4code-next:latest \
  --region us-east-1
```

## 5. Logs and troubleshooting

```bash
aws logs tail /aws/lambda/cloudb4code-next --follow --region us-east-1
```

- `FunctionUrl` returns 502/503 on first load: usually a cold start
  or the adapter's readiness check timing out. Wait a minute and
  reload; check the logs for the app's startup lines.
- Blank page or `EFS mount failed`: check the function is in the
  private subnets and the EFS security group allows 2049 from the
  Lambda security group.
- Saving a shopkeeper shows generic pictures instead of rendering:
  expected. There is no Blender in Lambda, so the app falls back to
  the generic pictures (the same fallback it uses locally without
  Blender).

## Costs (us-east-1, demo use)

- Lambda: inside the free tier (1M requests, 400k GB-seconds/month).
- EFS: about $0.30/GB-month; the state is kilobytes, so pennies.
- CloudWatch Logs VPC endpoints: about $7.20/month each, one per AZ,
  so about $14.40/month. This is most of the bill. A single-AZ variant
  (one subnet, one mount target, one endpoint) halves it — ask before
  doing that, it trades resilience for cost.
- No NAT gateway on purpose: a NAT would add about $32/month, and
  the function needs no internet egress at all.

## Tear down

```bash
aws cloudformation delete-stack --stack-name cloudb4code-next --region us-east-1
aws ecr delete-repository --repository-name cloudb4code-next --force --region us-east-1
```

Deleting the stack deletes the EFS file system and all student state
in it. Export anything you want to keep first (there is no export
button in the app — copy the state out of EFS before you delete).

## Honest limits

- The Function URL has no auth: anyone with the URL can use the app
  and change its state. The app itself has no login, so treat the URL
  like a shared link, not a private classroom.
- Two people using the app at the same instant can lose each other's
  update: the JSON state files are read-modify-write with no lock.
  One student at a time is the safe assumption.
- Blender scene rendering is unavailable in Lambda, so shopkeeper
  scenes show the generic pictures.
- The app's own labels still say "Local implementation" on the lab
  pages — those labels describe the lab simulation, not where the app
  is hosted. The hosting itself is real AWS once this stack is up.

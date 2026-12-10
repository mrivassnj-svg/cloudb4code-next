# CloudB4Code Next — container image.
# Stdlib-only app: no third-party packages to install, so the image is just
# Python plus the repo. Build with:  docker build -t cloudb4code-next .
# Run with:   docker run -p 8000:8000 -v lunchrush_state:/app/lunchrush_state cloudb4code-next
# The volume keeps student state (business, story, lab rubrics, bounties)
# across container restarts; without it every restart starts blank.
FROM python:3.12-slim

WORKDIR /app

# Copy the app. .dockerignore keeps state, tests, docs and caches out.
COPY . /app

EXPOSE 8000

# Persisted student state lives here; mount a volume on it in production.
VOLUME ["/app/lunchrush_state"]

# 0.0.0.0 is required inside a container: a 127.0.0.1 bind accepts no
# traffic from the container's own network interface, so the port would
# be unreachable from the host or from a load balancer.
CMD ["python3", "-m", "lunchrush", "web", "--host", "0.0.0.0", "--port", "8000"]

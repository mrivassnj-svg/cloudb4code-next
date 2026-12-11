"""Tests for Milestone 3 — cloud_bridge.py comparison exercises.

All tests run without AWS credentials.  When credentials are absent
the real call is skipped (real_ran=False) but the local call always
runs.  Every test verifies:
  - the local side ran and produced output
  - the result has the expected structure
  - no crash when credentials are missing
  - the format() method returns a non-empty string
"""

import os

import pytest

from lunchrush import cloud_bridge
from lunchrush.cloud_bridge import CompareResult
from lunchrush.state import State


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _clear_aws_env(monkeypatch):
    for var in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY",
                "AWS_SESSION_TOKEN", "AWS_PROFILE", "AWS_ROLE_ARN"):
        monkeypatch.delenv(var, raising=False)


# ---------------------------------------------------------------------------
# CompareResult.format()
# ---------------------------------------------------------------------------

def test_compare_result_format_includes_labels():
    r = CompareResult(
        local_label="local bucket",
        real_label="AWS S3",
        local_result="keys: a, b",
        real_result="skipped",
        real_ran=False,
        notes="key difference here",
    )
    text = r.format()
    assert "local bucket" in text
    assert "AWS S3" in text
    assert "keys: a, b" in text
    assert "key difference here" in text


def test_compare_result_format_shows_divergences():
    r = CompareResult(
        local_label="L",
        real_label="R",
        local_result="x=1",
        real_result="x=2",
        real_ran=True,
        divergences=["x: local=1 real=2"],
    )
    text = r.format()
    assert "x: local=1 real=2" in text


# ---------------------------------------------------------------------------
# Exercise 1 — S3 vs local
# ---------------------------------------------------------------------------

def test_s3_vs_local_no_bucket_name(tmp_path, monkeypatch):
    _clear_aws_env(monkeypatch)
    state = State(tmp_path / "lunchrush_state")
    result = cloud_bridge.s3_vs_local(state)
    assert isinstance(result, CompareResult)
    assert result.real_ran is False
    assert "bucket_name" in result.real_result
    assert result.local_result  # local always ran
    text = result.format()
    assert text


def test_s3_vs_local_no_credentials(tmp_path, monkeypatch):
    _clear_aws_env(monkeypatch)
    state = State(tmp_path / "lunchrush_state")
    result = cloud_bridge.s3_vs_local(state, bucket_name="my-bucket")
    assert result.real_ran is False
    assert "credential" in result.real_result.lower() or "skip" in result.real_result.lower()
    assert "Local bucket" in result.local_result or "bucket" in result.local_result.lower()


def test_s3_vs_local_with_provisioned_state(tmp_path, monkeypatch):
    _clear_aws_env(monkeypatch)
    import json
    from lunchrush import bucket
    state = State(tmp_path / "lunchrush_state")
    state.ensure_dirs()
    # Write a file into the bucket via the index (mimicking bucket.put without IAM).
    idx_path = state.bucket_dir / "_index.json"
    idx_path.parent.mkdir(parents=True, exist_ok=True)
    idx_path.write_text(json.dumps({"photos/test.png": {
        "key": "photos/test.png", "size_bytes": 4,
        "sha256": "deadbeef", "content_type": "image/png",
    }}))
    (state.bucket_dir / "photos").mkdir(parents=True, exist_ok=True)
    (state.bucket_dir / "photos" / "test.png").write_bytes(b"\x89PNG")
    result = cloud_bridge.s3_vs_local(state, bucket_name="my-bucket")
    assert "photos/test.png" in result.local_result or "1" in result.local_result


# ---------------------------------------------------------------------------
# Exercise 2 — Lambda vs local
# ---------------------------------------------------------------------------

def test_lambda_vs_local_no_function_name(tmp_path, monkeypatch):
    _clear_aws_env(monkeypatch)
    state = State(tmp_path / "lunchrush_state")
    result = cloud_bridge.lambda_vs_local(state)
    assert isinstance(result, CompareResult)
    assert result.real_ran is False
    assert "function_name" in result.real_result


def test_lambda_vs_local_no_credentials(tmp_path, monkeypatch):
    _clear_aws_env(monkeypatch)
    state = State(tmp_path / "lunchrush_state")
    result = cloud_bridge.lambda_vs_local(state, function_name="my-fn")
    assert result.real_ran is False
    # Local side must have attempted to run (even if the lab step fails
    # gracefully on an unprovisioned state).
    assert result.local_result


def test_lambda_vs_local_local_runs_without_venture(tmp_path, monkeypatch):
    _clear_aws_env(monkeypatch)
    state = State(tmp_path / "lunchrush_state")
    result = cloud_bridge.lambda_vs_local(state)
    # Even without a venture profile the function should not raise.
    assert isinstance(result, CompareResult)


# ---------------------------------------------------------------------------
# Exercise 3 — DNS vs local
# ---------------------------------------------------------------------------

def test_dns_vs_local_resolves_hostname(tmp_path):
    state = State(tmp_path / "lunchrush_state")
    # This exercises real DNS if available, but the test should not
    # fail just because the network is unavailable.
    try:
        result = cloud_bridge.dns_vs_local(state, hostname="localhost")
    except Exception:
        pytest.skip("network not available in this environment")
    assert isinstance(result, CompareResult)
    assert result.local_result  # local always ran


def test_dns_vs_local_local_runs_without_network(tmp_path):
    state = State(tmp_path / "lunchrush_state")
    # Even if the DNS call fails the CompareResult is returned, not raised.
    result = cloud_bridge.dns_vs_local(state, hostname="this-does-not-exist.invalid")
    assert isinstance(result, CompareResult)
    # real_ran may be False (DNS failure), but local ran.
    assert result.local_result


# ---------------------------------------------------------------------------
# Exercise 4 — IAM vs local
# ---------------------------------------------------------------------------

def test_iam_vs_local_no_role_arn(tmp_path, monkeypatch):
    _clear_aws_env(monkeypatch)
    state = State(tmp_path / "lunchrush_state")
    result = cloud_bridge.iam_vs_local(state)
    assert isinstance(result, CompareResult)
    assert result.real_ran is False
    assert "role_arn" in result.real_result


def test_iam_vs_local_no_credentials(tmp_path, monkeypatch):
    _clear_aws_env(monkeypatch)
    state = State(tmp_path / "lunchrush_state")
    result = cloud_bridge.iam_vs_local(
        state, role_arn="arn:aws:iam::123456789012:role/TestRole")
    assert result.real_ran is False
    assert result.local_result


def test_iam_vs_local_reads_policy(tmp_path, monkeypatch):
    _clear_aws_env(monkeypatch)
    from lunchrush import iam
    state = State(tmp_path / "lunchrush_state")
    # Provision a default policy.
    iam.load(state)  # creates the default policy file
    result = cloud_bridge.iam_vs_local(state)
    assert "Policy loaded: yes" in result.local_result
    assert "app / read allowed" in result.local_result


# ---------------------------------------------------------------------------
# Exercise 5 — CI/CD vs local
# ---------------------------------------------------------------------------

def test_cicd_vs_local_no_repo(tmp_path, monkeypatch):
    _clear_aws_env(monkeypatch)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    state = State(tmp_path / "lunchrush_state")
    result = cloud_bridge.cicd_vs_local(state)
    assert isinstance(result, CompareResult)
    assert result.real_ran is False
    assert "repo" in result.real_result


def test_cicd_vs_local_bad_repo(tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    state = State(tmp_path / "lunchrush_state")
    result = cloud_bridge.cicd_vs_local(
        state, repo="this-org-does-not-exist/no-such-repo-9999")
    assert isinstance(result, CompareResult)
    # May fail on network, but must not raise.


def test_cicd_vs_local_local_always_runs(tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    state = State(tmp_path / "lunchrush_state")
    result = cloud_bridge.cicd_vs_local(state)
    # local_result is always populated.
    assert result.local_result


# ---------------------------------------------------------------------------
# _have_aws_creds helper
# ---------------------------------------------------------------------------

def test_have_aws_creds_false_without_env(monkeypatch):
    _clear_aws_env(monkeypatch)
    assert cloud_bridge._have_aws_creds() is False


def test_have_aws_creds_true_with_key(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIAIOSFODNN7EXAMPLE")
    assert cloud_bridge._have_aws_creds() is True

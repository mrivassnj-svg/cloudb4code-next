"""Simulated object bucket (Stage 2 storage).

A bucket is a local directory. Each object is a file; an index JSON file
records each object's size and SHA-256 so the rubric can verify a file
was retrieved whole. Reads go through the IAM policy: if the app role's
``bucket:read`` permission is revoked, ``get`` raises PermissionError —
exactly the failure a misconfigured policy causes in the cloud.
"""

import hashlib
import json
from pathlib import Path

from . import iam, telemetry

INDEX_NAME = "_index.json"


def _index_path(state):
    return state.bucket_dir / INDEX_NAME


def _load_index(state):
    p = _index_path(state)
    if not p.exists():
        return {}
    return json.loads(p.read_text())


def _save_index(state, index):
    state.ensure_dirs()
    _index_path(state).write_text(json.dumps(index, indent=2))


def put(state, key, data: bytes, content_type="application/octet-stream"):
    """Store an object whole. Returns its metadata."""
    if not iam.allowed(state, "app", "bucket:write"):
        raise PermissionError("bucket:write denied for role 'app' by IAM policy")
    with telemetry.timed(state, "put-object", telemetry.RATE_PUT_OBJECT, detail=key):
        state.ensure_dirs()
        dest = state.bucket_dir / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        index = _load_index(state)
        index[key] = {
            "key": key,
            "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "content_type": content_type,
        }
        _save_index(state, index)
        return index[key]


def get(state, key) -> bytes:
    """Retrieve an object whole. Raises FileNotFoundError or PermissionError."""
    if not iam.allowed(state, "app", "bucket:read"):
        raise PermissionError("bucket:read denied for role 'app' by IAM policy")
    with telemetry.timed(state, "get-object", telemetry.RATE_GET_OBJECT, detail=key):
        dest = state.bucket_dir / key
        if not dest.exists():
            raise FileNotFoundError(f"object not found in bucket: {key}")
        return dest.read_bytes()


def list_keys(state):
    """All object keys currently in the bucket (excluding the index)."""
    index = _load_index(state)
    return sorted(k for k in index if k != INDEX_NAME)


def delete(state, key):
    if not iam.allowed(state, "app", "bucket:write"):
        raise PermissionError("bucket:write denied for role 'app' by IAM policy")
    dest = state.bucket_dir / key
    if dest.exists():
        dest.unlink()
    index = _load_index(state)
    index.pop(key, None)
    _save_index(state, index)


def object_meta(state, key):
    return _load_index(state).get(key)

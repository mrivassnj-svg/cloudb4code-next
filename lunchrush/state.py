"""Local state handling for the LunchRush sandbox.

All state lives in plain local files under one directory (default
``./lunchrush_state``): a bucket folder, a SQLite orders database, an IAM
policy JSON file, a metadata JSON file, and a telemetry log. No cloud
account, no network, no Docker.
"""

import json
from pathlib import Path

DEFAULT_DIR = Path("lunchrush_state")


class State:
    """Paths and metadata for one sandbox directory."""

    def __init__(self, root):
        self.root = Path(root)
        self.bucket_dir = self.root / "bucket"
        self.db_path = self.root / "orders.db"
        self.iam_path = self.root / "iam.json"
        self.meta_path = self.root / "state.json"
        self.telemetry_path = self.root / "telemetry.jsonl"
        self.venture_path = self.root / "venture.json"
        self.tutor_log_path = self.root / "tutor_log.json"
        # Milestone 2: learner architecture
        self.student_path = self.root / "student.json"
        self.progress_path = self.root / "progress.json"

    def ensure_dirs(self):
        self.bucket_dir.mkdir(parents=True, exist_ok=True)
        self.root.mkdir(parents=True, exist_ok=True)

    def load_meta(self):
        default = {"provisioned": False, "business": "LunchRush",
                   "photos": [], "orders_expected": 0, "fault": None}
        if not self.meta_path.exists():
            return default
        try:
            return json.loads(self.meta_path.read_text())
        except (ValueError, OSError):
            # Corrupt state file: degrade to "not provisioned" instead
            # of crashing — same pattern as the per-lab state loaders.
            return default

    def save_meta(self, meta):
        self.ensure_dirs()
        self.meta_path.write_text(json.dumps(meta, indent=2))

    def is_provisioned(self):
        return self.load_meta().get("provisioned", False)

"""Offline regression coverage for the existing desktop repair reporter."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import jarvis_repair_runtime as repair


class RepairReporter(unittest.TestCase):
    def test_sanitizes_event_and_deduplicates_fingerprint(self):
        secret = "secret-value-for-test"
        with TemporaryDirectory() as tmp, patch.object(repair, "EVENT_FILE", Path(tmp) / "events.jsonl"):
            error = RuntimeError(f"API_KEY={secret}")
            self.assertTrue(repair.record_exception("offline-test", error))
            self.assertTrue(repair.record_exception("offline-test", error))
            raw = repair.EVENT_FILE.read_text(encoding="utf-8")
            self.assertNotIn(secret, raw)
            first, second = map(json.loads, raw.splitlines())
            self.assertIn("[REDACTED]", first["message"])
            self.assertEqual(first["fingerprint"], second["fingerprint"])
            self.assertNotEqual(first["event_id"], second["event_id"])

    def test_unavailable_log_destination_does_not_raise(self):
        with TemporaryDirectory() as tmp:
            file_path = Path(tmp) / "ordinary-file"
            file_path.touch()
            with patch.object(repair, "EVENT_FILE", file_path / "events.jsonl"):
                self.assertFalse(repair.record_exception("offline-test", RuntimeError("test")))

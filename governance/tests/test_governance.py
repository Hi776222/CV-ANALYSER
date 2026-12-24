import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from governance.privacy.pseudonymization import pseudonymize
from governance.privacy import data_subject_requests
from governance.audit import audit_logger


class TestPseudonymization(unittest.TestCase):

    def test_same_identifier_same_secret(self):
        with patch.dict(os.environ, {"PSEUDONYMIZATION_SECRET": "test-secret"}):
            first = pseudonymize("candidate-123")
            second = pseudonymize("candidate-123")
        self.assertEqual(first, second)

    def test_different_secrets_different_results(self):
        with patch.dict(os.environ, {"PSEUDONYMIZATION_SECRET": "secret-one"}):
            first = pseudonymize("candidate-123")

        with patch.dict(os.environ, {"PSEUDONYMIZATION_SECRET": "secret-two"}):
            second = pseudonymize("candidate-123")

        self.assertNotEqual(first, second)

    def test_missing_secret_rejected(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                pseudonymize("candidate-123")

    def test_empty_identifier_rejected(self):
        with patch.dict(os.environ, {"PSEUDONYMIZATION_SECRET": "test-secret"}):
            with self.assertRaises(ValueError):
                pseudonymize(" ")


class TestDataSubjectRequests(unittest.TestCase):

    def test_request_is_registered_without_deletion(self):
        with tempfile.TemporaryDirectory() as tmp:
            test_file = Path(tmp) / "requests.jsonl"

            with patch.object(data_subject_requests, "REQUEST_FILE", test_file):
                result = data_subject_requests.register_request(
                    "pseudo-abc123",
                    "deletion"
                )

            self.assertEqual(result["status"], "RECEIVED_PENDING_REVIEW")
            self.assertEqual(result["execution"], "NOT_EXECUTED")
            self.assertTrue(test_file.exists())

    def test_invalid_request_rejected(self):
        with self.assertRaises(ValueError):
            data_subject_requests.register_request(
                "pseudo-abc123",
                "invalid_request"
            )


class TestAuditLogger(unittest.TestCase):

    def test_audit_event_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            test_file = Path(tmp) / "audit.jsonl"

            with patch.object(audit_logger, "AUDIT_FILE", test_file):
                audit_logger.log_event(
                    "access_denied",
                    "user-test",
                    "raw_cv",
                    "denied"
                )

            self.assertTrue(test_file.exists())
            self.assertIn("access_denied", test_file.read_text(encoding="utf-8"))

    def test_unsupported_event_rejected(self):
        with self.assertRaises(ValueError):
            audit_logger.log_event(
                "unknown_event",
                "user-test",
                "raw_cv",
                "denied"
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)

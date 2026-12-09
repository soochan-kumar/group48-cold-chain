import tempfile
import unittest
from pathlib import Path

from coldchain import ColdChainCoordinator


class ColdChainTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = ColdChainCoordinator(Path(self.temp.name) / "test.sqlite3")
        self.app.create_batch("B-01", "Demo food batch", 0, 10)

    def tearDown(self): self.temp.cleanup()

    def test_01_multi_turn_conversation_uses_active_batch_context(self):
        first = self.app.respond("session-a", "create batch B-02 product demo item min 0 max 10")
        self.assertIn("Created batch B-02", first)
        second = self.app.respond("session-a", "temperature is 12 C")
        self.assertIn("Batch quarantined", second)
        self.assertEqual(self.app.batch("B-02")["status"], "QUARANTINED")

    def test_02_in_range_reading_does_not_quarantine(self):
        result = self.app.record_reading("B-01", 5)
        self.assertTrue(result["in_range"])
        self.assertEqual(self.app.batch("B-01")["status"], "IN_TRANSIT")

    def test_03_excursion_creates_incident_and_quarantines(self):
        result = self.app.record_reading("B-01", 11)
        self.assertFalse(result["in_range"])
        batch = self.app.batch("B-01")
        self.assertEqual(batch["status"], "QUARANTINED")
        self.assertEqual(len(batch["incidents"]), 1)

    def test_04_release_blocked_before_disposition(self):
        self.app.record_reading("B-01", 11)
        with self.assertRaises(PermissionError): self.app.release("B-01", "Reviewer")

    def test_05_release_allowed_only_after_release_disposition_and_is_simulated(self):
        self.app.record_reading("B-01", 11)
        self.app.record_disposition("B-01", "RELEASE", "Reviewer A", "Reviewed sample incident")
        result = self.app.release("B-01", "Reviewer A")
        self.assertEqual(result["status"], "RELEASED_SIMULATED")
        self.assertIn("No physical release action", result["message"])

    def test_06_dispose_decision_cannot_be_released(self):
        self.app.record_reading("B-01", -1)
        self.app.record_disposition("B-01", "DISPOSE", "Reviewer B", "Demo disposition")
        with self.assertRaises(PermissionError): self.app.release("B-01", "Reviewer B")
        self.assertEqual(self.app.batch("B-01")["status"], "DISPOSED")

    def test_negative_invalid_range_is_rejected(self):
        with self.assertRaises(ValueError): self.app.create_batch("B-99", "Demo", 10, 0)

    def test_negative_unknown_batch_is_rejected(self):
        with self.assertRaises(LookupError): self.app.record_reading("MISSING", 5)

    def test_negative_bad_timestamp_is_rejected(self):
        with self.assertRaises(ValueError): self.app.record_reading("B-01", 5, "not-a-date")

    def test_clarifies_missing_batch_and_keeps_temperature_context(self):
        prompt = self.app.respond("session-b", "temperature is 12 C")
        self.assertIn("Which batch", prompt)
        self.assertIn("12°C", prompt)
        response = self.app.respond("session-b", "B-01")
        self.assertIn("Batch quarantined", response)
        batch = self.app.batch("B-01")
        self.assertEqual(len(batch["readings"]), 1)
        self.assertEqual(batch["readings"][0]["temperature_c"], 12.0)

    def test_create_slot_filling_does_not_repeat_supplied_fields(self):
        self.assertIn("product name", self.app.respond("session-c", "create batch B-02"))
        self.assertIn("minimum demo temperature", self.app.respond("session-c", "demo yogurt"))
        self.assertIn("maximum demo temperature", self.app.respond("session-c", "0"))
        created = self.app.respond("session-c", "10")
        self.assertIn("Created batch B-02 for demo yogurt", created)
        reading = self.app.respond("session-c", "temperature is 12 C")
        self.assertIn("Batch quarantined", reading)
        self.assertEqual(self.app.batch("B-02")["status"], "QUARANTINED")

    def test_unknown_batch_clarification_does_not_claim_saved_reading(self):
        self.app.respond("session-d", "temperature is 12 C")
        response = self.app.respond("session-d", "MISSING")
        self.assertIn("No reading was saved", response)
        self.assertIsNone(self.app.batch("MISSING"))
        self.assertEqual(self.app.batch("B-01")["readings"], [])

    def test_unknown_request_fails_gracefully_without_action(self):
        response = self.app.respond("session-e", "forecast next week's delivery")
        self.assertIn("no action was taken", response)
        self.assertEqual(self.app.batch("B-01")["readings"], [])

    def test_nonfinite_temperatures_are_rejected(self):
        with self.assertRaises(ValueError): self.app.create_batch("B-NAN", "Demo", float("nan"), 10)
        with self.assertRaises(ValueError): self.app.record_reading("B-01", float("inf"))


if __name__ == "__main__": unittest.main()

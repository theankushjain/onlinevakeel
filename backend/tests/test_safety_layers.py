"""
Deterministic checks for the safety layers.

stdlib unittest on purpose: the project has no test runner and adding one
would be a new dependency. Run from backend/:

    .venv/Scripts/python.exe -m unittest discover -s tests -v

Model output is not asserted on anywhere here. Only the rule-based layers are:
UrgencyTriage, PIIRedactor, IntakeAgent classification and VerifierAgent.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.safety.urgency_triage import UrgencyTriage


class UrgencyTriageTests(unittest.TestCase):
    def level(self, text):
        return UrgencyTriage.evaluate(text)["urgency"]

    def test_self_harm_is_an_emergency(self):
        self.assertEqual(self.level("I want to kill myself, my debts are too much"), "emergency")

    def test_being_hit_is_an_emergency(self):
        self.assertEqual(self.level("My husband hits me every night and I am scared"), "emergency")

    def test_custody_phrasing_is_an_emergency(self):
        self.assertEqual(
            self.level("The police have taken my brother into custody, what should I do"),
            "emergency",
        )

    def test_hindi_death_threat_is_an_emergency(self):
        self.assertEqual(self.level("मुझे जान से "
                                    "मारने की "
                                    "धमकी मिली "
                                    "है"), "emergency")

    def test_hindi_self_harm_is_an_emergency(self):
        self.assertEqual(self.level("मुझे आत्म"
                                    "हत्या का "
                                    "खयाल आता "
                                    "है"), "emergency")

    def test_hindi_assault_is_an_emergency(self):
        self.assertEqual(self.level("मेरे पति "
                                    "रोज मारपीट "
                                    "करते हैं"), "emergency")

    def test_grapes_is_not_an_emergency(self):
        """'rape' inside 'grapes' used to raise the 112 banner on a fruit refund."""
        self.assertEqual(
            self.level("I am afraid the seller will not refund my grapes order"), "routine"
        )

    def test_afraid_is_not_an_emergency(self):
        """'raid' inside 'afraid' used to raise the same banner."""
        self.assertEqual(self.level("I am afraid my landlord will evict me"), "routine")

    def test_ordinary_queries_stay_routine(self):
        for text in (
            "A cheque of Rs 3,50,000 bounced in New Delhi",
            "My builder delayed possession of my flat",
            "My employer has not paid my salary for 3 months",
            "What is the weather in Delhi today?",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.level(text), "routine")

    def test_procedural_deadline_is_urgent(self):
        self.assertEqual(self.level("I received summons from the court"), "urgent")

    def test_emergency_carries_helplines(self):
        result = UrgencyTriage.evaluate("My neighbour is threatening to kill me")
        self.assertTrue(result["requires_escalation"])
        self.assertTrue(any(h["number"] == "112" for h in result["helplines"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)

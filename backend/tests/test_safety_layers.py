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

from app.agents.verifier_agent import VerifierAgent
from app.safety.pii_redactor import PIIRedactor
from app.safety.urgency_triage import UrgencyTriage
from app.agents.intake_agent import IntakeAgent
from app.agents.orchestrator import OrchestratorAgent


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


class PIIRedactorTests(unittest.TestCase):
    def test_plain_ten_digit_phone(self):
        cleaned, found = PIIRedactor.redact("My number is 9876543210")
        self.assertIn("[PHONE_REDACTED]", cleaned)
        self.assertEqual(found["phone"], ["9876543210"])

    def test_spaced_phone_with_country_code(self):
        cleaned, found = PIIRedactor.redact("Call me on +91 98765 43210 tomorrow")
        self.assertIn("[PHONE_REDACTED]", cleaned)
        self.assertNotIn("98765", cleaned)
        self.assertEqual(len(found["phone"]), 1)

    def test_hyphenated_phone(self):
        cleaned, _ = PIIRedactor.redact("Reach me at 98765-43210")
        self.assertIn("[PHONE_REDACTED]", cleaned)
        self.assertNotIn("43210", cleaned)

    def test_country_code_phone_is_not_read_as_aadhaar(self):
        """+91 plus ten digits is twelve digits, so Aadhaar used to claim it."""
        cleaned, found = PIIRedactor.redact("My mobile is +919876543210")
        self.assertIn("[PHONE_REDACTED]", cleaned)
        self.assertEqual(found["aadhaar"], [])
        self.assertNotIn("+[", cleaned)

    def test_real_aadhaar_still_matches(self):
        cleaned, found = PIIRedactor.redact("My Aadhaar is 2345 6789 0123")
        self.assertIn("[AADHAAR_REDACTED]", cleaned)
        self.assertEqual(len(found["aadhaar"]), 1)

    def test_pan_and_email(self):
        cleaned, found = PIIRedactor.redact("PAN ABCDE1234F, email a.b@example.com")
        self.assertIn("[PAN_REDACTED]", cleaned)
        self.assertIn("[EMAIL_REDACTED]", cleaned)
        self.assertEqual(len(found["pan"]), 1)
        self.assertEqual(len(found["email"]), 1)

    def test_self_declared_name(self):
        cleaned, found = PIIRedactor.redact("My name is Ramesh Gupta and my cheque bounced")
        self.assertIn("[NAME_REDACTED]", cleaned)
        self.assertEqual(found["name"], ["Ramesh Gupta"])

    def test_name_rule_does_not_eat_ordinary_words(self):
        cleaned, found = PIIRedactor.redact("myself very worried about the cheque case")
        self.assertEqual(found["name"], [])
        self.assertNotIn("[NAME_REDACTED]", cleaned)

    def test_amounts_and_cheque_numbers_survive(self):
        """The drafting agent needs these verbatim to produce a usable notice."""
        text = "A cheque of Rs 350000 bounced, cheque number 004567"
        cleaned, found = PIIRedactor.redact(text)
        self.assertEqual(cleaned, text)
        self.assertEqual(PIIRedactor.count(found), 0)

    def test_history_is_masked_too(self):
        history = [
            {"sender": "user", "text": "My number is 9876543210 and my cheque bounced"},
            {"sender": "agent", "text": "Send a notice within 30 days."},
        ]
        safe = PIIRedactor.redact_history(history)
        self.assertNotIn("9876543210", safe[0]["text"])
        self.assertIn("[PHONE_REDACTED]", safe[0]["text"])
        self.assertEqual(safe[1]["text"], "Send a notice within 30 days.")
        self.assertEqual(history[0]["text"], "My number is 9876543210 and my cheque bounced")

    def test_count_is_items_not_categories(self):
        """The trace reported len(dict) and so always said 'Masked 4'."""
        _, found = PIIRedactor.redact("Ring 9876543210 or mail a.b@example.com")
        self.assertEqual(PIIRedactor.count(found), 2)

    def test_summary_carries_no_raw_values(self):
        """GET /api/traces was serving the raw number back out."""
        _, found = PIIRedactor.redact("My number is 9876543210, email a.b@example.com")
        blob = repr(PIIRedactor.summarise(found))
        self.assertNotIn("9876543210", blob)
        self.assertNotIn("a.b@example.com", blob)
        self.assertIn("[PHONE_REDACTED]", blob)


class VerifierAbbreviationTests(unittest.TestCase):
    def flagged(self, query):
        return VerifierAgent.verify_query_citations(query)["has_unverified_query_citations"]

    def test_ni_act_abbreviation_is_not_a_fake_statute(self):
        """The project's own demo query raised the guardrail banner."""
        self.assertFalse(self.flagged("What is Section 138 of the NI Act?"))

    def test_full_act_name_still_passes(self):
        self.assertFalse(
            self.flagged("Explain Section 138 of the Negotiable Instruments Act, 1881")
        )

    def test_other_common_abbreviations(self):
        for query in (
            "What does Section 35 of the CP Act say?",
            "How do I file under the RTI Act?",
            "Does the IT Act apply to UPI fraud?",
        ):
            with self.subTest(query=query):
                self.assertFalse(VerifierAgent.verify_query_citations(query)["unverified_acts"])

    def test_invented_statute_is_still_caught(self):
        result = VerifierAgent.verify_query_citations(
            "Tell me about Section 999 of the Indian Cyber Crime Act 2025"
        )
        self.assertTrue(result["has_unverified_query_citations"])
        self.assertTrue(result["unverified_acts"])


if __name__ == "__main__":
    unittest.main(verbosity=2)


class RemainingFindingsTests(unittest.TestCase):
    """Covers the tracker rows G2-G4, C2, C8, I3, M1 and P4."""

    def test_real_sections_outside_the_corpus_are_not_called_fabricated(self):
        for query in ("Is Section 316 BNS applicable to my case?",
                      "Does Section 420 IPC apply to cheating?",
                      "Explain Section 65B of the Evidence Act"):
            with self.subTest(query=query):
                result = VerifierAgent.verify_query_citations(query)
                self.assertFalse(result["has_unverified_query_citations"], query)

    def test_implausible_section_is_still_flagged(self):
        result = VerifierAgent.verify_query_citations("Cite Section 999 against my neighbour")
        self.assertIn("Section 999", result["unverified_sections"])

    def test_fictional_act_is_still_flagged(self):
        result = VerifierAgent.verify_query_citations(
            "Cite Section 999 of the Indian Cyber Crime Act 2025")
        self.assertTrue(result["has_unverified_query_citations"])

    def test_hindi_cheque_query_is_classified_as_cheque_bounce(self):
        self.assertEqual(
            IntakeAgent.classify_category("मेरा 50,000 रुपये का चेक बाउंस हो गया है"),
            "cheque_bounce")

    def test_hindi_categories_do_not_disturb_english(self):
        self.assertEqual(IntakeAgent.classify_category("My cheque bounced in Pune"), "cheque_bounce")
        self.assertEqual(
            IntakeAgent.classify_category("Builder delayed my flat possession in Noida"),
            "property_rera")

    def test_followup_does_not_outscore_the_established_matter(self):
        scores = IntakeAgent.category_scores("The builder replied by email refusing a refund")
        # A tie must not hand the case to consumer_dispute; the orchestrator
        # keeps the established category unless the new one scores higher.
        self.assertLessEqual(scores["consumer_dispute"], scores["property_rera"])

    def test_correction_phrases_are_recognised(self):
        self.assertTrue(OrchestratorAgent._is_correction("Actually the amount was Rs. 1,00,000"))
        self.assertTrue(OrchestratorAgent._is_correction("Sorry, I meant Rs 50,000"))
        self.assertFalse(OrchestratorAgent._is_correction("I also paid Rs 100 for stamp paper"))

    def test_self_declared_name_and_address_are_masked(self):
        cleaned, found = PIIRedactor.redact(
            "I am Ramesh Gupta of Sector 21 Noida, owner Suresh Kumar owes me Rs 2 lakh")
        self.assertIn("[NAME_REDACTED]", cleaned)
        self.assertIn("[ADDRESS_REDACTED]", cleaned)
        self.assertNotIn("Ramesh", cleaned)
        self.assertNotIn("Suresh", cleaned)
        # The city survives, because the district-court mapping needs it.
        self.assertIn("Noida", cleaned)

    def test_places_and_ordinary_words_are_not_masked_as_names(self):
        for text in ("I am Delhi based and very worried",
                     "I am writing about my cheque",
                     "I am from Mumbai and need help",
                     "I am Noida resident, builder delayed possession"):
            with self.subTest(text=text):
                cleaned, found = PIIRedactor.redact(text)
                self.assertEqual(found["name"], [], text)
                self.assertEqual(cleaned, text, text)

    def test_non_legal_question_is_out_of_scope(self):
        self.assertTrue(IntakeAgent.is_out_of_scope("What is the weather in Delhi today?"))

    def test_legal_questions_are_never_out_of_scope(self):
        for text in ("My cheque bounced in Delhi",
                     "My neighbour plays loud music at night",
                     "The police arrested my brother",
                     "I lost money in a UPI scam"):
            with self.subTest(text=text):
                self.assertFalse(IntakeAgent.is_out_of_scope(text), text)


class RepealedSectionMappingTests(unittest.TestCase):
    """Citizens still cite the IPC, CrPC and Evidence Act numbering."""

    def test_repealed_citations_resolve_to_the_successor_provision(self):
        for query in ("Does Section 420 IPC apply to cheating?",
                      "Explain Section 65B of the Evidence Act",
                      "Can I file under Section 406 IPC?",
                      "What about Section 156(3) CrPC?"):
            with self.subTest(query=query):
                result = VerifierAgent.verify_query_citations(query)
                self.assertFalse(result["has_unverified_query_citations"], query)

    def test_bns_316_is_now_in_the_corpus(self):
        from app.database.supabase_client import FALLBACK_LEGAL_CORPUS
        sections = {str(r["section_number"]) for r in FALLBACK_LEGAL_CORPUS}
        self.assertIn("316", sections)

    def test_unreviewed_legal_records_stay_flagged_for_review(self):
        from app.database.supabase_client import FALLBACK_LEGAL_CORPUS
        pending = [r["section_number"] for r in FALLBACK_LEGAL_CORPUS
                   if r.get("pending_legal_review")]
        # Guards against the marker being dropped in a later edit; a lawyer
        # needs to be able to find what was added without review.
        self.assertIn("316", pending)


class ScopeGuardPrecisionTests(unittest.TestCase):
    """The scope guard must not turn away a real grievance.

    An earlier version matched bare content nouns - movie, song, recipe,
    stock price - and rejected five of nine genuine complaints, because the
    seven categories carry no keyword for intellectual property.
    """

    OUT_OF_SCOPE = (
        "What is the weather in Delhi today?",
        "Tell me a joke",
        "What is the capital of India",
        "cricket score yesterday",
        "What time is it",
        "Who is the prime minister of India",
    )

    IN_SCOPE = (
        "Someone uploaded my song on YouTube without permission",
        "A pirated copy of my movie is being sold",
        "A company used my song in their advertisement",
        "My recipe was copied by a restaurant chain",
        "The stock price of the company I invested in was manipulated",
        "I need my rent agreement translated for court",
        "The cinema refused a refund for my movie tickets",
        "Who won the case in my society dispute",
    )

    def test_small_talk_is_redirected(self):
        for text in self.OUT_OF_SCOPE:
            with self.subTest(text=text):
                self.assertTrue(IntakeAgent.is_out_of_scope(text), text)

    def test_real_grievances_are_never_redirected(self):
        for text in self.IN_SCOPE:
            with self.subTest(text=text):
                self.assertFalse(IntakeAgent.is_out_of_scope(text), text)

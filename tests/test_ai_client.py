import unittest
from unittest.mock import Mock, patch

from ai_client import _conversation_messages, _parse_followups, context_followups, AIProviderError, _safe_provider_error


class AIClientTests(unittest.TestCase):
    def test_parse_followups_and_strip_tag(self):
        raw = 'A down payment reduces the loan amount.\nFOLLOWUPS: ["Show a 30% down payment", "Compare a 15-year tenure"]'
        answer, followups = _parse_followups(raw)
        self.assertEqual(answer, "A down payment reduces the loan amount.")
        self.assertEqual(followups, ["Show a 30% down payment", "Compare a 15-year tenure"])

    def test_missing_followup_tag(self):
        answer, followups = _parse_followups("Here is the answer without a follow-up tag.")
        self.assertIn("without a follow-up", answer)
        self.assertEqual(followups, [])

    def test_followups_tied_to_house_question(self):
        result = context_followups("Can I afford a ₹1 crore house?", "The EMI may be high.")
        self.assertIn("What if I increase the down payment?", result)

    def test_provider_error_is_clear_and_does_not_include_key(self):
        response = Mock()
        response.status_code = 401
        response.json.return_value = {"error": {"message": "invalid API key"}}
        error = _safe_provider_error("Groq", response=response)
        self.assertIsInstance(error, AIProviderError)
        self.assertIn("API key was rejected", str(error))

    def test_conversation_context_keeps_prior_turns(self):
        history = [
            {"role": "user", "content": "My income is ₹1,50,000"},
            {"role": "assistant", "content": "Understood. What purchase are you considering?"},
            {"role": "user", "content": "Could I afford an SUV?"},
        ]
        messages = _conversation_messages(history, "Could I afford an SUV?", research_context="Reuters: recent auto finance report")
        self.assertIn("Reuters: recent auto finance report", messages[0]["content"])
        self.assertEqual(messages[1]["content"], "My income is ₹1,50,000")
        self.assertEqual(messages[-1]["content"], "Could I afford an SUV?")
        self.assertEqual(messages[-1]["role"], "user")


if __name__ == "__main__":
    unittest.main()

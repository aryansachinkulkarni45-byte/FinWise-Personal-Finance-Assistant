import unittest

from finance_logic import classify_intent, extract_amount, format_inr, get_response


class FinanceLogicTests(unittest.TestCase):
    def test_extract_amount_formats(self):
        self.assertEqual(extract_amount("Income is ₹20,000"), 20000)
        self.assertEqual(extract_amount("I earn Rs. 25k"), 25000)
        self.assertEqual(extract_amount("monthly expenses 1.5 lakh"), 150000)

    def test_format_inr(self):
        self.assertEqual(format_inr(123456), "₹1,23,456")
        self.assertEqual(format_inr(123456.5), "₹1,23,456.50")

    def test_intents(self):
        self.assertEqual(classify_intent("Create a budget for 20000"), "budget")
        self.assertEqual(classify_intent("Calculate my emergency fund"), "emergency")
        self.assertEqual(classify_intent("What is an SIP?"), "sip")
        self.assertEqual(classify_intent("What's the weather?"), "fallback")

    def test_budget_response_calculations(self):
        response = get_response("Create a budget for ₹20,000")
        self.assertIn("₹10,000", response)
        self.assertIn("₹6,000", response)
        self.assertIn("₹4,000", response)

    def test_emergency_response_calculations(self):
        response = get_response("Emergency fund for monthly expenses of 10000")
        self.assertIn("₹30,000", response)
        self.assertIn("₹60,000", response)

    def test_fallback(self):
        self.assertIn("not sure", get_response("Tell me a joke").lower())


if __name__ == "__main__":
    unittest.main()

import unittest

from finwise_engine import (
    classify_intent,
    extract_amount,
    format_inr,
    get_response,
    monthly_emi,
    offline_followups,
)


class FinWiseEngineTests(unittest.TestCase):
    def test_format_indian_currency(self):
        self.assertEqual(format_inr(123456), "₹1,23,456")
        self.assertEqual(format_inr(10000000), "₹1,00,00,000")

    def test_parse_rupees_lakh_crore_and_k(self):
        self.assertEqual(extract_amount("I earn Rs. 25k"), 25000)
        self.assertEqual(extract_amount("Income is ₹20,000"), 20000)
        self.assertEqual(extract_amount("My expenses are 1.5 lakh"), 150000)
        self.assertEqual(extract_amount("House price is 1cr"), 10000000)
        self.assertEqual(extract_amount("house worth ₹1 crore"), 10000000)

    def test_house_affordability_recognizes_1cr_as_property_price(self):
        question = "What should be my salary to afford house of 1cr so that i can manage emi easily"
        self.assertEqual(classify_intent(question), "house_affordability")
        answer = get_response(question)
        self.assertIn("₹1,00,00,000", answer)
        self.assertIn("₹20,00,000", answer)
        self.assertIn("property price", answer.lower())
        mixed = get_response("What salary do I need for a house of 1cr if I currently earn ₹1,50,000?")
        self.assertIn("₹1,00,00,000", mixed)

    def test_house_value_not_confused_with_salary_if_both_are_present(self):
        answer = get_response("What salary do I need for a house of 1cr if I currently earn ₹1,50,000?")
        self.assertIn("Property price | ₹1,00,00,000", answer)

    def test_plural_car_query_and_income(self):
        question = "Suggest me some cars which i can buy if my monthly income is 150000"
        self.assertEqual(classify_intent(question), "vehicle_affordability")
        answer = get_response(question)
        self.assertIn("EMI", answer)

    def test_budget(self):
        answer = get_response("Create a budget for ₹20,000 monthly income")
        self.assertIn("₹10,000", answer)
        self.assertIn("₹6,000", answer)
        self.assertIn("₹4,000", answer)

    def test_emergency_fund(self):
        answer = get_response("My monthly essential expenses are ₹10,000. Calculate emergency fund")
        self.assertIn("₹30,000", answer)
        self.assertIn("₹60,000", answer)

    def test_intent_topics(self):
        cases = {
            "How to improve my CIBIL score?": "credit_score",
            "Explain Section 80C": "tax_80c",
            "Compare petrol, CNG and EV": "vehicle_comparison",
            "Should I rent vs buy a house?": "rent_vs_buy",
            "How does SIP work?": "sip",
            "Explain compound interest": "compound_interest",
            "How do I pay off debt?": "debt_payoff",
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                self.assertEqual(classify_intent(question), expected)

    def test_general_loan_emi_calculation(self):
        answer = get_response("Calculate EMI for a ₹10 lakh loan at 9% for 5 years")
        self.assertIn("Monthly EMI", answer)
        self.assertIn("Total repayment", answer)

    def test_followups_are_topic_specific(self):
        followups = offline_followups("house_affordability", "What salary for 1cr house?")
        self.assertIn("What if I increase the down payment?", followups)
        self.assertNotIn("Create a monthly budget", followups)

    def test_emi_zero_interest(self):
        self.assertAlmostEqual(monthly_emi(120000, 0, 12), 10000)

    def test_fallback_is_transparent(self):
        answer = get_response("Tell me a joke")
        self.assertIn("couldn't confidently match", answer)
        self.assertIn("Offline", answer)


if __name__ == "__main__":
    unittest.main()

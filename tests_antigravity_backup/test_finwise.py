"""
Automated tests for FinWise – Personal Finance Assistant.

Covers:
1. Indian currency formatting (format_inr)
2. INR amount extraction across formats (₹20,000, Rs. 20000, 2.5 lakh, etc.)
3. All 8 required conversational intents + missing/invalid input edge cases
4. End-to-end Streamlit UI verification via st.testing.v1.AppTest
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_client import ask_free_ai, parse_ai_followups  # noqa: E402
from finwise_engine import (  # noqa: E402
    detect_intent,
    extract_amounts,
    format_inr,
    generate_response,
)


class TestCurrencyAndParsing(unittest.TestCase):
    """Tests for Indian currency formatting and INR amount extraction."""

    def test_format_inr_indian_numbering(self) -> None:
        self.assertEqual(format_inr(500), "₹500")
        self.assertEqual(format_inr(10000), "₹10,000")
        self.assertEqual(format_inr(100000), "₹1,00,000")
        self.assertEqual(format_inr(1250000), "₹12,50,000")
        self.assertEqual(format_inr(10000000), "₹1,00,00,000")
        self.assertEqual(format_inr(-2500), "-₹2,500")

    def test_extract_amounts_various_formats(self) -> None:
        self.assertEqual(extract_amounts("I earn ₹20,000 per month"), [20000.0])
        self.assertEqual(extract_amounts("My income is Rs. 20000"), [20000.0])
        self.assertEqual(extract_amounts("Rs 20,000 monthly"), [20000.0])
        self.assertEqual(extract_amounts("20000 per month"), [20000.0])
        self.assertEqual(extract_amounts("I earn 25k monthly"), [25000.0])
        self.assertEqual(extract_amounts("Budget for 1.5 lakh"), [150000.0])

    def test_extract_amounts_ignores_percentages_and_durations(self) -> None:
        self.assertEqual(extract_amounts("What is 50-30-20 budget?"), [])
        self.assertEqual(extract_amounts("Save 20% over 6 months"), [])


class TestChatbotIntents(unittest.TestCase):
    """Tests for all 8 required chatbot capabilities and edge cases."""

    def test_1_greeting(self) -> None:
        resp = generate_response("Hello")
        self.assertEqual(resp.intent, "greeting")
        self.assertIn("FinWise", resp.content)
        self.assertIn("rule-based", resp.content.lower())

    def test_2_monthly_budget_planner(self) -> None:
        resp = generate_response("I earn ₹20,000 per month. Create a budget.")
        self.assertEqual(resp.intent, "budget")
        self.assertEqual(len(resp.metrics), 3)
        self.assertEqual(resp.metrics[0]["value"], "₹10,000")
        self.assertEqual(resp.metrics[1]["value"], "₹6,000")
        self.assertEqual(resp.metrics[2]["value"], "₹4,000")
        self.assertEqual(len(resp.table_data), 4)

    def test_2b_budget_missing_amount(self) -> None:
        resp = generate_response("Create a monthly budget for me")
        self.assertEqual(resp.intent, "budget")
        self.assertEqual(resp.metrics, [])
        self.assertIn("monthly income", resp.content.lower())

    def test_3_expense_management(self) -> None:
        resp = generate_response("How can I reduce my monthly expenses?")
        self.assertEqual(resp.intent, "expense_management")
        self.assertIn("Needs", resp.content)
        self.assertIn("Wants", resp.content)
        self.assertTrue(len(resp.table_data) >= 3)

    def test_4_savings_assistant_with_and_without_income(self) -> None:
        resp_general = generate_response("How much should I save every month?")
        self.assertEqual(resp_general.intent, "savings")
        self.assertIn("20%", resp_general.content)

        resp_income = generate_response("I earn Rs. 30,000, how much should I save?")
        self.assertEqual(resp_income.intent, "savings")
        self.assertEqual(resp_income.metrics[1]["value"], "₹6,000")

    def test_5_emergency_fund_calculator(self) -> None:
        resp = generate_response(
            "My monthly essential expenses are ₹10,000. Calculate my emergency fund."
        )
        self.assertEqual(resp.intent, "emergency_fund")
        self.assertEqual(resp.metrics[1]["value"], "₹30,000")
        self.assertEqual(resp.metrics[2]["value"], "₹60,000")
        self.assertIn("general planning guidelines", resp.content.lower())

    def test_6_sip_education(self) -> None:
        resp = generate_response("What is an SIP?")
        self.assertEqual(resp.intent, "sip_education")
        self.assertIn("Rupee-Cost Averaging", resp.content)
        self.assertIn("never guaranteed", resp.content.lower())

        resp_stable = generate_response("Which sips are good which will act as stable")
        self.assertEqual(resp_stable.intent, "sip_education")
        self.assertIn("Index", resp_stable.content)
        self.assertEqual(len(resp_stable.table_data), 3)

    def test_7_financial_education_topics(self) -> None:
        for query, expected_word in [
            ("What is inflation?", "purchasing power"),
            ("Explain compound interest", "interest on interest"),
            ("What is simple interest?", "principal"),
            ("What is budgeting?", "50-30-20"),
            ("What is the difference between saving and investing?", "Saving"),
        ]:
            resp = generate_response(query)
            self.assertEqual(resp.intent, "financial_education")
            self.assertIn(expected_word.lower(), resp.content.lower())

    def test_8_fallback_handling(self) -> None:
        resp = generate_response("What is the weather in Mumbai today?")
        self.assertEqual(resp.intent, "fallback")
        self.assertIn("rule-based educational assistant", resp.content.lower())

    def test_negative_amount_validation(self) -> None:
        resp = generate_response("I earn ₹-5000 per month. Create a budget.")
        self.assertTrue(resp.is_error)
        self.assertEqual(detect_intent("I earn ₹-5000 per month. Create a budget."), "budget")

    def test_9_car_and_emi_affordability(self) -> None:
        resp = generate_response(
            "What should be ideal car for me to buy so I can manage emi easily on my monthly salary"
        )
        self.assertEqual(resp.intent, "loan_emi")
        self.assertIn("20-4-10", resp.content)
        self.assertTrue(len(resp.table_data) >= 3)

        resp_salary = generate_response("My salary is ₹60,000. What car EMI can I afford?")
        self.assertEqual(resp_salary.intent, "loan_emi")
        self.assertEqual(resp_salary.metrics[0]["value"], "₹6,000")
        self.assertEqual(resp_salary.metrics[1]["value"], "₹9,000")
        self.assertTrue(len(resp_salary.table_data) >= 3)

    def test_9b_session_context_memory(self) -> None:
        ctx: dict[str, float] = {}
        generate_response("I earn ₹1,00,000 per month. Create a budget.", user_context=ctx)
        self.assertEqual(ctx.get("monthly_income"), 100000.0)

        follow_up = generate_response("What car should I buy to manage EMI easily?", user_context=ctx)
        self.assertEqual(follow_up.intent, "loan_emi")
        self.assertEqual(follow_up.metrics[0]["value"], "₹10,000")
        self.assertEqual(follow_up.metrics[1]["value"], "₹15,000")
        self.assertTrue(len(follow_up.table_data) >= 3)

    def test_10_general_personal_finance_topics(self) -> None:
        for query, expected in [
            ("What is a CIBIL credit score?", "300 to 900"),
            ("Why do I need health insurance?", "hospitalisation"),
            ("How does Section 80C tax saving work?", "1,50,000"),
            ("Explain FD and PPF", "Public Provident Fund"),
            ("How should I pay off debt?", "Avalanche"),
        ]:
            resp = generate_response(query)
            self.assertEqual(resp.intent, "financial_education")
            self.assertIn(expected.lower(), resp.content.lower())

    def test_11_fuel_comparison_cng_petrol_ev(self) -> None:
        resp = generate_response("should i go for cng or petrol or electric")
        self.assertEqual(resp.intent, "loan_emi")
        self.assertIn("Petrol", resp.content)
        self.assertIn("CNG", resp.content)
        self.assertIn("Electric", resp.content)
        self.assertEqual(len(resp.table_data), 3)

    def test_12_ai_client_missing_key_graceful(self) -> None:
        text, err = ask_free_ai("Google Gemini (Free API)", "Hello", api_key="")
        self.assertIsNone(text)
        self.assertIsNotNone(err)

    def test_13_house_affordability_salary_calculation(self) -> None:
        ctx: dict[str, float] = {}
        resp = generate_response(
            "What should be my salary to afford house of 1cr so that i can manage emi easily",
            user_context=ctx,
        )
        self.assertEqual(resp.intent, "loan_emi")
        self.assertEqual(resp.metrics[0]["value"], "₹20,00,000")
        self.assertNotIn("monthly_income", ctx)

    def test_14_parse_ai_followups(self) -> None:
        raw = (
            "Here is your detailed answer about home loans.\n\n"
            'FOLLOWUPS: ["What is stamp duty on ₹1 Cr?", "How to save ₹20L down payment?"]'
        )
        clean, followups = parse_ai_followups(raw)
        self.assertEqual(clean, "Here is your detailed answer about home loans.")
        self.assertEqual(len(followups), 2)
        self.assertIn("What is stamp duty on ₹1 Cr?", followups.values())


class TestStreamlitAppUI(unittest.TestCase):
    """Headless UI tests using Streamlit AppTest."""

    def test_initial_load_and_chat_flow(self) -> None:
        app_path = str(PROJECT_ROOT / "app.py")
        at = AppTest.from_file(app_path, default_timeout=20).run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["messages"]), 0)

        # Submit a budget query via chat_input
        at.chat_input[0].set_value("I earn ₹20,000 per month. Create a budget.").run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["messages"]), 2)
        self.assertEqual(at.session_state["messages"][0]["role"], "user")
        self.assertEqual(at.session_state["messages"][1]["role"], "assistant")
        self.assertTrue(len(at.metric) >= 3)

        # Click a sidebar quick action button (Emergency Fund)
        at.sidebar.button(key="qa_emergency").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["messages"]), 4)

        # Clear conversation via sidebar clear button
        at.sidebar.button(key="sidebar_clear_chat").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["messages"]), 0)


if __name__ == "__main__":
    unittest.main()

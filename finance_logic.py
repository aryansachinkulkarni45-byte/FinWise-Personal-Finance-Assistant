"""Pure finance and intent logic for FinWise.

This module deliberately uses transparent, rule-based logic and no external APIs.
"""
from __future__ import annotations

import re
from typing import Optional


def format_inr(value: float | int) -> str:
    """Format a number using Indian digit grouping, e.g. ₹1,23,456.78."""
    amount = float(value)
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    whole = int(amount)
    decimal = round(amount - whole, 2)
    if decimal >= 1:
        whole += 1
        decimal = 0
    text = str(whole)
    if len(text) > 3:
        last_three = text[-3:]
        remaining = text[:-3]
        groups = []
        while len(remaining) > 2:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        if remaining:
            groups.insert(0, remaining)
        text = ",".join(groups + [last_three])
    suffix = f".{int(round(decimal * 100)):02d}" if decimal else ""
    return f"{sign}₹{text}{suffix}"


def extract_amount(message: str) -> Optional[float]:
    """Extract the first plausible currency amount, supporting 20k and 1.5 lakh."""
    pattern = re.compile(
        r"(?<![\w.])(?:₹\s*|rs\.?\s*)?"
        r"(\d+(?:,\d{3})*(?:\.\d+)?)\s*"
        r"(k|thousand|l|lakh|lakhs)?(?!\w)",
        re.IGNORECASE,
    )
    match = pattern.search(message)
    if not match:
        return None
    try:
        value = float(match.group(1).replace(",", ""))
    except ValueError:
        return None
    suffix = (match.group(2) or "").lower()
    if suffix in {"k", "thousand"}:
        value *= 1_000
    elif suffix in {"l", "lakh", "lakhs"}:
        value *= 100_000
    return value if value > 0 else None


def classify_intent(message: str) -> str:
    """Classify a message into a supported FinWise intent."""
    text = message.lower().strip()
    if re.fullmatch(r"(hi|hello|hey|good morning|good afternoon|good evening)[!. ]*", text):
        return "greeting"
    if any(term in text for term in ("emergency fund", "emergency savings", "rainy day fund")):
        return "emergency"
    if any(term in text for term in ("budget", "allocate my income", "divide my income", "monthly income")):
        return "budget"
    if any(term in text for term in ("sip", "systematic investment plan", "mutual fund")):
        return "sip"
    if "inflation" in text or "purchasing power" in text:
        return "inflation"
    if any(term in text for term in ("compound interest", "compounding")):
        return "compound_interest"
    if "simple interest" in text:
        return "simple_interest"
    if any(term in text for term in ("expense", "spending", "spend", "cut costs", "reduce costs")):
        return "expenses"
    if any(term in text for term in ("save", "savings", "saving")):
        return "savings"
    if any(term in text for term in ("help", "what can you do", "options")):
        return "help"
    return "fallback"


def get_response(message: str) -> str:
    """Return a Markdown response for a supported or unsupported user query."""
    intent = classify_intent(message)
    amount = extract_amount(message)

    if intent == "greeting":
        return (
            "Hello! 👋 Welcome to **FinWise**.\n\n"
            "I can help you create a budget, understand expenses, build a savings habit, "
            "estimate an emergency fund, and learn basic financial concepts. "
            "What would you like to work on today?"
        )

    if intent == "budget":
        if amount is None:
            return (
                "I can build a simple monthly budget for you. Please share your **monthly take-home income**.\n\n"
                "For example: `My monthly income is ₹25,000`."
            )
        needs, wants, savings = amount * 0.50, amount * 0.30, amount * 0.20
        return (
            f"### Your illustrative monthly budget\n\n"
            f"Using a **50 / 30 / 20 guideline** for monthly income of **{format_inr(amount)}**:\n\n"
            f"| Category | Guide | Suggested amount |\n|---|---:|---:|\n"
            f"| Needs – rent, food, transport, bills | 50% | {format_inr(needs)} |\n"
            f"| Wants – entertainment, shopping, dining | 30% | {format_inr(wants)} |\n"
            f"| Savings and financial goals | 20% | {format_inr(savings)} |\n\n"
            "**FinWise tip:** Treat this as a starting point, not a strict rule. Adjust the split for your fixed costs, debt, family responsibilities, and goals."
        )

    if intent == "emergency":
        if amount is None:
            return (
                "To estimate your emergency reserve, tell me your **monthly essential expenses**.\n\n"
                "For example: `My monthly essential expenses are ₹12,000`."
            )
        return (
            f"### Your emergency fund estimate\n\n"
            f"Using monthly essential expenses of **{format_inr(amount)}**:\n\n"
            f"| Coverage | Target amount |\n|---|---:|\n"
            f"| 3 months | **{format_inr(amount * 3)}** |\n"
            f"| 6 months | **{format_inr(amount * 6)}** |\n\n"
            "A reserve covering three to six months of essential expenses is a common planning guideline. "
            "Your appropriate target depends on income stability, dependants, insurance, and other circumstances. "
            "Build it gradually and keep it accessible."
        )

    if intent == "expenses":
        return (
            "### A practical way to review expenses\n\n"
            "1. **Separate needs from wants:** list essentials such as housing, food, transport, and bills separately from discretionary spending.\n"
            "2. **Track for 30 days:** record each purchase, even small recurring ones.\n"
            "3. **Review subscriptions:** cancel services you no longer use.\n"
            "4. **Set category limits:** choose realistic weekly limits for dining, shopping, and entertainment.\n"
            "5. **Review before the next month:** compare planned spending with actual spending and adjust.\n\n"
            "**FinWise tip:** Look for recurring patterns rather than trying to cut every small pleasure."
        )

    if intent == "savings":
        if amount is not None:
            target = amount * 0.20
            return (
                f"### A starting savings target\n\n"
                f"If **{format_inr(amount)}** is your monthly take-home income, a 20% illustrative target would be **{format_inr(target)} per month**.\n\n"
                "You could start with a smaller amount if your essential costs are high, automate a transfer after receiving income, "
                "and increase the amount when your budget allows. First prioritize high-interest debt and an emergency reserve where relevant.\n\n"
                "This is a budgeting example, not a personalized financial recommendation."
            )
        return (
            "### Build a consistent savings habit\n\n"
            "- Set one clear goal and its target date.\n"
            "- Choose an amount you can sustain every month.\n"
            "- Move savings aside soon after income arrives.\n"
            "- Keep short-term emergency savings separate from money intended for long-term goals.\n"
            "- Review your progress monthly and increase the amount when practical.\n\n"
            "Share your monthly income if you'd like an illustrative savings target."
        )

    if intent == "sip":
        return (
            "### What is an SIP?\n\n"
            "**SIP** stands for **Systematic Investment Plan**. It is a way to invest a fixed amount at regular intervals, often monthly, into a mutual fund.\n\n"
            "- **Regular investing:** contributes at a chosen frequency.\n"
            "- **Rupee-cost averaging:** purchases may happen at different market prices.\n"
            "- **Compounding:** returns may generate further returns over time, depending on performance and reinvestment.\n\n"
            "**Important:** Mutual funds are market-linked. SIPs do not guarantee returns, eliminate risk, or ensure a profit. Consider your goals, time horizon, and risk tolerance before investing."
        )

    if intent == "inflation":
        return (
            "### What is inflation?\n\n"
            "Inflation is a broad rise in the prices of goods and services over time. When prices rise, the same amount of money generally buys fewer things.\n\n"
            "**Example:** If a basket of items costs ₹1,000 and its price rises by 5%, it would cost ₹1,050 after that increase.\n\n"
            "**Why it matters:** When planning savings, consider how rising prices may affect the future cost of your goals."
        )

    if intent == "compound_interest":
        return (
            "### What is compound interest?\n\n"
            "Compound interest is interest calculated on the original amount **and** on interest added earlier. It is sometimes described as earning interest on interest.\n\n"
            "The standard formula is **A = P × (1 + r/n)^(n×t)**, where P is the starting principal, r is the annual rate as a decimal, n is the number of compounding periods per year, and t is time in years.\n\n"
            "Actual returns depend on the product, rate, fees, taxes, and terms."
        )

    if intent == "simple_interest":
        return (
            "### What is simple interest?\n\n"
            "Simple interest is calculated only on the original principal. The formula is **SI = P × R × T / 100**, where P is principal, R is the annual rate in percent, and T is time in years.\n\n"
            "For example, ₹10,000 at 5% per year for 2 years earns ₹1,000 in simple interest, before any applicable taxes or fees."
        )

    if intent == "help":
        return (
            "### Here's what I can help with\n\n"
            "- **Budgeting:** `Create a budget for ₹25,000 monthly income`\n"
            "- **Expenses:** `How can I reduce my expenses?`\n"
            "- **Savings:** `How much should I save from ₹20,000?`\n"
            "- **Emergency fund:** `Calculate an emergency fund for ₹12,000 monthly expenses`\n"
            "- **Learning:** `What is an SIP?`, `Explain inflation`, or `What is compound interest?`\n\n"
            "I provide general financial education and illustrative calculations, not individualized investment, tax, or legal advice."
        )

    return (
        "I'm not sure how to help with that yet. I can currently assist with **budget planning, expense management, savings, "
        "emergency-fund estimates, SIP education, inflation, and interest concepts**.\n\n"
        "Try asking: `Create a budget for ₹20,000` or `What is an SIP?`"
    )

from __future__ import annotations

import re
from typing import Optional


def format_inr(value: float | int) -> str:
    """Format a number using Indian digit grouping."""
    negative = value < 0
    number = abs(float(value))
    if number.is_integer():
        whole = str(int(number))
        decimals = ""
    else:
        whole, decimals = f"{number:.2f}".split(".")
        decimals = "." + decimals.rstrip("0").rstrip(".")
    if len(whole) > 3:
        last3, rest = whole[-3:], whole[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        whole = ",".join(groups + [last3])
    return ("-" if negative else "") + "₹" + whole + decimals


def _unit_multiplier(unit: str | None) -> float:
    if not unit:
        return 1
    unit = unit.lower()
    if unit in {"cr", "crore", "crores"}:
        return 10_000_000
    if unit in {"lakh", "lakhs", "lac", "lacs", "l"}:
        return 100_000
    if unit in {"k", "thousand"}:
        return 1_000
    return 1


def extract_amount(message: str) -> Optional[int]:
    """Extract the most relevant money amount, supporting ₹, Rs, k, lakh and crore."""
    text = message.lower().replace("₹", " rs ")
    # Prefer explicit units/currency first, and avoid dates, percentages and tenure numbers.
    patterns = [
        r"(?:\brs\.?\s*)(\d[\d,]*(?:\.\d+)?)\s*(crores?|cr|lakhs?|lacs?|lac|l|thousand|k)?\b",
        r"\b(\d[\d,]*(?:\.\d+)?)\s*(crores?|cr|lakhs?|lacs?|lac|thousand|k)\b",
    ]
    for pattern in patterns:
        matches = list(re.finditer(pattern, text))
        if matches:
            match = matches[-1]
            raw = match.group(1).replace(",", "")
            unit = match.group(2)
            try:
                return int(round(float(raw) * _unit_multiplier(unit)))
            except ValueError:
                pass
    # Bare amounts only when surrounded by a financial cue.
    if re.search(r"\b(income|salary|earn|earning|expenses?|spend|budget|price|cost|worth|loan|amount|save|saving|emi|house|home|car|monthly)\b", text):
        matches = list(re.finditer(r"(?<![\w.])(\d[\d,]{2,})(?![\w.%])", text))
        if matches:
            try:
                return int(matches[-1].group(1).replace(",", ""))
            except ValueError:
                return None
    return None



def extract_property_amount(message: str) -> Optional[int]:
    """Prefer a value explicitly attached to a home/property phrase."""
    text = message.lower().replace("₹", " rs ")
    unit = r"(?:crores?|cr|lakhs?|lacs?|lac|l|thousand|k)?"
    number = r"(\d[\d,]*(?:\.\d+)?)"
    patterns = [
        rf"(?:house|home|property|flat|apartment)[^\d]{{0,22}}(?:rs\.?\s*)?{number}\s*({unit})\b",
        rf"(?:rs\.?\s*)?{number}\s*({unit})[^.\n]{{0,18}}(?:house|home|property|flat|apartment)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            raw = match.group(1).replace(",", "")
            suffix = match.group(2)
            try:
                return int(round(float(raw) * _unit_multiplier(suffix)))
            except (ValueError, IndexError):
                pass
    return extract_amount(message)

def _has_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)


def classify_intent(message: str) -> str:
    text = message.lower().strip()
    if re.search(r"\b(hi|hello|hey|good morning|good afternoon|good evening)\b", text):
        return "greeting"
    if _has_any(text, ("help", "what can you do", "capabilities", "topics can you")):
        return "help"
    if _has_any(text, ("rent vs buy", "rent or buy", "renting vs buying", "should i rent", "should i buy a house")):
        return "rent_vs_buy"
    if _has_any(text, ("house", "home", "property", "flat", "apartment")) and _has_any(
        text, ("afford", "salary", "emi", "mortgage", "buy", "purchase", "loan", "1cr", "crore", "lakh")
    ):
        return "house_affordability"
    if _has_any(text, ("petrol", "diesel", "cng", "electric vehicle", "ev running", "fuel comparison")):
        return "vehicle_comparison"
    if _has_any(text, ("car", "cars", "bike", "bikes", "vehicle", "vehicles")) and _has_any(
        text, ("afford", "buy", "suggest", "recommend", "budget", "salary", "income", "emi", "which")
    ):
        return "vehicle_affordability"
    if _has_any(text, ("emergency fund", "emergency savings", "rainy day fund")):
        return "emergency"
    if _has_any(text, ("cibil", "credit score", "credit report")):
        return "credit_score"
    if _has_any(text, ("credit card", "credit cards", "card bill", "card due")):
        return "credit_card"
    if _has_any(text, ("insurance", "term cover", "health cover", "life cover")):
        return "insurance"
    if _has_any(text, ("80c", "section 80c", "tax deduction", "tax saving", "old tax regime", "new tax regime")):
        return "tax_80c"
    if _has_any(text, ("ppf", "nps", "fixed deposit", " fd ", "recurring deposit", " rd ", "post office deposit")):
        return "savings_products"
    if _has_any(text, ("retirement", "retire", "net worth", "networth")):
        return "retirement_networth"
    if _has_any(text, ("debt", "pay off", "payoff", "repay", "loan repayment", "credit card balance")):
        return "debt_payoff"
    if _has_any(text, ("simple interest", "calculate si")):
        return "simple_interest"
    if _has_any(text, ("compound interest", "compounding")):
        return "compound_interest"
    if _has_any(text, ("inflation", "purchasing power")):
        return "inflation"
    if _has_any(text, ("sip", "systematic investment plan", "mutual fund")):
        return "sip"
    if _has_any(text, ("saving", "save money", "savings")):
        return "savings"
    if _has_any(text, ("expense", "expenses", "spending", "spend", "overspending")):
        return "expenses"
    if _has_any(text, ("budget", "monthly income", "salary", "i earn", "my income")):
        return "budget"
    if _has_any(text, ("emi", "loan", "interest rate", "down payment")):
        return "loan_emi"
    return "fallback"


def monthly_emi(principal: float, annual_rate_percent: float, months: int) -> float:
    if months <= 0:
        raise ValueError("Loan duration must be positive.")
    monthly_rate = annual_rate_percent / 1200
    if monthly_rate == 0:
        return principal / months
    factor = (1 + monthly_rate) ** months
    return principal * monthly_rate * factor / (factor - 1)


def offline_followups(intent: str, question: str = "") -> list[str]:
    mapping = {
        "budget": ["Adjust this budget for my fixed expenses", "How can I track monthly spending?", "How can I increase my savings target?"],
        "expenses": ["Create a simple monthly expense tracker", "How should I divide needs and wants?", "Help me set weekly spending limits"],
        "savings": ["Build a savings plan for the next 6 months", "How much should I keep as emergency savings?", "Help me set a savings goal"],
        "emergency": ["How can I build this fund gradually?", "Where should emergency savings be kept?", "What if I can save only ₹2,000 monthly?"],
        "house_affordability": ["What if I increase the down payment?", "Compare a 15-year and 20-year home loan", "How does rent versus buy compare?"],
        "vehicle_affordability": ["What car EMI can fit my monthly income?", "How would a larger down payment change the EMI?", "Compare petrol, CNG and EV running costs"],
        "vehicle_comparison": ["Calculate running cost for 1,000 km per month", "What details do you need for an accurate comparison?", "How do maintenance costs affect the choice?"],
        "rent_vs_buy": ["Compare rent and EMI for my city", "How does the down payment affect buying?", "What extra costs come with owning a home?"],
        "loan_emi": ["Show the effect of a higher down payment", "Compare two loan tenures", "How can I reduce total interest?"],
        "sip": ["Explain index funds in simple terms", "What risks should a beginner understand?", "Explain rupee-cost averaging"],
        "inflation": ["Show how inflation affects ₹1 lakh over 5 years", "What is real return?", "How does inflation affect savings goals?"],
        "compound_interest": ["Calculate compound interest for my amount", "Compare simple and compound interest", "Explain the Rule of 72"],
        "simple_interest": ["Compare simple and compound interest", "Calculate interest for another duration", "Explain the formula with an example"],
        "credit_score": ["How can I improve my CIBIL score?", "What is credit utilisation?", "How often should I check my credit report?"],
        "credit_card": ["How do I avoid credit card interest?", "What is the total amount due?", "How does credit utilisation work?"],
        "insurance": ["Explain term insurance versus health insurance", "What should I check before buying a policy?", "What is a waiting period?"],
        "tax_80c": ["Explain old versus new tax regime", "Which common investments fall under 80C?", "What tax details should I verify for this year?"],
        "savings_products": ["Compare FD and RD", "Explain PPF lock-in and tax treatment", "What is the difference between PPF and NPS?"],
        "retirement_networth": ["How do I calculate my current net worth?", "How much should I target for retirement?", "Explain inflation-adjusted retirement needs"],
        "debt_payoff": ["Compare debt avalanche and snowball methods", "How should I prioritize high-interest debt?", "Build a monthly repayment plan"],
    }
    if intent == "house_affordability" and "1cr" in question.lower():
        return ["What if I increase the down payment?", "Compare 15-year and 20-year tenure", "How much salary is needed for a ₹1 crore house?"]
    return mapping.get(intent, ["Create a monthly budget", "How can I build an emergency fund?", "Explain a basic financial concept"])


def get_response(message: str) -> str:
    """Rule-based educational response engine used in Offline mode and AI error fallback."""
    text = message.lower()
    amount = extract_amount(message)
    intent = classify_intent(message)

    if intent == "greeting":
        return "Hello! 👋 I'm **FinWise**. I can help with budgets, expenses, savings, loans, affordability, and financial concepts. What would you like to work through?"

    if intent == "help":
        return (
            "### What FinWise can help with\n\n"
            "- **Budgeting and expenses:** monthly plans, spending categories, savings targets.\n"
            "- **Emergency funds and savings:** reserve estimates and savings habits.\n"
            "- **Loans and affordability:** home/car affordability, EMI illustrations, down-payment effects.\n"
            "- **Vehicles:** petrol/CNG/EV running-cost concepts and ownership costs.\n"
            "- **Financial education:** SIPs, mutual funds, inflation, interest, CIBIL, insurance, tax basics, FD/RD/PPF/NPS, debt payoff and retirement.\n\n"
            "Try: `What salary do I need for a ₹1 crore house?` or `Create a budget for ₹50,000 monthly income`."
        )

    if intent == "budget":
        if amount is None:
            return "Please share your monthly take-home income. Example: **Create a budget for ₹50,000 monthly income.**"
        return (
            f"### Illustrative monthly budget\n\nBased on monthly take-home income of **{format_inr(amount)}**, a 50/30/20 starting guideline would be:\n\n"
            f"| Category | Guide | Amount |\n|---|---:|---:|\n| Needs | 50% | {format_inr(amount * .50)} |\n"
            f"| Wants | 30% | {format_inr(amount * .30)} |\n| Savings and goals | 20% | {format_inr(amount * .20)} |\n\n"
            "Treat this as a starting point, not a rule. Adjust it for rent, family responsibilities, debt, and local living costs."
        )

    if intent == "expenses":
        return (
            "### A practical way to review expenses\n\n"
            "1. **Separate essentials:** rent, groceries, utilities, transport and required bills.\n"
            "2. **Track everything for 30 days:** note recurring and one-off spending.\n"
            "3. **Review subscriptions:** pause services you no longer use.\n"
            "4. **Set category limits:** choose realistic weekly limits for shopping, dining and entertainment.\n"
            "5. **Compare plan versus actual:** review the difference at month-end.\n\n"
            "Start by identifying the largest repeat expenses instead of cutting every small pleasure."
        )

    if intent == "savings":
        if amount is not None:
            target = amount * .20
            return (
                f"### Illustrative savings target\n\nIf **{format_inr(amount)}** is your monthly take-home income, saving 20% would mean **{format_inr(target)} per month**.\n\n"
                "If that is not realistic, choose a smaller sustainable amount, automate it after income arrives, and review it monthly. Prioritize essential bills and high-interest debt."
            )
        return "### Build a savings habit\n\n- Choose a specific goal and target date.\n- Start with an amount you can sustain.\n- Move it aside soon after income arrives.\n- Keep short-term emergency money separate from long-term goals.\n- Review progress monthly.\n\nShare your monthly income if you want an illustrative target."

    if intent == "emergency":
        if amount is None:
            return "Please share your **monthly essential expenses**. Example: `My monthly essential expenses are ₹18,000`."
        return (
            f"### Emergency fund estimate\n\nIf monthly essential expenses are **{format_inr(amount)}**:\n\n"
            f"- 3 months: **{format_inr(amount * 3)}**\n- 6 months: **{format_inr(amount * 6)}**\n\n"
            "A three-to-six-month range is a common planning guide. The amount depends on income stability, dependants, insurance and other obligations. Build it gradually and keep it accessible."
        )

    if intent == "house_affordability":
        property_amount = extract_property_amount(message)
        if property_amount is None:
            return "Please mention the approximate property price. Example: `What salary do I need to afford a house worth ₹1 crore?`"
        price = property_amount
        down_payment = price * .20
        loan = price - down_payment
        rate, years = 8.5, 20
        emi = monthly_emi(loan, rate, years * 12)
        salary = emi / .30
        return (
            "### Illustrative home affordability estimate\n\n"
            f"For a property price of **{format_inr(price)}**:\n\n"
            f"| Item | Estimate |\n|---|---:|\n| Property price | {format_inr(price)} |\n"
            f"| Assumed down payment (20%) | {format_inr(down_payment)} |\n| Illustrative loan (80%) | {format_inr(loan)} |\n"
            f"| Estimated EMI | {format_inr(emi)} / month |\n| Assumed interest rate | {rate:.1f}% p.a. |\n| Assumed tenure | {years} years |\n\n"
            f"If EMI is kept near 30% of gross monthly income, an illustrative income target would be around **{format_inr(salary)} per month**. This is a rough planning estimate, not a lender eligibility result.\n\n"
            "Actual rates, loan-to-value limits, taxes, registration, maintenance, other EMIs, credit profile and lender rules can change the result. The property price is treated as the house value, not as your salary."
        )

    if intent == "vehicle_affordability":
        is_bike = _has_any(text, ("bike", "bikes", "motorcycle", "scooter")) and not _has_any(text, ("car", "cars"))
        if amount is None:
            example = "Suggest a bike for monthly income of ₹60,000" if is_bike else "Suggest a car for monthly income of ₹1,50,000"
            return f"Share your monthly take-home income or vehicle budget. Example: `{example}`."
        if _has_any(text, ("income", "salary", "earn", "monthly")):
            income = amount
            if is_bike:
                safe_emi = income * .10
                tenure_months, rate, down_payment_pct, label = 36, 11.0, .20, "bike"
            else:
                safe_emi = income * .15
                tenure_months, rate, down_payment_pct, label = 60, 9.5, .20, "car"
            monthly_rate = rate / 1200
            principal = safe_emi * (1 - (1 + monthly_rate) ** (-tenure_months)) / monthly_rate
            estimated_price = principal / (1 - down_payment_pct)
            suggestion_text = (
                "For a first shortlist, examples currently listed by manufacturers in India include Maruti Suzuki Alto K10, Celerio, WagonR and Swift, plus Hyundai Grand i10 NIOS, Exter and Venue. These are research candidates across different body styles, **not a claim that every model fits this calculated budget**. Compare the exact variant, safety equipment, fuel choice and on-road price before deciding."
                if not is_bike else
                "For a first shortlist, compare commuter motorcycles, scooters and 150–200cc motorcycles based on your use. Exact model availability and on-road prices vary by city; verify current variants with manufacturers and dealers before deciding."
            )
            return (
                f"### Illustrative {label} affordability estimate\n\n"
                f"Using monthly take-home income of **{format_inr(income)}** and an illustrative {label}-EMI ceiling of {15 if not is_bike else 10}%:\n\n"
                f"- EMI guide: **{format_inr(safe_emi)} / month**\n- Approximate financed amount over {tenure_months // 12} years at {rate:.1f}% p.a.: **{format_inr(principal)}**\n"
                f"- Approximate vehicle price with 20% down payment: **{format_inr(estimated_price)}**\n\n"
                "Keep fuel/charging, insurance, servicing, parking and repairs outside the EMI calculation. These assumptions are not a loan offer.\n\n"
                + suggestion_text
            )
        return (
            f"### Vehicle budget starting point\n\nIf **{format_inr(amount)}** is your total vehicle budget, reserve money for registration, insurance and initial running costs instead of using the full amount as the advertised vehicle price.\n\n"
            "Compare total ownership cost, safety, service access, fuel/charging, resale and financing terms. Tell me whether this is your on-road budget and which body style you prefer."
        )

    if intent == "vehicle_comparison":
        return (
            "### Petrol vs CNG vs electric vehicle\n\n"
            "- **Petrol:** convenient refuelling and broad model availability; running cost depends on mileage and local fuel price.\n"
            "- **CNG:** can reduce fuel cost per kilometre for high usage, but check boot space, station access, kit certification and service availability.\n"
            "- **EV:** electricity cost per kilometre can be lower, but compare purchase premium, home charging access, public charging, range and battery warranty.\n\n"
            "A fair comparison needs your monthly kilometres, vehicle efficiency, local petrol/CNG/electricity prices, and expected ownership period. I don't use live fuel prices in Offline mode. Share those figures and I can calculate an illustrative cost per kilometre."
        )

    if intent == "rent_vs_buy":
        return (
            "### Rent vs buy: what to compare\n\n"
            "Compare the rent you would pay with the full cost of ownership: down payment opportunity cost, EMI, stamp duty/registration, maintenance, property tax and society charges. Also consider how long you expect to stay, job flexibility, local rent growth and concentration of wealth in one property.\n\n"
            "A home purchase is not automatically better than renting. A useful comparison uses the same city, property type, time horizon and assumptions for investment returns and price changes."
        )

    if intent == "loan_emi":
        rate_match = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
        years_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:years?|yrs?)\b", text)
        if amount is not None and rate_match and years_match:
            rate = float(rate_match.group(1))
            years = float(years_match.group(1))
            months = max(1, int(round(years * 12)))
            emi = monthly_emi(amount, rate, months)
            total = emi * months
            return (
                "### Illustrative loan EMI calculation\n\n"
                f"- Loan principal: **{format_inr(amount)}**\n- Annual interest rate: **{rate:.2f}%**\n- Tenure: **{years:g} years**\n"
                f"- Monthly EMI: **{format_inr(emi)}**\n- Total repayment: **{format_inr(total)}**\n- Approximate total interest: **{format_inr(total - amount)}**\n\n"
                "This estimate assumes a fixed rate and regular monthly payments. Lender fees, insurance, rate changes and rounding can affect the actual EMI."
            )
        return (
            "### Understanding loan EMIs\n\n"
            "An EMI depends on the principal, annual interest rate and tenure. A longer tenure usually reduces the monthly EMI but increases total interest paid. A larger down payment reduces the amount borrowed.\n\n"
            "Share all three details in one message, for example: `Calculate EMI for a ₹10 lakh loan at 9% for 5 years`."
        )

    if intent == "sip":
        return (
            "### What is an SIP?\n\n**SIP** means **Systematic Investment Plan**. It is a method of investing a fixed amount at regular intervals, commonly in a mutual fund.\n\n"
            "- **Regular investing:** invests at a chosen frequency.\n- **Rupee-cost averaging:** purchases happen at different market prices.\n- **Compounding:** returns may generate further returns over time, depending on performance and reinvestment.\n\n"
            "Mutual funds are market-linked. SIPs do not guarantee returns, eliminate risk or ensure profit. **Category basics:** broad-market index and large-cap equity funds are still equity investments and can fall in value; flexi-cap funds can shift across market capitalisations; hybrid funds mix equity and debt and still carry market risk; liquid and short-duration debt funds may be used by some investors for shorter horizons but are not bank deposits or risk-free. There is no universally 'stable' mutual-fund category or guaranteed return. This is education, not a fund recommendation."
        )

    if intent == "inflation":
        return (
            "### What is inflation?\n\nInflation is a broad rise in the prices of goods and services over time. When prices rise, the same amount of money generally buys fewer things.\n\n"
            "**Example:** If an item costs ₹1,000 and its price rises by 5%, it would cost ₹1,050 after that increase. Inflation matters when estimating future education, housing and retirement costs."
        )

    if intent == "compound_interest":
        return (
            "### Compound interest\n\nCompound interest is calculated on the original principal and on interest added earlier — often described as earning interest on interest.\n\n"
            "Formula: **A = P × (1 + r/n)^(n×t)**, where P is principal, r is annual rate as a decimal, n is compounding periods per year and t is years. Actual outcomes depend on rate, fees, tax and product terms."
        )

    if intent == "simple_interest":
        return (
            "### Simple interest\n\nSimple interest is calculated only on the original principal. Formula: **SI = P × R × T / 100**, where P is principal, R is annual rate in percent, and T is time in years.\n\n"
            "Example: ₹10,000 at 5% per year for 2 years earns ₹1,000 simple interest, before tax or fees."
        )

    if intent == "credit_score":
        return (
            "### Understanding CIBIL / credit scores\n\nA credit score is a summary of credit-history information. In India, CIBIL scores are commonly shown on a 300–900 scale. Lenders may also assess income, existing obligations, repayment history and their own policies.\n\n"
            "Habits that can help: pay dues on time, keep credit utilisation moderate, avoid unnecessary applications, review your credit report for errors and maintain a healthy mix only when it suits your needs. No specific score guarantees approval."
        )

    if intent == "credit_card":
        return (
            "### Using credit cards carefully\n\nPay the **total amount due** by the due date whenever possible. Paying only the minimum can leave a balance that attracts interest. Check annual fees, late fees, cash-advance costs, reward conditions and foreign-transaction charges.\n\n"
            "Keep utilisation manageable and do not spend to earn rewards. A credit card is borrowing, not extra income."
        )

    if intent == "insurance":
        return (
            "### Insurance basics\n\n- **Health insurance:** helps cover eligible medical expenses under policy terms. Check room limits, exclusions, waiting periods, co-payments and network hospitals.\n- **Term life insurance:** provides a benefit to nominees if the insured person dies during the policy term, subject to terms.\n- **Motor insurance:** third-party cover is legally required for vehicles in India; own-damage cover is a separate consideration.\n\n"
            "Compare policy wording, exclusions, claim process and affordability. This is general education, not a policy recommendation."
        )

    if intent == "tax_80c":
        return (
            "### Section 80C: what to understand\n\nSection 80C has historically covered specified investments and payments such as eligible EPF/PPF contributions, life-insurance premiums and certain tuition-fee or home-loan-principal payments, subject to conditions and an overall limit. Its availability and practical benefit depend on the tax regime and assessment year.\n\n"
            "Do not assume an 80C deduction applies under the new tax regime. Verify current rules for the relevant financial year with the official Income Tax portal or a qualified tax professional before filing."
        )

    if intent == "savings_products":
        return (
            "### Common savings and retirement products\n\n- **FD:** a bank deposit for a chosen tenure and rate; premature-withdrawal rules may apply.\n- **RD:** regular deposits over a chosen period.\n- **PPF:** a government-backed long-term savings scheme with rules on tenure, deposits and withdrawals.\n- **NPS:** a retirement-focused market-linked account with asset-allocation and withdrawal rules.\n\n"
            "Rates, tax treatment, eligibility and rules can change. Compare liquidity, risk, lock-in, taxation and the goal before choosing."
        )

    if intent == "retirement_networth":
        return (
            "### Retirement and net worth\n\n**Net worth = assets − liabilities.** List bank balances, investments and other assets, then subtract loans and outstanding liabilities.\n\n"
            "For retirement planning, estimate future monthly expenses, years until retirement, inflation, expected income sources and a contingency buffer. Any projection depends heavily on assumptions and is not a guaranteed target."
        )

    if intent == "debt_payoff":
        return (
            "### Two common debt-payoff approaches\n\n- **Avalanche:** pay minimums on all debts, then direct extra money to the highest interest-rate balance first. This can reduce total interest.\n- **Snowball:** pay minimums on all debts, then clear the smallest balance first. This can create visible progress and motivation.\n\n"
            "Always keep required minimum payments current. Check prepayment fees and avoid taking new high-interest debt while repaying existing balances."
        )

    return (
        "I couldn't confidently match that question to an Offline topic. I can help with budgeting, savings, emergency funds, home/car affordability, EMIs, vehicle running-cost comparisons, SIPs, inflation, interest, credit scores, insurance, tax basics, debt payoff and retirement concepts.\n\n"
        "For open-ended questions, select a connected AI provider (Groq or Gemini) in the sidebar."
    )

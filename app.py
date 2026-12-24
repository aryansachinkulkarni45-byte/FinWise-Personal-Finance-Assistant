from __future__ import annotations

import streamlit as st

from ai_client import AIProviderError, context_followups, generate_response
from finwise_engine import classify_intent, format_inr, get_response, offline_followups
from secrets_store import delete_credentials, load_credentials, save_credentials

st.set_page_config(
    page_title="FinWise | Personal Finance Assistant",
    page_icon="💠",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root { color-scheme: dark; }
    .stApp { background: radial-gradient(circle at 12% 0%, #14263c 0, #0b1220 38%, #09111d 100%); color: #eef4fb; }
    [data-testid="stHeader"] { background: rgba(9,17,29,.88); }
    [data-testid="stSidebar"] { background: linear-gradient(180deg, #101d2f 0%, #0c1726 100%); border-right: 1px solid rgba(148,163,184,.14); }
    [data-testid="stSidebar"] > div { padding-top: 1.15rem; }
    .brand-row { display:flex; align-items:center; gap:12px; margin:0 0 3px 0; }
    .brand-mark { width:42px; height:42px; border-radius:14px; display:flex; align-items:center; justify-content:center; font-size:22px; font-weight:800; color:#06201e; background:linear-gradient(135deg,#5eead4,#22c7b4 55%,#0ea5a4); box-shadow:0 8px 24px rgba(45,212,191,.20); }
    .brand-name { font-size:23px; font-weight:800; letter-spacing:-.7px; color:#f3f7fb; }
    .brand-sub { color:#8fa4ba; font-size:10px; letter-spacing:1.6px; font-weight:700; }
    .hero { border:1px solid rgba(148,163,184,.16); border-radius:24px; padding:27px 30px; background:linear-gradient(115deg,rgba(20,43,63,.96),rgba(16,32,49,.84) 58%,rgba(13,48,52,.82)); box-shadow:0 18px 55px rgba(0,0,0,.18); margin-bottom:18px; }
    .eyebrow { color:#5eead4; text-transform:uppercase; letter-spacing:1.9px; font-size:10px; font-weight:800; }
    .hero h1 { color:#f4f8fc; font-size:clamp(30px,4vw,43px); line-height:1.12; letter-spacing:-1.5px; margin:9px 0 8px 0; }
    .hero p { color:#a9bacb; font-size:15px; max-width:760px; margin:0; line-height:1.65; }
    .hero-pill { display:inline-block; margin-top:16px; border:1px solid rgba(94,234,212,.24); color:#a6f3e7; background:rgba(45,212,191,.08); border-radius:999px; padding:6px 11px; font-size:11px; font-weight:700; }
    .section-label { color:#dce7f1; font-size:16px; font-weight:750; margin:5px 0 12px; }
    .feature-card { min-height:112px; border:1px solid rgba(148,163,184,.14); border-radius:17px; padding:15px 16px; background:rgba(17,31,48,.76); }
    .feature-icon { font-size:20px; margin-bottom:7px; }
    .feature-title { color:#e9f2fa; font-weight:750; font-size:13px; margin-bottom:4px; }
    .feature-copy { color:#8fa4ba; font-size:11px; line-height:1.5; }
    .stButton > button { border-radius:11px; border:1px solid rgba(94,234,212,.23); background:rgba(45,212,191,.07); color:#d9f9f3; font-weight:650; transition:all .16s ease; min-height:38px; }
    .stButton > button:hover { border-color:#5eead4; color:#ffffff; background:rgba(45,212,191,.15); }
    [data-testid="stChatMessage"] { border:1px solid rgba(148,163,184,.12); border-radius:17px; padding:13px 15px; background:rgba(16,29,45,.70); margin-bottom:10px; }
    [data-testid="stMetric"] { background:rgba(17,31,48,.78); border:1px solid rgba(148,163,184,.14); padding:13px 15px; border-radius:16px; }
    [data-testid="stMetricLabel"] { color:#9db0c3 !important; }
    [data-testid="stMetricValue"] { color:#e9f7f5 !important; }
    .small-note { color:#8399ad; font-size:11px; line-height:1.6; }
    .status-chip { display:inline-block; border-radius:999px; padding:5px 9px; font-size:10px; font-weight:800; letter-spacing:.5px; background:rgba(45,212,191,.10); border:1px solid rgba(45,212,191,.22); color:#9df1e3; }
    hr { border-color:rgba(148,163,184,.14); }
    </style>
    """,
    unsafe_allow_html=True,
)

# Credentials are read from (in order of practical use): environment variables,
# Streamlit secrets, and the user's OS profile directory. No key is stored in session state.
credentials = load_credentials()
# On a public deployment, set FINWISE_LOCAL_KEY_SETUP=false in Streamlit Secrets.
# This prevents website visitors from saving personal API keys onto a shared server.
allow_local_key_setup = True
try:
    cloud_setting = st.secrets.get("FINWISE_LOCAL_KEY_SETUP")
    if cloud_setting is not None:
        allow_local_key_setup = str(cloud_setting).strip().lower() not in {"false", "0", "no"}
except Exception:
    pass
if "FINWISE_LOCAL_KEY_SETUP" in __import__("os").environ:
    allow_local_key_setup = __import__("os").environ["FINWISE_LOCAL_KEY_SETUP"].strip().lower() not in {"false", "0", "no"}
groq_key = credentials.get("GROQ_API_KEY", "")
gemini_key = credentials.get("GEMINI_API_KEY", "")
ollama_model = credentials.get("OLLAMA_MODEL", "llama3.2")
ollama_base_url = credentials.get("OLLAMA_BASE_URL", "http://localhost:11434")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Hello! 👋 I'm **FinWise**, your personal finance assistant.\n\n"
                "I can help you plan budgets, understand expenses, estimate loan affordability, compare vehicle costs, "
                "and learn financial concepts. Choose Offline or a connected AI provider in the sidebar."
            ),
            "followups": ["Create a budget for ₹50,000 monthly income", "What salary is needed for a ₹1 crore house?", "Explain SIPs in simple terms"],
            "mode": "welcome",
        }
    ]
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

# Choose a usable provider automatically on first load, but retain the user's selection thereafter.
# A provider choice requested during key setup is applied before the selectbox is created.
if st.session_state.get("_provider_to_select"):
    st.session_state.provider = st.session_state.pop("_provider_to_select")

provider_options = ["Offline Rule-Based"]
if groq_key:
    provider_options.append("Groq AI")
if gemini_key:
    provider_options.append("Google Gemini AI")
provider_options.append("Ollama Local AI")
provider_to_key = {"Groq AI": "groq", "Google Gemini AI": "gemini", "Ollama Local AI": "ollama", "Offline Rule-Based": "offline"}
preferred = "Groq AI" if groq_key else ("Google Gemini AI" if gemini_key else "Offline Rule-Based")
if st.session_state.get("provider") not in provider_options:
    st.session_state.provider = preferred

with st.sidebar:
    st.markdown(
        '<div class="brand-row"><div class="brand-mark">F</div><div><div class="brand-name">FinWise</div>'
        '<div class="brand-sub">PERSONAL FINANCE ASSISTANT</div></div></div>',
        unsafe_allow_html=True,
    )
    st.caption("YOUR MONEY, MORE INTENTIONAL")
    st.divider()
    st.markdown("**Response mode**")
    selected_label = st.selectbox(
        "Choose how FinWise responds",
        options=provider_options,
        key="provider",
        help="AI modes use a connected language model. Offline mode uses transparent rule-based responses and calculations.",
        label_visibility="collapsed",
    )
    st.markdown(f'<span class="status-chip">ACTIVE: {selected_label.upper()}</span>', unsafe_allow_html=True)
    if selected_label == "Offline Rule-Based":
        st.caption("No API key or internet connection required. Uses defined finance topics and calculations.")
    elif selected_label == "Ollama Local AI":
        st.caption(f"Local model: `{ollama_model}` at `{ollama_base_url}`. Ollama must be installed and running.")
    else:
        st.caption("Connected AI mode uses your saved provider key and the recent conversation as context.")

    st.divider()
    st.markdown("**AI setup (one-time on this computer)**")
    any_key = bool(groq_key or gemini_key)
    if not any_key and allow_local_key_setup:
        st.info("Connect Groq and/or Gemini once. FinWise saves the key in your Windows user profile, not in the project folder.")
        with st.form("initial_api_setup", clear_on_submit=True):
            entered_groq = st.text_input("Groq API key", type="password", placeholder="Paste your Groq key (optional)")
            entered_gemini = st.text_input("Gemini API key", type="password", placeholder="Paste your Gemini key (optional)")
            submitted = st.form_submit_button("Save AI connection", use_container_width=True, type="primary")
            if submitted:
                updates = {}
                if entered_groq.strip():
                    updates["GROQ_API_KEY"] = entered_groq.strip()
                if entered_gemini.strip():
                    updates["GEMINI_API_KEY"] = entered_gemini.strip()
                if updates:
                    saved = save_credentials(updates)
                    st.session_state["_provider_to_select"] = "Groq AI" if "GROQ_API_KEY" in updates else "Google Gemini AI"
                    st.success(f"Saved locally to {saved}. You will not be asked again on this computer.")
                    st.rerun()
                else:
                    st.warning("Paste at least one provider key, or continue in Offline mode.")
    elif not any_key and not allow_local_key_setup:
        st.info("AI keys are not configured on this deployment. The app owner should add GROQ_API_KEY or GEMINI_API_KEY in Streamlit Secrets. Offline mode remains available.")
    else:
        st.success("Provider key(s) found. FinWise will reuse them automatically.")
        with st.expander("Manage or add provider keys"):
            st.caption("Existing keys are never displayed. Leave a field blank to keep its saved key.")
            with st.form("update_api_setup", clear_on_submit=True):
                new_groq = st.text_input("Replace / add Groq key", type="password", placeholder="Leave blank to keep saved key")
                new_gemini = st.text_input("Replace / add Gemini key", type="password", placeholder="Leave blank to keep saved key")
                update_submitted = st.form_submit_button("Save changes", use_container_width=True)
                if update_submitted:
                    updates = {}
                    if new_groq.strip():
                        updates["GROQ_API_KEY"] = new_groq.strip()
                    if new_gemini.strip():
                        updates["GEMINI_API_KEY"] = new_gemini.strip()
                    if updates:
                        save_credentials(updates)
                        st.success("Provider settings saved.")
                        st.rerun()
                    else:
                        st.info("No changes made.")
            if st.button("Forget locally saved API keys", use_container_width=True):
                delete_credentials()
                st.warning("Locally saved keys removed. Keys supplied through environment variables or Streamlit secrets are not changed.")
                st.rerun()
    st.caption("For Streamlit Cloud, add keys in the app's Secrets settings; do not commit them to GitHub.")

    st.divider()
    st.markdown("**Quick questions**")
    quick_questions = [
        "Create a budget for ₹50,000 monthly income",
        "What salary do I need for a ₹1 crore house?",
        "Suggest a car for monthly income of ₹1,50,000",
        "Compare petrol, CNG and EV running costs",
        "How can I reduce my expenses?",
        "What is an SIP?",
    ]
    for idx, question in enumerate(quick_questions):
        if st.button(question, key=f"quick_{idx}", use_container_width=True):
            st.session_state.pending_prompt = question
            st.rerun()
    if st.button("↻  Clear conversation", use_container_width=True):
        st.session_state.messages = [
            {"role": "assistant", "content": "Welcome back! 👋 What would you like to work on today?", "followups": ["Create a monthly budget", "Estimate a home loan EMI", "Explain CIBIL scores"], "mode": "welcome"}
        ]
        st.session_state.pending_prompt = None
        st.rerun()
    st.markdown(
        '<div class="small-note">FinWise v2.0<br>Rule-based mode + optional connected AI<br><br>'
        'Messages stay in the active chat session. Do not enter account numbers, passwords, OTPs, or card details.</div>',
        unsafe_allow_html=True,
    )

st.markdown(
    '<div class="hero"><div class="eyebrow">PERSONAL FINANCE, MADE CLEARER</div>'
    '<h1>Make smarter money decisions.</h1>'
    '<p>Use conversational AI for open-ended questions, or switch to Offline mode for transparent financial calculations and core learning topics.</p>'
    '<span class="hero-pill">✦ Context-aware conversations · INR · Budgeting · Borrowing · Financial education</span></div>',
    unsafe_allow_html=True,
)

feature_cols = st.columns(3)
features = [
    ("◫", "Plan your money", "Budgets, savings targets, spending categories and emergency reserves."),
    ("⌂", "Check affordability", "Illustrative home/car budgets, EMIs, down payments and ownership costs."),
    ("◇", "Understand finance", "SIPs, inflation, CIBIL, insurance, tax concepts and more."),
]
for col, (icon, title, copy) in zip(feature_cols, features):
    with col:
        st.markdown(
            f'<div class="feature-card"><div class="feature-icon">{icon}</div><div class="feature-title">{title}</div><div class="feature-copy">{copy}</div></div>',
            unsafe_allow_html=True,
        )

st.markdown("\n")
chat_tab, calculator_tab, about_tab = st.tabs(["  Chat with FinWise  ", "  Quick calculators  ", "  About the project  "])

with chat_tab:
    st.markdown('<div class="section-label">Your conversation</div>', unsafe_allow_html=True)
    for index, item in enumerate(st.session_state.messages):
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
            if item["role"] == "assistant" and item.get("mode") in {"groq", "gemini", "ollama"}:
                st.caption(f"Generated by {item['mode'].upper()} AI · {item.get('model', 'provider model')}")
            elif item["role"] == "assistant" and item.get("mode") == "offline":
                st.caption("Offline rule-based response · no generative AI used")
            followups = item.get("followups", [])
            if item["role"] == "assistant" and followups:
                st.caption("Suggested next questions")
                follow_cols = st.columns(len(followups))
                for follow_index, followup in enumerate(followups):
                    with follow_cols[follow_index]:
                        if st.button(followup, key=f"follow_{index}_{follow_index}", use_container_width=True):
                            st.session_state.pending_prompt = followup
                            st.rerun()

    prompt = st.chat_input("Ask FinWise about your money...")
    if st.session_state.pending_prompt:
        prompt = st.session_state.pending_prompt
        st.session_state.pending_prompt = None

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        active_provider = provider_to_key[selected_label]
        if active_provider == "offline":
            answer = get_response(prompt)
            intent = classify_intent(prompt)
            st.session_state.messages.append({
                "role": "assistant", "content": answer,
                "followups": offline_followups(intent, prompt), "mode": "offline",
            })
        else:
            api_key = groq_key if active_provider == "groq" else (gemini_key if active_provider == "gemini" else None)
            try:
                answer, followups, model_name = generate_response(
                    active_provider,
                    api_key,
                    st.session_state.messages[-13:],
                    prompt,
                    ollama_model=ollama_model,
                    ollama_base_url=ollama_base_url,
                )
                if not followups:
                    followups = context_followups(prompt, answer)
                # AI success shows only the model-generated answer. No rule-based metrics are appended.
                st.session_state.messages.append({
                    "role": "assistant", "content": answer,
                    "followups": followups, "mode": active_provider, "model": model_name,
                })
            except AIProviderError as error:
                offline_answer = get_response(prompt)
                offline_intent = classify_intent(prompt)
                diagnostic = (
                    f"⚠️ **{selected_label} could not generate an AI response.**\n\n"
                    f"{str(error)}\n\n"
                    "This is a provider/API connection error, not an AI-generated answer. Check the key, quota, model access or connection."
                )
                if offline_intent != "fallback":
                    diagnostic += "\n\n---\n\n**Offline rule-based guidance (clearly separate from AI):**\n\n" + offline_answer
                st.session_state.messages.append({
                    "role": "assistant", "content": diagnostic,
                    "followups": offline_followups(offline_intent, prompt), "mode": "error",
                })
        st.rerun()

with calculator_tab:
    st.markdown('<div class="section-label">Simple financial planning tools</div>', unsafe_allow_html=True)
    budget_col, emergency_col, house_col = st.columns(3, gap="large")
    with budget_col:
        st.markdown("#### Monthly budget")
        income = st.number_input("Monthly take-home income (₹)", min_value=0, value=50000, step=1000, key="calc_income")
        if income > 0:
            st.metric("Suggested savings (20%)", format_inr(income * .20))
            st.write(f"Needs (50%): **{format_inr(income * .50)}**")
            st.write(f"Wants (30%): **{format_inr(income * .30)}**")
    with emergency_col:
        st.markdown("#### Emergency fund")
        expenses = st.number_input("Monthly essential expenses (₹)", min_value=0, value=20000, step=500, key="calc_expenses")
        if expenses > 0:
            st.metric("Six-month reserve", format_inr(expenses * 6))
            st.write(f"Three months: **{format_inr(expenses * 3)}**")
    with house_col:
        st.markdown("#### Home-loan estimate")
        house_price = st.number_input("Property price (₹)", min_value=0, value=10000000, step=500000, key="calc_house")
        if house_price > 0:
            st.metric("Illustrative 20% down payment", format_inr(house_price * .20))
            st.write(f"Illustrative loan (80%): **{format_inr(house_price * .80)}**")
    st.caption("Illustrative calculations only. Actual rates, lender policies, fees, tax and eligibility vary.")

with about_tab:
    st.markdown('<div class="section-label">About FinWise</div>', unsafe_allow_html=True)
    st.write(
        "FinWise is an academic personal-finance chatbot project. It combines structured offline intent handling and calculators with optional conversational AI providers. "
        "Connected AI modes use the recent conversation so follow-up questions can refer to details already shared."
    )
    st.markdown("**Included interaction categories**")
    st.markdown(
        "- Budget planning, expense management, savings and emergency funds\n"
        "- Home affordability, vehicle affordability, loan EMIs and rent-versus-buy\n"
        "- Petrol/CNG/EV running-cost concepts\n"
        "- SIPs, inflation, simple/compound interest and savings products\n"
        "- CIBIL/credit scores, credit cards, insurance, Section 80C concepts\n"
        "- Debt payoff, retirement and net worth\n"
        "- Context-related suggested follow-ups and a visible unsupported-query fallback"
    )
    st.markdown("**AI providers**")
    st.write("Groq, Google Gemini and Ollama are optional. Offline mode works without any API key. Model IDs are discovered from the provider where supported, rather than permanently relying on a retired model name.")

st.divider()
st.caption(
    "FinWise is an educational project. It does not access bank accounts or provide personalized investment, tax, legal, or lending advice. "
    "AI responses can be inaccurate; independently verify important decisions and current rules."
)

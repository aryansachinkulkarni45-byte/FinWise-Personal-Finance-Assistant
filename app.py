from __future__ import annotations

import streamlit as st
import pandas as pd
import html

from data_sources import get_alpha_vantage_quote, get_india_inflation_history, retrieve_finance_research, search_finance_news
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
    .stApp { background: radial-gradient(circle at 8% 0%, #183528 0, #0a1711 34%, #07100c 100%); color: #edf5ef; }
    [data-testid="stHeader"] { background: rgba(7,16,12,.90); }
    [data-testid="stSidebar"] { background: linear-gradient(180deg, #102219 0%, #0b1711 100%); border-right: 1px solid rgba(111,168,132,.19); }
    [data-testid="stSidebar"] > div { padding-top: 1.15rem; }
    .brand-row { display:flex; align-items:center; gap:12px; margin:0 0 3px 0; }
    .brand-mark { width:44px; height:44px; border-radius:14px; display:flex; align-items:center; justify-content:center; font-size:22px; font-weight:850; color:#07170f; background:linear-gradient(135deg,#9bd4ad,#4b9b70 60%,#2d6e4b); box-shadow:0 8px 25px rgba(67,145,97,.22); }
    .brand-name { font-size:23px; font-weight:800; letter-spacing:-.7px; color:#f2f7f2; }
    .brand-sub { color:#9bb4a3; font-size:10px; letter-spacing:1.6px; font-weight:700; }
    .hero { border:1px solid rgba(116,171,133,.20); border-radius:25px; padding:29px 31px; background:linear-gradient(112deg,rgba(19,43,30,.97),rgba(18,37,27,.91) 56%,rgba(25,54,38,.86)); box-shadow:0 20px 58px rgba(0,0,0,.24); margin-bottom:18px; }
    .eyebrow { color:#8bc79e; text-transform:uppercase; letter-spacing:2px; font-size:10px; font-weight:850; }
    .hero h1 { color:#f4f8f4; font-size:clamp(30px,4vw,44px); line-height:1.12; letter-spacing:-1.6px; margin:9px 0 8px 0; }
    .hero p { color:#b0c2b4; font-size:15px; max-width:780px; margin:0; line-height:1.7; }
    .hero-pill { display:inline-block; margin-top:16px; border:1px solid rgba(125,190,145,.27); color:#bce2c5; background:rgba(75,145,96,.11); border-radius:999px; padding:7px 12px; font-size:11px; font-weight:750; }
    .section-label { color:#e0ebe2; font-size:16px; font-weight:760; margin:5px 0 12px; }
    .feature-card { min-height:116px; border:1px solid rgba(119,166,131,.18); border-radius:18px; padding:16px; background:linear-gradient(145deg,rgba(19,39,28,.93),rgba(15,30,22,.92)); box-shadow:inset 0 1px 0 rgba(255,255,255,.025); }
    .feature-icon { font-size:20px; margin-bottom:7px; color:#9bd0a8; }
    .feature-title { color:#edf5ee; font-weight:760; font-size:13px; margin-bottom:4px; }
    .feature-copy { color:#9aaf9f; font-size:11px; line-height:1.55; }
    .stButton > button { border-radius:11px; border:1px solid rgba(110,173,128,.27); background:rgba(60,119,77,.12); color:#dceee0; font-weight:680; transition:all .16s ease; min-height:39px; }
    .stButton > button:hover { border-color:#80bd91; color:#ffffff; background:rgba(63,137,83,.23); }
    [data-testid="stChatMessage"] { border:1px solid rgba(116,171,133,.15); border-radius:18px; padding:14px 16px; background:rgba(15,30,22,.82); margin-bottom:10px; }
    [data-testid="stMetric"] { background:rgba(18,39,27,.86); border:1px solid rgba(116,171,133,.18); padding:14px 16px; border-radius:17px; }
    [data-testid="stMetricLabel"] { color:#a6bba9 !important; }
    [data-testid="stMetricValue"] { color:#e5f3e8 !important; }
    .small-note { color:#8fa596; font-size:11px; line-height:1.65; }
    .status-chip { display:inline-block; border-radius:999px; padding:5px 10px; font-size:10px; font-weight:850; letter-spacing:.55px; background:rgba(70,132,87,.16); border:1px solid rgba(121,184,139,.27); color:#b4dfbd; }
    .source-card { border:1px solid rgba(114,165,128,.18); background:rgba(17,35,25,.72); border-radius:13px; padding:12px 14px; margin:8px 0; }
    .source-meta { color:#9caf9f; font-size:11px; }
    div[data-baseweb="tab-list"] button[aria-selected="true"] { color:#9bd0a8 !important; }
    div[data-baseweb="tab-highlight"] { background-color:#6eab7d !important; }
    hr { border-color:rgba(116,171,133,.18); }
    </style>
    """,
    unsafe_allow_html=True,
)

# Credentials are read from (in order of practical use): environment variables,
# Streamlit secrets, and the user's OS profile directory. No key is stored in session state.
credentials = load_credentials()
# On a public deployment, set FINWISE_LOCAL_KEY_SETUP=false in Streamlit Secrets.
# This prevents website visitors from saving personal API keys onto a shared server.
allow_local_key_setup = False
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
alpha_vantage_key = credentials.get("ALPHA_VANTAGE_API_KEY", "")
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

@st.cache_data(ttl=900, show_spinner=False)
def cached_finance_research(query: str):
    return retrieve_finance_research(query, max_news=5)

@st.cache_data(ttl=1800, show_spinner=False)
def cached_finance_news(query: str):
    return search_finance_news(query, max_results=6)

@st.cache_data(ttl=21600, show_spinner=False)
def cached_india_inflation():
    return get_india_inflation_history()

@st.cache_data(ttl=900, show_spinner=False)
def cached_stock_quote(symbol: str, key: str):
    return get_alpha_vantage_quote(symbol, key)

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
    st.markdown("**AI + live data connections**")
    any_ai_key = bool(groq_key or gemini_key)
    if allow_local_key_setup:
        if any_ai_key:
            st.success("Saved AI provider key(s) found. They are reused automatically.")
        else:
            st.info("Save Groq and/or Gemini once for online AI. Offline mode works without them.")
        with st.expander("Connect or manage providers", expanded=not any_ai_key):
            st.caption("Keys are saved outside the project folder in your local user profile. Existing keys are never displayed; blank fields keep saved values.")
            with st.form("provider_setup", clear_on_submit=True):
                entered_groq = st.text_input("Groq API key", type="password", placeholder="Add or replace Groq key")
                entered_gemini = st.text_input("Google Gemini API key", type="password", placeholder="Add or replace Gemini key")
                entered_alpha = st.text_input("Alpha Vantage market-data key (optional)", type="password", placeholder="For individual ticker quote lookups")
                submitted = st.form_submit_button("Save connections", use_container_width=True, type="primary")
                if submitted:
                    updates = {}
                    if entered_groq.strip():
                        updates["GROQ_API_KEY"] = entered_groq.strip()
                    if entered_gemini.strip():
                        updates["GEMINI_API_KEY"] = entered_gemini.strip()
                    if entered_alpha.strip():
                        updates["ALPHA_VANTAGE_API_KEY"] = entered_alpha.strip()
                    if updates:
                        saved = save_credentials(updates)
                        if "GROQ_API_KEY" in updates:
                            st.session_state["_provider_to_select"] = "Groq AI"
                        elif "GEMINI_API_KEY" in updates:
                            st.session_state["_provider_to_select"] = "Google Gemini AI"
                        st.success(f"Connections saved locally at {saved}. You will not be asked again on this computer.")
                        st.rerun()
                    else:
                        st.info("No changes entered. Existing saved keys were left unchanged.")
        if alpha_vantage_key:
            st.caption("Optional ticker quote key detected and ready.")
        else:
            st.caption("Optional ticker quotes require an Alpha Vantage key. News and annual inflation research work without it.")
        if any_ai_key and st.button("Forget locally saved API keys", use_container_width=True):
            delete_credentials()
            st.warning("Locally saved keys removed. Streamlit Cloud secrets and environment variables are unchanged.")
            st.rerun()
    else:
        if any_ai_key:
            st.success("Cloud AI key(s) detected. Groq/Gemini are available in Response mode.")
        else:
            st.warning("Online AI is not configured. On Streamlit Cloud, add GROQ_API_KEY and GEMINI_API_KEY in App settings → Secrets. For local setup, create .streamlit/secrets.toml with FINWISE_LOCAL_KEY_SETUP = true to enable the one-time key form.")
        if alpha_vantage_key:
            st.success("Market quote provider key detected.")
        else:
            st.caption("Optional: add ALPHA_VANTAGE_API_KEY in Cloud Secrets to enable ticker quotes.")
    st.caption("Never put API keys in GitHub. Streamlit Cloud reads credentials from App settings → Secrets.")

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
    '<p>AI-assisted financial guidance, current research from trusted sources, and transparent calculators—inside a calm, forest-green finance workspace.</p>'
    '<span class="hero-pill">✦ Live finance research · AI conversations · INR tools · Offline calculations</span></div>',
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
chat_tab, market_tab, calculator_tab, about_tab = st.tabs(["  Chat with FinWise  ", "  Market intelligence  ", "  Quick calculators  ", "  About the project  "])

with chat_tab:
    st.markdown('<div class="section-label">Your conversation</div>', unsafe_allow_html=True)
    for index, item in enumerate(st.session_state.messages):
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
            if item["role"] == "assistant" and item.get("mode") in {"groq", "gemini", "ollama"}:
                st.caption(f"Generated by {item['mode'].upper()} AI · {item.get('model', 'provider model')}")
            elif item["role"] == "assistant" and item.get("mode") == "offline":
                st.caption("Offline rule-based response · no generative AI used")
            if item["role"] == "assistant" and item.get("sources"):
                with st.expander(f"Research sources · {len(item['sources'])} reference(s)"):
                    st.caption(f"Retrieved {item.get('source_retrieved_at', 'recently')} · Publisher and publication dates are shown below.")
                    for source in item["sources"]:
                        st.markdown(f"- [{source['publisher']}: {source['title']}]({source['url']}) — {source['published']}")
            if item["role"] == "assistant" and item.get("mode") in {"groq", "gemini", "ollama"} and not item.get("sources"):
                st.caption("No trusted live source was retrieved for this answer; current claims are not independently verified.")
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
            if any(term in prompt.lower() for term in ("latest", "today", "current", "recent", "stock", "stocks", "share price", "market", "nifty", "sensex", "inflation", "cpi", "repo rate")):
                answer += "\n\n**Live-data note:** Offline mode cannot contact current websites or market feeds. Switch to Groq/Gemini online mode or open Market intelligence when you have an internet connection. The offline calculations remain available, but they do not update themselves without a successful online refresh."
            st.session_state.messages.append({
                "role": "assistant", "content": answer,
                "followups": offline_followups(intent, prompt), "mode": "offline",
            })
        else:
            api_key = groq_key if active_provider == "groq" else (gemini_key if active_provider == "gemini" else None)
            try:
                with st.spinner("Checking trusted finance sources and preparing your answer..."):
                    research = cached_finance_research(prompt)
                    st.session_state["last_finance_research"] = research
                    if research.get("news", {}).get("items"):
                        st.session_state["market_headlines"] = research["news"]
                    if research.get("inflation"):
                        st.session_state["india_inflation_snapshot"] = research["inflation"]
                    answer, followups, model_name = generate_response(
                        active_provider,
                        api_key,
                        st.session_state.messages[-13:],
                        prompt,
                        ollama_model=ollama_model,
                        ollama_base_url=ollama_base_url,
                        research_context=research.get("context", ""),
                    )
                if not followups:
                    followups = context_followups(prompt, answer)
                sources = list(research.get("news", {}).get("items", []))
                inflation_data = research.get("inflation") or {}
                if inflation_data.get("observations"):
                    sources.append({
                        "publisher": "World Bank",
                        "title": "India: Inflation, consumer prices (annual %)",
                        "url": inflation_data.get("source", "https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG?locations=IN"),
                        "published": "Annual series; latest available observation shown in Market intelligence",
                    })
                if not sources:
                    answer += "\n\n*Source transparency: no trusted live source result was retrieved for this question. This answer may use general model knowledge and should not be treated as a verified market update.*"
                st.session_state.messages.append({
                    "role": "assistant", "content": answer,
                    "followups": followups, "mode": active_provider, "model": model_name,
                    "sources": sources, "source_retrieved_at": research.get("retrieved_at", ""),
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

with market_tab:
    st.markdown('<div class="section-label">Current finance research</div>', unsafe_allow_html=True)
    st.caption("Refreshes data on demand. The app keeps the last successful snapshot in this active session; offline mode can display that snapshot but cannot fetch newer data while disconnected.")
    refresh_col, status_col = st.columns([1, 2])
    with refresh_col:
        refresh_market = st.button("↻ Refresh market & inflation data", type="primary", use_container_width=True)
    with status_col:
        st.caption("Headlines: 15-minute cache · World Bank annual inflation: 6-hour cache · optional quotes: 15-minute cache")
    if refresh_market:
        with st.spinner("Refreshing trusted financial sources and macro data..."):
            cached_finance_news.clear()
            cached_india_inflation.clear()
            st.session_state["market_headlines"] = cached_finance_news("India markets latest stocks RBI interest rates inflation")
            st.session_state["india_inflation_snapshot"] = cached_india_inflation()

    macro_col, quote_col = st.columns([1.05, 1], gap="large")
    with macro_col:
        st.markdown("#### India inflation trend")
        inflation_data = st.session_state.get("india_inflation_snapshot")
        if inflation_data is None:
            st.info("No inflation snapshot is loaded in this session yet. Use **Refresh market & inflation data**, or ask an online AI question about inflation.")
        else:
            observations = inflation_data.get("observations", [])
            if observations:
                latest_obs = observations[-1]
                st.metric("Latest World Bank annual CPI inflation", f"{latest_obs['inflation_percent']:.2f}%", latest_obs["year"])
                chart_frame = pd.DataFrame(observations).set_index("year")
                st.line_chart(chart_frame[["inflation_percent"]], height=230)
                st.caption(f"Source: [World Bank — Inflation, consumer prices (annual %)]({inflation_data['source']}). Retrieved {inflation_data['retrieved_at']}. Annual series; it can lag monthly national CPI releases.")
            else:
                st.warning(inflation_data.get("error", "Inflation series is currently unavailable."))
    with quote_col:
        st.markdown("#### Individual stock quote")
        if alpha_vantage_key:
            with st.form("stock_quote_form"):
                ticker = st.text_input("Ticker / provider symbol", value="", placeholder="e.g. IBM or a supported exchange symbol")
                quote_submit = st.form_submit_button("Fetch latest available quote", use_container_width=True)
            if quote_submit:
                with st.spinner("Fetching quote from Alpha Vantage..."):
                    quote = cached_stock_quote(ticker, alpha_vantage_key)
                if quote.get("error"):
                    st.warning(quote["error"])
                else:
                    st.metric(quote["symbol"], f"{quote['price']:,.2f}", f"{quote['change']:+,.2f} ({quote['change_percent']})")
                    st.caption(f"Latest trading day: {quote['latest_trading_day']} · Retrieved: {quote['retrieved_at']} · [Alpha Vantage documentation]({quote['url']})")
            st.caption("Alpha Vantage Global Quote is generally end-of-day by default; real-time / 15-minute delayed US data requires the relevant premium entitlement. Symbol coverage varies. Confirm exchange-specific quotes before trading.")
        else:
            st.info("Individual ticker quotes are optional. Add ALPHA_VANTAGE_API_KEY in Streamlit Cloud Secrets to enable this panel. Finance headlines and annual inflation research do not require this extra key.")
            st.markdown("[Get an Alpha Vantage API key](https://www.alphavantage.co/support/#api-key)")

    st.divider()
    st.markdown("#### Market, policy and finance headlines")
    with st.form("finance_news_search"):
        market_query = st.text_input("Search topic", value="India markets latest stocks RBI interest rates inflation", placeholder="e.g. RBI policy, Nifty, banking, inflation")
        news_submit = st.form_submit_button("Search trusted sources", use_container_width=True, type="primary")
    if news_submit:
        with st.spinner("Searching regulator, official-data and established financial publishers..."):
            st.session_state["market_headlines"] = cached_finance_news(market_query)
    headline_data = st.session_state.get("market_headlines")
    if headline_data is None:
        st.info("No headlines loaded yet. Refresh market data above or search a finance topic here.")
    else:
        headlines = headline_data.get("items", [])
        if headlines:
            for article in headlines:
                safe_url = html.escape(article["url"], quote=True)
                safe_title = html.escape(article["title"])
                safe_publisher = html.escape(article["publisher"])
                safe_published = html.escape(article["published"])
                safe_summary = html.escape(article["summary"])
                st.markdown(
                    f"<div class='source-card'><div class='feature-title'><a href='{safe_url}' target='_blank' rel='noopener noreferrer'>{safe_title}</a></div>"
                    f"<div class='source-meta'>{safe_publisher} · {safe_published}</div>"
                    f"<div class='feature-copy'>{safe_summary}</div></div>",
                    unsafe_allow_html=True,
                )
            st.caption(f"Retrieved at {headline_data.get('retrieved_at', 'unknown time')} · Filtered to trusted publishers; headlines are not investment recommendations.")
        else:
            st.info(headline_data.get("error") or "No matching results from the trusted publisher list were returned. Try a more specific search.")
    st.warning("Market information can be delayed or revised. This is an educational research panel, not a trading terminal. Check the linked source for the full article, event date and original data before making decisions.")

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
    st.write("Groq and Google Gemini power conversational AI. For online prompts, FinWise retrieves finance headlines from an allow-list of official regulators, data providers and established publishers, plus World Bank annual India inflation data when relevant. The model receives these source snippets and is instructed to cite them. Optional Alpha Vantage integration provides provider-reported ticker quotes where the selected plan and exchange support the requested symbol. Ollama and the offline rule-based engine remain available as alternatives.")
    st.markdown("**Data freshness and limitations**")
    st.write("Finance headlines are refreshed on demand and cached for 15 minutes. World Bank annual inflation observations are cached for six hours and may lag the latest monthly CPI release. Ticker quotes depend on Alpha Vantage symbol coverage and subscription-level delays. Offline mode cannot retrieve new information while disconnected; it uses the built-in learning logic and must not be described as self-updating.")

st.divider()
st.caption(
    "FinWise is an educational project. It does not access bank accounts or provide personalized investment, tax, legal, or lending advice. "
    "AI responses and third-party data can be incomplete or inaccurate; independently verify important decisions and current rules."
)

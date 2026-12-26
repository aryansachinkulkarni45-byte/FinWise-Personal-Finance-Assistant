from __future__ import annotations

import streamlit as st
import pandas as pd
import html

from data_sources import get_alpha_vantage_quote, get_india_inflation_history, retrieve_finance_research, search_finance_news
from ai_client import AIProviderError, context_followups, generate_response
from finwise_engine import classify_intent, format_inr, get_response, offline_followups
from secrets_store import delete_credentials, load_credentials, save_credentials

st.set_page_config(
    page_title="FinWise | Everyday Money Companion",
    page_icon="💠",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root { color-scheme: dark; }
    .stApp { background: radial-gradient(ellipse at 14% 0%, #1b3029 0, #141d20 34%, #101619 72%, #0d1317 100%); color: #edf1ed; }
    [data-testid="stHeader"] { background: rgba(13,19,23,.94); }
    [data-testid="stSidebar"] { background: linear-gradient(180deg, #151f21 0%, #11191b 100%); border-right: 1px solid rgba(150,174,157,.15); }
    [data-testid="stSidebar"] > div { padding-top: 1.2rem; }
    .brand-row { display:flex; align-items:center; gap:12px; margin:0 0 3px 0; }
    .brand-mark { width:43px; height:43px; border-radius:13px; display:flex; align-items:center; justify-content:center; font-size:21px; font-weight:850; color:#f1eee5; background:linear-gradient(145deg,#38564a,#263c35 64%,#25302e); border:1px solid rgba(177,192,164,.28); box-shadow:0 8px 22px rgba(0,0,0,.22); }
    .brand-name { font-size:23px; font-weight:800; letter-spacing:-.7px; color:#f1f3ef; }
    .brand-sub { color:#a2b1a8; font-size:10px; letter-spacing:1.55px; font-weight:750; }
    .hero { position:relative; overflow:hidden; border:1px solid rgba(157,177,159,.19); border-radius:22px; padding:30px 32px; background:linear-gradient(112deg,rgba(27,39,41,.98),rgba(25,42,39,.94) 58%,rgba(36,48,40,.90)); box-shadow:0 22px 60px rgba(0,0,0,.26); margin-bottom:18px; }
    .hero:after { content:""; position:absolute; width:240px; height:240px; right:-78px; top:-118px; border:1px solid rgba(184,165,123,.18); border-radius:50%; box-shadow:0 0 0 24px rgba(184,165,123,.025),0 0 0 52px rgba(184,165,123,.018); pointer-events:none; }
    .eyebrow { color:#c2ad7e; text-transform:uppercase; letter-spacing:2.05px; font-size:10px; font-weight:850; }
    .hero h1 { color:#f4f4ef; font-size:clamp(31px,4.2vw,46px); line-height:1.1; letter-spacing:-1.7px; margin:10px 0 10px 0; font-weight:780; }
    .hero p { color:#bdc8c1; font-size:15px; max-width:790px; margin:0; line-height:1.72; }
    .hero-pill { display:inline-block; margin-top:17px; border:1px solid rgba(180,164,125,.25); color:#dfd2ae; background:rgba(166,146,103,.09); border-radius:999px; padding:7px 12px; font-size:10px; font-weight:750; letter-spacing:.15px; }
    .section-label { color:#e8ece6; font-size:16px; font-weight:760; margin:5px 0 12px; letter-spacing:-.15px; }
    .feature-card { min-height:119px; border:1px solid rgba(154,174,159,.16); border-radius:16px; padding:16px 17px; background:linear-gradient(145deg,rgba(28,39,41,.96),rgba(22,31,34,.95)); box-shadow:inset 0 1px 0 rgba(255,255,255,.025); border-top:2px solid rgba(153,173,151,.38); }
    .feature-icon { font-size:19px; margin-bottom:8px; color:#c2ad7e; }
    .feature-title { color:#edf0e9; font-weight:760; font-size:13px; margin-bottom:5px; letter-spacing:-.1px; }
    .feature-copy { color:#aab7b0; font-size:11px; line-height:1.58; }
    .stButton > button { border-radius:10px; border:1px solid rgba(154,174,159,.23); background:rgba(55,78,67,.20); color:#e0e8e1; font-weight:650; transition:all .16s ease; min-height:39px; }
    .stButton > button:hover { border-color:#a9b99f; color:#ffffff; background:rgba(75,101,83,.30); }
    .stButton > button[kind="primary"] { background:linear-gradient(105deg,#334e43,#425b4b); border-color:rgba(183,173,137,.35); color:#f5f2e8; }
    [data-testid="stChatMessage"] { border:1px solid rgba(154,174,159,.14); border-radius:16px; padding:14px 16px; background:rgba(23,33,36,.88); margin-bottom:10px; }
    [data-testid="stMetric"] { background:rgba(26,39,39,.86); border:1px solid rgba(154,174,159,.16); padding:14px 16px; border-radius:15px; }
    [data-testid="stMetricLabel"] { color:#aab7af !important; }
    [data-testid="stMetricValue"] { color:#e7eee7 !important; }
    .small-note { color:#94a49a; font-size:11px; line-height:1.65; }
    .status-chip { display:inline-block; border-radius:999px; padding:5px 10px; font-size:10px; font-weight:820; letter-spacing:.5px; background:rgba(80,111,88,.16); border:1px solid rgba(160,181,151,.23); color:#d4ddcf; }
    .source-card { border:1px solid rgba(154,174,159,.16); background:rgba(24,36,37,.84); border-radius:12px; padding:13px 15px; margin:8px 0; }
    .source-meta { color:#a0afa6; font-size:11px; }
    div[data-baseweb="tab-list"] button[aria-selected="true"] { color:#d1bd8e !important; }
    div[data-baseweb="tab-highlight"] { background-color:#aa9a70 !important; }
    [data-testid="stChatInput"] textarea { border-color:rgba(164,179,160,.24) !important; }
    a { color:#d2c094 !important; }
    hr { border-color:rgba(154,174,159,.16); }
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
                "Welcome to **FinWise**. 👋\n\n"
                "From your first paycheck to bigger money decisions, I can help you make sense of monthly bills, savings goals, EMIs, "
                "market updates and everyday finance—without the jargon."
            ),
            "followups": ["Help me plan a ₹35,000 take-home salary", "Can I handle a ₹20,000 monthly EMI?", "Explain SIPs before I start investing"],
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

provider_options = ["Offline Toolkit"]
if groq_key:
    provider_options.append("Groq AI · Online")
if gemini_key:
    provider_options.append("Gemini AI · Online")
# Ollama is an optional local-only feature. Do not advertise localhost as an AI
# provider on a public Streamlit deployment unless the owner explicitly enables it.
ollama_enabled = str(__import__("os").getenv("FINWISE_ENABLE_OLLAMA", "")).strip().lower() in {"1", "true", "yes"}
if ollama_enabled:
    provider_options.append("Ollama · Local")
provider_to_key = {
    "Groq AI · Online": "groq",
    "Gemini AI · Online": "gemini",
    "Ollama · Local": "ollama",
    "Offline Toolkit": "offline",
}
preferred = "Groq AI · Online" if groq_key else ("Gemini AI · Online" if gemini_key else "Offline Toolkit")
if st.session_state.get("provider") not in provider_options:
    st.session_state.provider = preferred

with st.sidebar:
    st.markdown(
        '<div class="brand-row"><div class="brand-mark">F</div><div><div class="brand-name">FinWise</div>'
        '<div class="brand-sub">PERSONAL FINANCE ASSISTANT</div></div></div>',
        unsafe_allow_html=True,
    )
    st.caption("YOUR MONEY. YOUR NEXT MOVE.")
    st.divider()
    st.markdown("**Choose your assistant**")
    selected_label = st.selectbox(
        "Choose how FinWise responds",
        options=provider_options,
        key="provider",
        help="Online AI modes are available after the owner connects Groq and/or Gemini in Streamlit Cloud Secrets. Offline Toolkit works without an API key.",
        label_visibility="collapsed",
    )
    st.markdown(f'<span class="status-chip">ACTIVE · {selected_label.upper()}</span>', unsafe_allow_html=True)
    if selected_label == "Offline Toolkit":
        st.caption("Ready anytime. Budget, EMI and savings tools work without an API key; open-ended answers are limited to built-in topics.")
    elif selected_label == "Ollama · Local":
        st.caption(f"Local model: `{ollama_model}` at `{ollama_base_url}`. Available only when the app owner enables local Ollama.")
    else:
        st.caption("Online language model with recent conversation context and retrieved finance research.")

    st.divider()
    st.markdown("**AI connections**")
    any_ai_key = bool(groq_key or gemini_key)
    if groq_key:
        st.success("Groq AI · Connected")
    else:
        st.caption("Groq AI · Not connected")
    if gemini_key:
        st.success("Gemini AI · Connected")
    else:
        st.caption("Gemini AI · Not connected")

    if not any_ai_key and not allow_local_key_setup:
        st.warning("Online AI is not connected to this live app yet.")
        with st.expander("Connect Groq and Gemini once", expanded=True):
            st.markdown(
                "**This is an owner-only setup.** Open your Streamlit workspace, choose this app → **Manage app** → **⋮** → **Settings** → **Secrets**. "
                "Paste one or both provider keys below, then click **Save**. Streamlit will restart the app and the online options will appear here."
            )
            st.code('GROQ_API_KEY = "paste-your-groq-key-here"\nGEMINI_API_KEY = "paste-your-gemini-key-here"\nFINWISE_LOCAL_KEY_SETUP = false', language="toml")
            st.markdown(
                "[Create a Groq key](https://console.groq.com/keys) · "
                "[Create a Gemini key](https://aistudio.google.com/apikey)"
            )
            st.caption("Do not paste API keys into this public website, a chat message, or GitHub. Add them only in the private Streamlit Secrets settings.")
    elif allow_local_key_setup:
        st.caption("Local key setup is enabled. Keys are saved in your OS user profile, outside the project folder.")
        with st.expander("Add or update provider keys", expanded=not any_ai_key):
            st.caption("Existing keys are never displayed. Leave a field blank to keep its saved value.")
            with st.form("provider_setup", clear_on_submit=True):
                entered_groq = st.text_input("Groq API key", type="password", placeholder="Paste Groq key")
                entered_gemini = st.text_input("Gemini API key", type="password", placeholder="Paste Gemini key")
                entered_alpha = st.text_input("Alpha Vantage key (optional)", type="password", placeholder="For stock quote lookups")
                submitted = st.form_submit_button("Save connections", use_container_width=True, type="primary")
                if submitted:
                    updates = {}
                    if entered_groq.strip(): updates["GROQ_API_KEY"] = entered_groq.strip()
                    if entered_gemini.strip(): updates["GEMINI_API_KEY"] = entered_gemini.strip()
                    if entered_alpha.strip(): updates["ALPHA_VANTAGE_API_KEY"] = entered_alpha.strip()
                    if updates:
                        saved = save_credentials(updates)
                        if "GROQ_API_KEY" in updates:
                            st.session_state["_provider_to_select"] = "Groq AI · Online"
                        elif "GEMINI_API_KEY" in updates:
                            st.session_state["_provider_to_select"] = "Gemini AI · Online"
                        st.success(f"Connections saved locally at {saved}. They will be reused on this computer.")
                        st.rerun()
                    else:
                        st.info("No changes entered. Existing saved keys were left unchanged.")
        if any_ai_key and st.button("Forget locally saved API keys", use_container_width=True):
            delete_credentials()
            st.warning("Locally saved keys removed. Environment variables and Streamlit secrets are unchanged.")
            st.rerun()
    else:
        st.info("Your connected provider is ready. Add the other provider in Streamlit Cloud → Settings → Secrets if you want both options.")
        st.caption("Keys are stored by Streamlit Cloud and are not part of this public repository.")

    if alpha_vantage_key:
        st.caption("Stock quote data source · Alpha Vantage connected")
    else:
        st.caption("Stock quote lookups are optional and need an Alpha Vantage key. Finance headlines and World Bank inflation history do not.")
    st.caption("Provider keys are server-side secrets. Never commit them to GitHub or paste them into the public chat.")

    st.divider()
    st.markdown("**Everyday money questions**")
    quick_questions = [
        "Help me plan a ₹35,000 take-home salary",
        "Can I handle a ₹20,000 monthly EMI?",
        "How much should I keep for emergencies?",
        "Why are grocery and fuel costs changing?",
        "Explain SIPs before I start investing",
        "Summarise recent RBI and market updates",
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
        '<div class="small-note">FINWISE · Everyday money, made clearer<br>Online research + offline tools<br><br>'
        'Messages stay in the active chat session. Do not enter account numbers, passwords, OTPs, or card details.</div>',
        unsafe_allow_html=True,
    )

st.markdown(
    '<div class="hero"><div class="eyebrow">MONEY MANAGEMENT FOR REAL LIFE</div>'
    '<h1>Make every payday count.</h1>'
    '<p>From rent and groceries to EMIs, savings and market shifts, get practical answers for the money decisions that shape everyday life.</p>'
    '<span class="hero-pill">✦ Paycheck planning · Big purchases · Savings buffer · Market pulse</span></div>',
    unsafe_allow_html=True,
)

# Make the missing cloud configuration impossible to overlook. Credentials belong
# in the owner's private Streamlit Secrets settings, never in this public page.
if not any_ai_key and not allow_local_key_setup:
    with st.container(border=True):
        st.markdown("#### Connect online AI to unlock broader answers")
        st.write("This live deployment is currently running with the Offline Toolkit only. Add your own Groq and/or Gemini key once in the app's private Streamlit Cloud settings. The AI options will appear automatically after the app restarts.")
        st.code('GROQ_API_KEY = "your-groq-key"\nGEMINI_API_KEY = "your-gemini-key"\nFINWISE_LOCAL_KEY_SETUP = false', language="toml")
        st.markdown("[Create Groq API key](https://console.groq.com/keys) · [Create Gemini API key](https://aistudio.google.com/apikey) · [Open Streamlit Cloud](https://share.streamlit.io/)")
        st.caption("In Streamlit Cloud: Manage app → ⋮ → Settings → Secrets. Add keys there and save. Never paste keys into the chat or GitHub.")
elif any_ai_key:
    connected = [name for name, value in (("Groq", groq_key), ("Gemini", gemini_key)) if value]
    st.success("Online AI ready: " + " + ".join(connected) + ". Choose your preferred provider in the sidebar.")

feature_cols = st.columns(3)
features = [
    ("01", "Stretch your paycheck", "Give rent, groceries, travel, bills and savings a realistic place in your monthly plan."),
    ("02", "Think before the EMI", "Check how a home, car or personal loan could fit your monthly cash flow."),
    ("03", "Make sense of money news", "Follow market headlines, policy decisions and inflation from named sources."),
]
for col, (icon, title, copy) in zip(feature_cols, features):
    with col:
        st.markdown(
            f'<div class="feature-card"><div class="feature-icon">{icon}</div><div class="feature-title">{title}</div><div class="feature-copy">{copy}</div></div>',
            unsafe_allow_html=True,
        )

st.markdown("\n")
chat_tab, market_tab, calculator_tab, about_tab = st.tabs(["  Money coach  ", "  Market pulse  ", "  Calculators  ", "  About FinWise  "])

with chat_tab:
    st.markdown('<div class="section-label">Let’s sort out your money</div>', unsafe_allow_html=True)
    for index, item in enumerate(st.session_state.messages):
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
            if item["role"] == "assistant" and item.get("mode") in {"groq", "gemini", "ollama"}:
                st.caption(f"Generated by {item['mode'].upper()} AI · {item.get('model', 'provider model')}")
            elif item["role"] == "assistant" and item.get("mode") == "offline":
                st.caption("Offline Toolkit · calculated by FinWise rules, not generative AI")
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

    prompt = st.chat_input("Ask about your pay, rent, bills, EMIs, savings or the market...")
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
                answer += "\n\n**Live-data note:** Offline mode cannot contact current websites or market feeds. Switch to Groq/Gemini online mode or open Market pulse when you have an internet connection. The offline calculations remain available, but they do not update themselves without a successful online refresh."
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
                        "published": "Annual series; latest available observation shown in Market pulse",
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
                    "This is a provider/API connection error, not an AI-generated answer. Check the key, provider quota, model access or internet connection."
                )
                if offline_intent != "fallback":
                    diagnostic += "\n\n---\n\n**Offline Toolkit guidance (clearly separate from AI):**\n\n" + offline_answer
                st.session_state.messages.append({
                    "role": "assistant", "content": diagnostic,
                    "followups": offline_followups(offline_intent, prompt), "mode": "error",
                })
        st.rerun()

with market_tab:
    st.markdown('<div class="section-label">Your money, in context</div>', unsafe_allow_html=True)
    st.caption("FinWise retrieves recent finance reporting from an allow-list of established publishers, and official macroeconomic series where available. Refresh on demand; each item shows its publisher and publication date. Market prices can be delayed or subject to provider limits.")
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
        st.markdown("#### What prices are doing")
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
        st.markdown("#### Look up a stock")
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
    st.markdown("#### What is moving markets and policy?")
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
    st.markdown('<div class="section-label">Useful numbers for real-life decisions</div>', unsafe_allow_html=True)
    budget_col, emergency_col, house_col = st.columns(3, gap="large")
    with budget_col:
        st.markdown("#### Payday plan")
        income = st.number_input("Monthly take-home income (₹)", min_value=0, value=50000, step=1000, key="calc_income")
        if income > 0:
            st.metric("Suggested savings (20%)", format_inr(income * .20))
            st.write(f"Needs (50%): **{format_inr(income * .50)}**")
            st.write(f"Wants (30%): **{format_inr(income * .30)}**")
    with emergency_col:
        st.markdown("#### Your safety buffer")
        expenses = st.number_input("Monthly essential expenses (₹)", min_value=0, value=20000, step=500, key="calc_expenses")
        if expenses > 0:
            st.metric("Six-month reserve", format_inr(expenses * 6))
            st.write(f"Three months: **{format_inr(expenses * 3)}**")
    with house_col:
        st.markdown("#### Home purchase check")
        house_price = st.number_input("Property price (₹)", min_value=0, value=10000000, step=500000, key="calc_house")
        if house_price > 0:
            st.metric("Illustrative 20% down payment", format_inr(house_price * .20))
            st.write(f"Illustrative loan (80%): **{format_inr(house_price * .80)}**")
    st.caption("Illustrative calculations only. Actual rates, lender policies, fees, tax and eligibility vary.")

with about_tab:
    st.markdown('<div class="section-label">A clearer way to think about money</div>', unsafe_allow_html=True)
    st.write(
        "FinWise is a personal-finance companion built for everyday decisions—from planning a paycheck and handling monthly bills to understanding EMIs and following financial news. "
        "Online modes use Groq or Gemini with recent conversation context and retrieved source material. Offline Toolkit keeps core calculators and defined learning topics available without a network connection."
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
    "FinWise is an educational tool. It does not access bank accounts or provide personalized investment, tax, legal, or lending advice. "
    "AI responses and third-party data can be incomplete or inaccurate; independently verify important decisions and current rules."
)

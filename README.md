# FinWise — Everyday Money Companion

FinWise is a Streamlit personal-finance assistant for people in India. It is designed around everyday decisions: stretching a paycheck, managing rent and bills, building an emergency buffer, comparing EMIs, understanding financial concepts, and following finance and market news.

## What the application offers

- **Groq AI and Google Gemini AI:** connected language models for broad, open-ended finance conversations with recent chat context.
- **Source-grounded online answers:** finance questions trigger a retrieval step that searches recent reporting from a publisher allow-list and provides the retrieved article links, publisher names and publication dates to the AI. The answer UI shows its sources.
- **Market pulse:** recent market and policy headlines, India's annual World Bank CPI inflation history, and optional individual stock quotes through Alpha Vantage.
- **Everyday money tools:** payday budget planning, expense guidance, savings targets, emergency fund estimates, home/car affordability and EMI calculations.
- **Offline Toolkit:** defined financial education and transparent Python calculations remain available without AI credentials or internet.
- **Professional interface:** graphite and deep evergreen surfaces with restrained brass/stone accents; plain-language labels aimed at everyday users.

## Connect Groq and Gemini on the live website

The public Streamlit app must read API credentials from the app owner's private Streamlit Cloud Secrets. It must not accept or save keys from anonymous website visitors.

1. Create keys using the official provider pages:
   - Groq: https://console.groq.com/keys
   - Gemini: https://aistudio.google.com/apikey
2. Open https://share.streamlit.io/ and locate the FinWise app in your workspace.
3. Open **Manage app → ⋮ → Settings → Secrets**.
4. Paste one or both keys. To enable both providers, use:

   ```toml
   GROQ_API_KEY = "your-new-groq-key"
   GEMINI_API_KEY = "your-new-gemini-key"
   FINWISE_LOCAL_KEY_SETUP = false
   ```

5. Save. Streamlit restarts the app. The sidebar will then show **Groq AI · Online** and **Gemini AI · Online** as available response modes. If only one key is configured, only that provider appears.

Do not paste API keys into the public chat, source files, screenshots, GitHub issues or this repository. Do not commit `.streamlit/secrets.toml`, `.env`, or local credential files. If a key is exposed in a log or screenshot, revoke it and generate a replacement.

For a local development machine, a one-time key form can be enabled explicitly by adding `FINWISE_LOCAL_KEY_SETUP = true` to a local `.streamlit/secrets.toml`. Keys are stored outside the project folder in the OS user's profile. The local credentials file is plaintext, so protect the Windows account.

## Online research and data freshness

| Data | Source | Refresh and limitations |
|---|---|---|
| Finance and market headlines | Google News RSS, filtered by publisher-domain allow-list | On-demand retrieval; cached for 15 minutes. Headlines show publisher/date and link to the article. |
| India inflation history | World Bank API, `FP.CPI.TOTL.ZG` | Cached for 6 hours. Annual CPI inflation only; it can lag monthly MoSPI releases and is not real-time inflation. |
| Individual stock quote | Optional Alpha Vantage Global Quote | Cached for 15 minutes. Generally end-of-day by default; real-time or delayed entitlements vary by plan. |
| AI answers | Groq or Google Gemini | The model receives retrieved snippets when available. If no source is retrieved, it must disclose that current claims were not independently verified. |
| Offline calculations | FinWise Python rule engine | Works without internet; formulas/assumptions are fixed code and cannot update while disconnected. |

Trusted publisher/source allow-list includes RBI, MoSPI, PIB, SEBI, NSE, BSE, AMFI, World Bank, IMF, OECD, BIS and established financial publishers such as Reuters, Bloomberg, Financial Times, Mint, Business Standard, Economic Times, Moneycontrol and Financial Express. A search result is evidence to inspect, not a guarantee that every claim is correct. Users should open the original article and distinguish its publication date from the date of the event.

Individual ticker quotes require an optional Alpha Vantage key: https://www.alphavantage.co/support/#api-key. Provider symbol coverage and quote freshness vary. Do not treat a delayed or end-of-day quote as a live trading price.

## Run locally (Windows)

Use your existing virtual environment or create one. From the project root:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open `http://localhost:8501`.

## Deploy on Streamlit Community Cloud

1. Push the project to GitHub. The repository must include `app.py`, `requirements.txt`, `.streamlit/config.toml`, and the Python modules/tests.
2. Sign in at https://share.streamlit.io/ with GitHub and select this repository, branch `main`, entrypoint `app.py`.
3. Select Python 3.12 in Advanced settings.
4. Add the provider keys under App settings → Secrets using the TOML block above.
5. Deploy. Later pushes to `main` trigger a new build.

Official documentation:
- Streamlit Community Cloud secrets: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management
- Streamlit app settings: https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/app-settings
- Groq API reference: https://console.groq.com/docs/api-reference
- Gemini API quickstart: https://ai.google.dev/gemini-api/docs/quickstart

## Run tests

```powershell
python -m py_compile app.py ai_client.py data_sources.py finwise_engine.py secrets_store.py
python -m unittest discover -s tests -v
```

## Responsible-use limitations

- Online retrieval depends on source availability and search coverage. If it fails, FinWise shows that current information could not be verified.
- The World Bank series is annual. The Market Pulse panel should not describe it as the latest monthly CPI release.
- Alpha Vantage quote freshness and symbol support depend on account plan and endpoint.
- AI responses can be inaccurate even when sources are provided. Verify current rates, taxes, prices and important financial decisions with primary sources.
- The Offline Toolkit uses defined topics and calculations; it is not a generative model and cannot update while disconnected.
- Home and vehicle affordability outputs are illustrative, not lender eligibility decisions. FinWise is educational and does not provide individualized investment, tax, legal or lending advice.

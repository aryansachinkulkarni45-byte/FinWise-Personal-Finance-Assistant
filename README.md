# FinWise – AI Personal Finance & Market Research Assistant

FinWise is a Streamlit application for personal-finance education, illustrative affordability calculations, and AI-assisted finance research for users in India. It combines Groq/Gemini language models with retrieved source material from trusted financial publishers and public macroeconomic data. A rule-based offline mode remains available when no network or AI provider is configured.

## What changed in the online research edition

- **Groq and Google Gemini:** select either configured provider in the sidebar. Both use recent conversation context.
- **Source-grounded online answers:** for every online finance prompt, FinWise retrieves recent finance articles and official updates from an allow-list of regulators, public data providers and established publications. Retrieved sources and publication dates are shown below the answer.
- **India inflation series:** World Bank annual CPI inflation observations are fetched from the public World Bank API. This is an annual indicator and may lag monthly CPI releases; it is not presented as real-time inflation.
- **Market intelligence tab:** view the latest available annual inflation series and recent market/policy headlines. Search for topics such as RBI policy, Indian markets, banking or inflation.
- **Optional ticker quotes:** Alpha Vantage can provide a provider-reported quote when the requested symbol and subscription plan are supported. Configure `ALPHA_VANTAGE_API_KEY` separately.
- **Premium dark-forest UI:** muted emerald and deep-green details, not a bright all-green theme.
- **Transparent offline mode:** fixed calculations and finance education remain available without internet. Offline mode cannot fetch new market data or update itself while disconnected.

## Sources and freshness

| Data | Provider | Refresh / limitations |
|---|---|---|
| Finance and market headlines | Google News RSS, filtered by publisher domain | Queried on demand; cached for 15 minutes. Headlines link to the article and show the publisher/date. |
| India CPI inflation history | World Bank API, indicator `FP.CPI.TOTL.ZG` | Cached for 6 hours. Annual observations, not current monthly CPI. |
| Individual stock quote | Alpha Vantage Global Quote API (optional) | Cached for 15 minutes. Global Quote is generally end-of-day by default; real-time/15-minute delayed US quotes require the relevant premium entitlement. Symbol coverage and plan limits vary. |
| Conversational answers | Groq or Google Gemini | Model response is grounded with retrieved source snippets when available. Model knowledge is not treated as a live data feed. |
| Offline calculations | FinWise Python rule engine | Works without internet; assumptions and formulas are built into the application and do not auto-refresh while offline. |

Trusted news publisher allow-list includes regulators/data providers such as RBI, MoSPI, PIB, SEBI, NSE, BSE, AMFI, World Bank, IMF and established financial publishers such as Reuters, Bloomberg, Financial Times, Mint, Business Standard, Economic Times, Moneycontrol and Financial Express. Search results are source material, not a guarantee that every claim is correct; users should open the article and inspect the event date and original document.

## Run locally (Windows)

Use your existing virtual environment or create one. From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open `http://localhost:8501`.

## Configure API keys once

### Local computer

By default, key entry is disabled unless explicitly enabled. For a local setup form, create `.streamlit/secrets.toml` with `FINWISE_LOCAL_KEY_SETUP = true`, restart the app, then open the sidebar → **AI + live data connections** → **Connect or manage providers**. Enter one or both provider keys and save. Keys are written outside the repository to the current user's local application-data folder. They are not stored in Streamlit session state and are not included in this repository. The local JSON credential file is plaintext, so protect your Windows account and do not share that file.

- Groq key: https://console.groq.com/keys
- Gemini key: https://aistudio.google.com/apikey
- Optional Alpha Vantage key: https://www.alphavantage.co/support/#api-key

### Streamlit Community Cloud

The app owner must configure keys in **App settings → Secrets**. Example:

```toml
GROQ_API_KEY = "your-new-groq-key"
GEMINI_API_KEY = "your-new-gemini-key"
FINWISE_LOCAL_KEY_SETUP = false
# Optional; enables the individual ticker-quote panel:
ALPHA_VANTAGE_API_KEY = "your-alpha-vantage-key"
```

Do not commit API keys to GitHub. `FINWISE_LOCAL_KEY_SETUP = false` prevents public visitors from saving keys onto the shared hosted server. Visitors do not need to enter their own keys; the deployed app uses the owner-configured secrets. Use only keys you are authorized to use and rotate any key exposed in a log, screenshot or public repository.

## Deploy to Streamlit Community Cloud

1. Push the contents of this repository to GitHub. Keep `.streamlit/secrets.toml`, `.env`, credential files, and virtual environments out of Git. The included `.gitignore` excludes them.
2. Sign in at https://share.streamlit.io/ with GitHub and authorize this repository.
3. Create an app using this repository, branch `main`, and entrypoint `app.py`.
4. In Advanced settings, choose Python 3.12.
5. Add the secrets shown above under App settings → Secrets.
6. Deploy. Streamlit assigns a public `*.streamlit.app` URL. Push later code changes to `main` to trigger a rebuild.

Official deployment and secrets guidance:
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management

## Run tests

```powershell
python -m unittest discover -s tests -v
```

## Important limitations and responsible use

- Online source retrieval depends on third-party availability and RSS search coverage. A source retrieval outage is shown transparently; FinWise should not claim a market fact is verified when no source was returned.
- The World Bank indicator is annual and can lag monthly official CPI statistics. For the current monthly release, use a recent MoSPI/RBI/PIB source linked in Market intelligence.
- Alpha Vantage free/paid access and exchange coverage vary. The quote panel does not promise real-time prices. Verify the actual exchange feed before trading.
- Online AI may produce errors or incorrect interpretations. Citations help users inspect evidence; they do not guarantee correctness.
- Offline mode is intentionally independent of the internet. It cannot update facts, rates or market data while disconnected. It uses defined rules and clearly labelled illustrative assumptions.
- Home and vehicle affordability calculations are not lender eligibility decisions. FinWise does not provide individualized investment, tax, legal, or lending advice.

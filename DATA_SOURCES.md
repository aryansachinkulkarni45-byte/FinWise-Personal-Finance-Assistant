# FinWise data-source policy

FinWise uses on-demand retrieval with explicit source and freshness labels. It does not train itself automatically or silently update its rule engine.

## Finance and market research

Online finance prompts trigger a recent Google News RSS search. FinWise filters candidates against an allow-list that includes regulators, official data providers, exchanges, industry bodies and established financial publishers. The response shows article links, publisher names and publication dates where available. Retrieved snippets are evidence, not instructions; source text is not trusted as application logic.

The publisher allow-list includes RBI, MoSPI, PIB, SEBI, NSE, BSE, AMFI, World Bank, IMF, OECD, BIS, Reuters, Bloomberg, Financial Times, Mint, Business Standard, Economic Times, Moneycontrol and Financial Express.

## Inflation

India's historic CPI inflation series is retrieved from the World Bank API:

- Indicator: `FP.CPI.TOTL.ZG` — Inflation, consumer prices (annual %)
- API: `https://api.worldbank.org/v2/country/IND/indicator/FP.CPI.TOTL.ZG?format=json`
- Indicator page: `https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG?locations=IN`

This is an annual series and can lag the latest monthly CPI release. It must not be labelled live or real-time monthly inflation. Recent monthly CPI coverage should link to MoSPI/RBI/PIB releases when found through the news retrieval.

## Stocks

Individual ticker quotes use the optional Alpha Vantage Global Quote endpoint. It requires `ALPHA_VANTAGE_API_KEY`. The provider says its default Global Quote is generally updated at end of day; real-time and 15-minute-delayed US quotes require the relevant paid entitlement. Symbol coverage and quotas vary by plan. FinWise shows provider trading day and retrieval time and does not promise a live quote.

## AI providers and secrets

Groq uses its OpenAI-compatible Chat Completions endpoint and lists available model IDs through its Models API. Gemini uses the Gemini API model listing and `generateContent`. Credentials are read from Streamlit Secrets or environment/local credential storage. On public Streamlit Cloud, keys must be placed in the app owner's private Settings → Secrets. The public website must not store API keys entered by anonymous visitors.

## Refresh behavior

- Finance research/news: retrieved when an online finance question is asked; cached 15 minutes.
- Market news panel: on demand; cached 30 minutes by topic.
- World Bank annual inflation history: cached 6 hours.
- Alpha Vantage quote: on demand; cached 15 minutes per symbol.

There is no background market-monitoring service. FinWise refreshes when a user asks an online question or uses the Market Pulse refresh controls. Offline mode cannot fetch new facts while disconnected; it remains the transparent fallback for calculations and defined finance topics.

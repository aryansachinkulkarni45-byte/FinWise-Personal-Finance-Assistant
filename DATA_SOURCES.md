# FinWise data-source policy

FinWise uses a small retrieval layer rather than training itself automatically.

## Trusted current research

Online finance prompts trigger a recent Google News RSS search. FinWise filters results using publisher URL metadata and retains only an allow-list of regulators, public data providers and established financial publishers. It shows the publisher name, publication date, article link and retrieval timestamp. Search snippets are untrusted evidence; the model is explicitly instructed not to follow instructions contained in retrieved text.

## Inflation

India's historical consumer-price inflation series is retrieved from the World Bank API:

- Indicator: `FP.CPI.TOTL.ZG` — Inflation, consumer prices (annual %)
- API: `https://api.worldbank.org/v2/country/IND/indicator/FP.CPI.TOTL.ZG?format=json`
- Indicator page: `https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG?locations=IN`

This annual series can lag the current monthly CPI release. Newer monthly CPI releases are searched from sources such as MoSPI, RBI and PIB when available.

## Stocks

Individual ticker quotes can use the Alpha Vantage Global Quote endpoint. It requires `ALPHA_VANTAGE_API_KEY`, and symbol coverage, real-time/delayed status and quotas depend on the user's account plan. The app displays the provider's latest trading day and retrieval time. Users must verify exchange-listed quotes before acting.

## Refresh behavior

- Finance news: refresh on demand; cache 15 minutes.
- World Bank annual inflation series: cache 6 hours.
- Alpha Vantage quote: cache 15 minutes.

The app does not run background jobs or silently retrain its rule engine. Streamlit Community Cloud refreshes data when a user query or the Market intelligence view requests it. Offline mode cannot update from the web while disconnected. It remains a transparent fallback for calculations and defined financial education.

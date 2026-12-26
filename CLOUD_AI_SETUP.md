# Connect Groq and Gemini to the live FinWise app

The source code already integrates both provider APIs. The live website cannot use them until the app owner adds credentials to Streamlit Community Cloud. The public web page intentionally does not accept or persist secret keys from visitors.

## One-time setup

1. Open https://share.streamlit.io/ and sign in with the GitHub account that owns the FinWise app.
2. Find the FinWise app in your workspace.
3. Open **Manage app** in the app page (bottom right), then the **⋮** menu, then **Settings**.
4. Open the **Secrets** tab.
5. Paste one or both of the following entries, replacing the placeholders with newly generated personal keys:

```toml
GROQ_API_KEY = "your-new-groq-key"
GEMINI_API_KEY = "your-new-gemini-key"
FINWISE_LOCAL_KEY_SETUP = false
```

6. Click **Save**. Streamlit Cloud restarts the app.
7. Refresh the public FinWise page. Under **Choose your assistant**, you should now see `Groq AI · Online` and `Gemini AI · Online` for each key configured.

## Create provider keys

- Groq: https://console.groq.com/keys
- Google Gemini: https://aistudio.google.com/apikey

You can configure just one provider or both. FinWise shows only providers for which a key is present. The assistant uses the selected provider for broad conversational questions and supplies retrieved finance-source context when available.

## Optional market quote key

For the individual stock-quote panel, add:

```toml
ALPHA_VANTAGE_API_KEY = "your-alpha-vantage-key"
```

This is optional. Finance news search and the World Bank annual inflation series do not require an Alpha Vantage key. Quote freshness depends on the provider's plan; default Global Quote data is generally end-of-day.

## Security

- Never commit `.streamlit/secrets.toml`, API keys, `.env`, or local credential files to GitHub.
- Never paste keys into the public FinWise chat or a screenshot.
- `FINWISE_LOCAL_KEY_SETUP = false` prevents public visitors from entering credentials that would be stored on the shared server.
- If a key has appeared in a terminal log, screenshot, or public repository, revoke it and create a replacement.

## Troubleshooting

- If the provider choices do not appear after saving, open Streamlit Cloud → Manage app → ⋮ → Settings → Secrets and check for spelling/case. The names must be exactly `GROQ_API_KEY` and `GEMINI_API_KEY`.
- Check the app's Cloud logs for an invalid or unavailable key/provider error.
- If only one provider is configured, only that one appears. This is expected.

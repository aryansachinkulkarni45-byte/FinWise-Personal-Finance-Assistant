# FinWise Online Research Edition – Deployment Checklist

- [ ] Run `python -m unittest discover -s tests -v` locally.
- [ ] Run `python -m py_compile app.py ai_client.py data_sources.py finwise_engine.py secrets_store.py`.
- [ ] Check `.gitignore`; do not commit `.streamlit/secrets.toml`, `.env`, credential JSON, or `venv/`.
- [ ] Push changes to GitHub branch `main`.
- [ ] In Streamlit Cloud, open App settings → Secrets.
- [ ] Add `GROQ_API_KEY` and `GEMINI_API_KEY` (both optional, but both can be configured).
- [ ] Set `FINWISE_LOCAL_KEY_SETUP = false` for the public deployment.
- [ ] Optionally add `ALPHA_VANTAGE_API_KEY` for individual ticker lookups.
- [ ] Confirm the app shows Groq AI and Google Gemini AI in Response mode.
- [ ] Test an open-ended finance question; confirm sources appear under the response.
- [ ] Test an inflation question; confirm annual World Bank data is labelled as annual.
- [ ] Test Market intelligence headlines and the optional ticker quote panel.
- [ ] Test Offline Rule-Based mode and confirm live-data requests are explicitly marked unavailable offline.
- [ ] Test the public URL in a private/incognito browser window.

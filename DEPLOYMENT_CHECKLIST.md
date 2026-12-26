# FinWise deployment checklist

- [ ] Run `python -m py_compile app.py ai_client.py data_sources.py finwise_engine.py secrets_store.py`.
- [ ] Run `python -m unittest discover -s tests -v`.
- [ ] Confirm `.gitignore` excludes `venv/`, `.streamlit/secrets.toml`, `.env` and local credentials JSON.
- [ ] Push the updated files to GitHub branch `main`.
- [ ] Wait for Streamlit Community Cloud to rebuild the app from `main`.
- [ ] Open the app's Manage app → Settings → Secrets page.
- [ ] Add `GROQ_API_KEY` and `GEMINI_API_KEY`; keep `FINWISE_LOCAL_KEY_SETUP = false` for the public app.
- [ ] Save Secrets and wait for Streamlit to restart.
- [ ] Verify the provider selector lists Groq AI · Online and Gemini AI · Online.
- [ ] Test a broad question with each AI provider and verify sources are displayed when retrieval succeeds.
- [ ] Test a latest market/news question, the annual World Bank inflation series, and optional Alpha Vantage ticker quote.
- [ ] Test Offline Toolkit and confirm that current data is not falsely described as live when disconnected.
- [ ] Test the public URL in an incognito browser window. Consider access restriction/rate protection before wider public sharing because AI API usage is charged/limited to the app owner's keys.

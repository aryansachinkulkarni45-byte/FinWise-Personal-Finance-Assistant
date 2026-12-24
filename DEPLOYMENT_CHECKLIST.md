# FinWise deployment checklist

- [ ] Run `python -m unittest discover -s tests -v` locally.
- [ ] Check `.gitignore` is present.
- [ ] Confirm `.streamlit/secrets.toml`, `.env`, credentials JSON, and `venv/` are not staged.
- [ ] Create a GitHub repository named `FinWise-Personal-Finance-Assistant`.
- [ ] Push the contents of this folder to branch `main`.
- [ ] Connect GitHub to Streamlit Community Cloud.
- [ ] Create app from repository / `main` / `app.py`.
- [ ] Select Python 3.12.
- [ ] Add `GROQ_API_KEY` or `GEMINI_API_KEY` in Streamlit Secrets, plus `FINWISE_LOCAL_KEY_SETUP = false`.
- [ ] Deploy and test the public URL in a private/incognito browser window.
- [ ] Test offline mode, one AI response, a ₹1 crore house question, follow-ups, and fallback behavior.

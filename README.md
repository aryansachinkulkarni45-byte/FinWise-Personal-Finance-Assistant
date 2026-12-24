# FinWise – Personal Finance Assistant

FinWise is a Streamlit chatbot for personal-finance education, budgeting and illustrative affordability calculations for users in India. It supports offline rule-based answers and optional AI providers (Groq, Gemini, and Ollama).

## Features

- Budget planning, expense management, savings and emergency-fund estimates
- Home/car affordability and EMI estimates, vehicle-cost comparisons
- Explanations of SIPs, inflation, interest, CIBIL, insurance, tax concepts, FD/RD/PPF/NPS, debt payoff and retirement
- AI chat with recent conversation context and topic-specific follow-up questions
- Transparent AI-provider errors and clearly labelled offline responses
- Indian currency formatting and lakh/crore parsing
- Dark fintech interface, suggested prompts, chat history and clear-chat action

## Run locally (Windows)

Use an existing virtual environment or create one. From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open `http://localhost:8501`.

## AI provider setup

The local app can save a key once in the current Windows user's profile (outside this repository). Supported providers are Groq, Google Gemini, and a local Ollama installation. Keys are never included in this repository.

- Groq keys: https://console.groq.com/keys
- Gemini keys: https://aistudio.google.com/apikey
- Ollama: https://ollama.com

If any previously used key was exposed in a screenshot, terminal output, public repository, or chat, revoke it and create a replacement.

## Deploy to Streamlit Community Cloud

1. Push this repository to GitHub. Keep `.streamlit/secrets.toml`, `.env`, credential files, and virtual environments out of Git. The included `.gitignore` excludes them.
2. Sign in at https://share.streamlit.io/ with GitHub and authorize access to the repository.
3. Choose **Create app** → **Yup, I have an app**, then select this repository, branch `main`, and entrypoint `app.py`.
4. In **Advanced settings**, choose Python **3.12** (the Streamlit Community Cloud default at the time this README was prepared).
5. In the **Secrets** field, add your own newly-created provider key. Example for Groq:

   ```toml
   GROQ_API_KEY = "paste-your-new-groq-key-here"
   FINWISE_LOCAL_KEY_SETUP = false
   ```

   For Gemini instead, use `GEMINI_API_KEY = "paste-your-new-gemini-key-here"`. Do not put both keys in GitHub or into source code. Set `FINWISE_LOCAL_KEY_SETUP = false` so visitors cannot save credentials onto the shared hosting server. The app owner configures the provider key once in Streamlit Cloud; site visitors do not need to provide their own key.
6. Click **Deploy**. Streamlit assigns a public `*.streamlit.app` URL.

To update the deployed app later, commit and push changes to the selected GitHub branch. Community Cloud watches the repository and rebuilds when dependencies change.

Official instructions:
- Deploy: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
- Secrets: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management
- Python version: https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/upgrade-python

## Run tests

```powershell
python -m unittest discover -s tests -v
```

## Important limitations

- Offline mode covers a set of defined finance topics; it is not a generative model and cannot answer every open-ended question.
- AI responses can be wrong. Verify important calculations, lending terms, current taxes, market data, and financial decisions.
- FinWise does not retrieve live rates, current dealer prices, loan offers, fuel prices, or tax notifications.
- Home and vehicle affordability calculations use illustrative assumptions, not bank eligibility decisions.
- FinWise provides education, not individualized investment, tax, legal, or lending advice.

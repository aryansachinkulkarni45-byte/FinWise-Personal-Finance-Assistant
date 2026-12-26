from __future__ import annotations

import json
import re
from typing import Any

import requests


class AIProviderError(RuntimeError):
    """Safe, user-facing provider error that never includes credentials."""


def _safe_provider_error(provider: str, response: requests.Response | None = None, exc: Exception | None = None) -> AIProviderError:
    if response is not None:
        status = response.status_code
        try:
            body = response.json()
            message = body.get("error", {}).get("message") or body.get("message") or ""
        except (ValueError, AttributeError):
            message = ""
        message = re.sub(r"https?://\S+", "[provider URL]", str(message)).strip()
        message = re.sub(r"(?:gsk_[A-Za-z0-9_-]{12,}|AIza[0-9A-Za-z_-]{20,})", "[redacted key]", message)
        message = message[:420]
        if status == 401 or status == 403:
            detail = "The API key was rejected or does not have permission. Check the key and provider access."
        elif status == 429:
            detail = "The provider rate limit or quota was reached. Wait, review your provider quota, or switch provider."
        elif status == 400:
            detail = "The provider rejected the request. This can happen if the selected model or request format is unsupported."
        elif status == 404:
            detail = "The selected model or endpoint was not found. FinWise will refresh its model selection on the next attempt."
        elif status >= 500:
            detail = "The AI provider is temporarily unavailable. Try again later."
        else:
            detail = f"The provider returned HTTP {status}."
        if message:
            detail += f" Provider detail: {message}"
        return AIProviderError(f"{provider}: {detail}")
    if isinstance(exc, requests.Timeout):
        return AIProviderError(f"{provider}: the request timed out. Try again or use another provider.")
    return AIProviderError(f"{provider}: could not connect. Check your internet connection and provider availability.")


def _groq_model(api_key: str, timeout: int = 12) -> str:
    preferred = ["openai/gpt-oss-120b", "llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
    try:
        response = requests.get(
            "https://api.groq.com/openai/v1/models",
            headers={"Authorization": f"Bearer {api_key}"}, timeout=timeout
        )
        if response.ok:
            models = response.json().get("data", [])
            ids = {item.get("id") for item in models if item.get("id")}
            for model in preferred:
                if model in ids:
                    return model
            # Prefer a text-capable model; omit embedding/audio/guard models.
            candidates = sorted(x for x in ids if not any(t in x.lower() for t in ("embed", "whisper", "guard", "tts", "speech")))
            if candidates:
                return candidates[0]
    except requests.RequestException:
        pass
    # The first model is a current featured Groq model; normal API errors are surfaced clearly.
    return preferred[0]


def _gemini_model(api_key: str, timeout: int = 12) -> str:
    preferred_tokens = ["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash", "gemini-2.5-flash"]
    try:
        response = requests.get(
            "https://generativelanguage.googleapis.com/v1beta/models",
            params={"key": api_key}, timeout=timeout
        )
        if not response.ok:
            raise _safe_provider_error("Gemini", response=response)
        models = response.json().get("models", [])
        available = [
            m.get("name", "").replace("models/", "")
            for m in models
            if "generateContent" in m.get("supportedGenerationMethods", [])
        ]
        for token in preferred_tokens:
            exact = next((name for name in available if name == token), None)
            if exact:
                return exact
        flash = sorted(name for name in available if "flash" in name.lower() and "preview" not in name.lower())
        if flash:
            return flash[-1]
        if available:
            return sorted(available)[-1]
    except requests.RequestException:
        pass
    # Model discovery on each call ensures retired model IDs are not baked into app code.
    raise AIProviderError("Gemini: could not retrieve a model that supports generateContent. Check the API key, project access, and Gemini API availability.")


def build_system_prompt() -> str:
    return """You are FinWise, an approachable and careful personal-finance assistant for users in India.
Answer the user's actual question naturally and directly. You are a generative AI assistant, not a keyword matcher. Use the full recent conversation as context and remember facts the user has already shared in this chat. Do not ask them to repeat details already provided.

You can help with budgeting, cash flow, savings, emergency funds, loans and EMIs, home and vehicle affordability, rent-versus-buy comparisons, petrol/CNG/EV running costs, Indian financial concepts, SIPs and mutual funds, inflation, compounding, credit scores/CIBIL, credit cards, insurance, tax concepts, FD/RD/PPF/NPS, debt payoff, retirement and net worth. You may also answer related general personal-finance questions not listed here.

Be numerically careful: show assumptions, formulas or calculation steps for estimates. Interpret a house price such as ₹1 crore as property value, not monthly salary. Interpret an income figure as income only when the wording says income/salary/earnings. Ask one concise clarification only when essential information is missing. Never invent current interest rates, fuel prices, product prices, tax rules or market returns; state when a figure is an assumption and ask for current local inputs when needed. Clearly label examples and estimates.

When current research is supplied in the system context, use it for current finance, market, policy and inflation claims. Cite source URLs from that context in Markdown and include the publisher/date. If no recent trusted source is supplied, answer general concepts only and clearly state that current conditions were not verified. Do not invent live prices, current interest rates, events, returns or policy changes.

Do not promise investment returns or recommend a specific financial product as suitable without a full profile. Explain risks and distinguish education from regulated financial, tax or legal advice. Do not request account numbers, passwords, card numbers, OTPs or other highly sensitive credentials.

At the end of every answer, add one final line in this exact format, containing 2 or 3 natural, specific questions related to the user's current question and your answer:
FOLLOWUPS: ["question 1", "question 2", "question 3"]
Do not use generic follow-ups. The questions must logically continue the conversation and must not ask for information already provided."""


def _conversation_messages(
    history: list[dict[str, str]],
    current_question: str,
    research_context: str = "",
) -> list[dict[str, str]]:
    system_content = build_system_prompt()
    if research_context:
        system_content += "\n\nCURRENT RETRIEVED FINANCE RESEARCH (use it for current claims and cite its source URLs):\n" + research_context
    messages = [{"role": "system", "content": system_content}]
    for item in history[-12:]:
        role = item.get("role")
        content = item.get("content", "")
        if role in {"user", "assistant"} and content:
            messages.append({"role": "assistant" if role == "assistant" else "user", "content": content})
    if not messages or messages[-1].get("role") != "user" or messages[-1].get("content") != current_question:
        messages.append({"role": "user", "content": current_question})
    return messages


def _parse_followups(raw_text: str) -> tuple[str, list[str]]:
    match = re.search(r"(?:^|\n)\s*FOLLOWUPS\s*:\s*(\[[\s\S]*?\])\s*$", raw_text, flags=re.IGNORECASE)
    if not match:
        return raw_text.strip(), []
    answer = raw_text[:match.start()].strip()
    try:
        values = json.loads(match.group(1))
        followups = [str(v).strip() for v in values if str(v).strip()][:3]
    except (json.JSONDecodeError, TypeError):
        followups = []
    return answer, followups


def generate_response(
    provider: str,
    api_key: str | None,
    history: list[dict[str, str]],
    current_question: str,
    ollama_model: str = "llama3.2",
    ollama_base_url: str = "http://localhost:11434",
    research_context: str = "",
) -> tuple[str, list[str], str]:
    provider = provider.lower()
    messages = _conversation_messages(history, current_question, research_context)
    if provider == "groq":
        if not api_key:
            raise AIProviderError("Groq: no saved API key was found. Add it once in the AI setup section.")
        model = _groq_model(api_key)
        try:
            response = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"model": model, "messages": messages, "temperature": 0.45, "max_tokens": 1200},
                timeout=45,
            )
        except requests.RequestException as exc:
            raise _safe_provider_error("Groq", exc=exc) from None
        if not response.ok:
            raise _safe_provider_error("Groq", response=response)
        try:
            raw = response.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError):
            raise AIProviderError("Groq: the provider returned an unexpected response format.") from None
        answer, followups = _parse_followups(str(raw))
        return answer, followups, model

    if provider == "gemini":
        if not api_key:
            raise AIProviderError("Gemini: no saved API key was found. Add it once in the AI setup section.")
        model = _gemini_model(api_key)
        contents = []
        system_instruction = ""
        for item in messages:
            if item["role"] == "system":
                system_instruction = item["content"]
            else:
                contents.append({"role": "model" if item["role"] == "assistant" else "user", "parts": [{"text": item["content"]}]})
        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {"temperature": 0.45, "maxOutputTokens": 1400},
        }
        if system_instruction:
            payload["systemInstruction"] = {"parts": [{"text": system_instruction}]}
        try:
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                params={"key": api_key}, json=payload, timeout=45
            )
        except requests.RequestException as exc:
            raise _safe_provider_error("Gemini", exc=exc) from None
        if not response.ok:
            raise _safe_provider_error("Gemini", response=response)
        try:
            parts = response.json()["candidates"][0]["content"]["parts"]
            raw = "\n".join(p.get("text", "") for p in parts if p.get("text"))
        except (ValueError, KeyError, IndexError, TypeError):
            raise AIProviderError("Gemini: the provider returned an unexpected response format or no text candidate.") from None
        answer, followups = _parse_followups(raw)
        return answer, followups, model

    if provider == "ollama":
        base = ollama_base_url.rstrip("/")
        try:
            response = requests.post(
                f"{base}/api/chat",
                json={"model": ollama_model, "messages": messages, "stream": False, "options": {"temperature": 0.45}},
                timeout=90,
            )
        except requests.RequestException as exc:
            raise _safe_provider_error("Ollama", exc=exc) from None
        if not response.ok:
            raise _safe_provider_error("Ollama", response=response)
        try:
            raw = response.json()["message"]["content"]
        except (ValueError, KeyError, TypeError):
            raise AIProviderError("Ollama: the local server returned an unexpected response format.") from None
        answer, followups = _parse_followups(str(raw))
        return answer, followups, ollama_model

    raise AIProviderError(f"Unknown AI provider: {provider}")


def context_followups(question: str, answer: str) -> list[str]:
    """Conversation-related fallback when a model omits the requested follow-up line."""
    q = question.lower()
    if any(word in q for word in ("house", "home", "property", "flat", "apartment")):
        return ["What if I increase the down payment?", "Compare a shorter and longer loan tenure", "How much monthly income should I target?"]
    if any(word in q for word in ("car", "cars", "bike", "vehicle", "petrol", "cng", "electric")):
        return ["What monthly EMI would be comfortable?", "Compare total running costs", "How much down payment should I plan?"]
    if any(word in q for word in ("tax", "80c", "deduction", "regime")):
        return ["How does this differ under the new tax regime?", "Which documents should I keep ready?", "What should I verify for this financial year?"]
    if any(word in q for word in ("sip", "mutual fund", "investment", "invest")):
        return ["Explain the risks of this investment type", "What is an index fund?", "How does time horizon affect risk?"]
    if any(word in q for word in ("budget", "income", "salary", "expense", "spend")):
        return ["Adjust this based on my fixed expenses", "How can I improve my monthly savings?", "Create a simple way to track this plan"]
    if any(word in q for word in ("emi", "loan", "interest", "debt")):
        return ["How much interest would I pay in total?", "What changes if I pay a higher down payment?", "Compare two repayment tenures"]
    if any(word in q for word in ("emergency", "save", "saving")):
        return ["Build a realistic monthly saving plan", "How should I keep short-term savings accessible?", "How long will it take to reach my target?"]
    return ["Can you explain this with an example in rupees?", "What information would make this estimate more accurate?", "What should I consider before acting on this? "]

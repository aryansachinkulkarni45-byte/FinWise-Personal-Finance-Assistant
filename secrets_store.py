from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

APP_NAME = "FinWise"


def credentials_path() -> Path:
    """Store local credentials outside the Git project directory."""
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
    return root / APP_NAME / "credentials.json"


def _streamlit_secret(name: str) -> str | None:
    try:
        import streamlit as st
        value = st.secrets.get(name)
        if value:
            return str(value).strip()
        # Backwards-compatible nested layout.
        providers = st.secrets.get("providers", {})
        aliases = {
            "GROQ_API_KEY": "groq_api_key",
            "GEMINI_API_KEY": "gemini_api_key",
            "ALPHA_VANTAGE_API_KEY": "alpha_vantage_api_key",
            "OLLAMA_MODEL": "ollama_model",
            "OLLAMA_BASE_URL": "ollama_base_url",
        }
        if isinstance(providers, dict) and aliases.get(name) in providers:
            return str(providers[aliases[name]]).strip()
    except Exception:
        return None
    return None


def load_credentials() -> dict[str, str]:
    data: dict[str, str] = {}
    path = credentials_path()
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data.update({str(k): str(v) for k, v in loaded.items() if v})
        except (OSError, json.JSONDecodeError):
            pass
    aliases = ["GROQ_API_KEY", "GEMINI_API_KEY", "ALPHA_VANTAGE_API_KEY", "OLLAMA_MODEL", "OLLAMA_BASE_URL"]
    for name in aliases:
        value = os.getenv(name) or _streamlit_secret(name)
        if value:
            data[name] = value
    data.setdefault("OLLAMA_MODEL", "llama3.2")
    data.setdefault("OLLAMA_BASE_URL", "http://localhost:11434")
    return data


def save_credentials(updates: dict[str, str]) -> Path:
    path = credentials_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    current: dict[str, Any] = {}
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                current.update(loaded)
        except (OSError, json.JSONDecodeError):
            pass
    for key, value in updates.items():
        if value and value.strip():
            current[key] = value.strip()
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(current, indent=2), encoding="utf-8")
    try:
        os.chmod(temporary, 0o600)
    except OSError:
        pass
    temporary.replace(path)
    return path


def delete_credentials() -> None:
    path = credentials_path()
    if path.exists():
        path.unlink()

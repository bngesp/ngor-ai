"""Clients de revue. Chaque destination utilise sa propre configuration."""

import os
from typing import Protocol

import httpx
from openai import OpenAI

from config import settings


class ConfigurationError(ValueError):
    """Message affichable sans contenu du fichier ni clé."""


class LLMClient(Protocol):
    def complete(self, prompt: str) -> str:
        ...


def _messages(prompt: str) -> list:
    return [
        {"role": "system", "content": "Tu es un tech lead qui fait des revues de code."},
        {"role": "user", "content": prompt},
    ]


class OpenAIClient:
    def __init__(self, url: str, key: str, model: str):
        self.url, self.key, self.model = url, key, model

    def complete(self, prompt: str) -> str:
        with OpenAI(
            api_key=self.key, base_url=self.url, max_retries=0, timeout=120,
            http_client=httpx.Client(follow_redirects=False),
        ) as client:
            response = client.chat.completions.create(model=self.model, messages=_messages(prompt))
        return response.choices[0].message.content or ""


class CompatibleClient:
    """Ne transmet pas les identifiants de projet ou d’organisation du SDK OpenAI."""

    def __init__(self, url: str, key: str, model: str):
        self.url, self.key, self.model = url, key, model

    def complete(self, prompt: str) -> str:
        headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
        # Le serveur local ne doit pas hériter du proxy du système.
        with httpx.Client(timeout=120, follow_redirects=False, trust_env=bool(self.key)) as client:
            response = client.post(
                self.url + "/chat/completions",
                headers=headers,
                json={"model": self.model, "messages": _messages(prompt)},
            )
            response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"] or ""


def get_llm_client() -> LLMClient:
    provider = os.getenv("LLM_PROVIDER", "openai").strip().lower()
    if provider not in settings.LLM_PROVIDERS:
        raise ConfigurationError("LLM_PROVIDER inconnu")
    url, key_variable = settings.LLM_PROVIDERS[provider]
    if provider == "openai" and os.getenv("OPENAI_BASE_URL", url).rstrip("/") != url:
        raise ConfigurationError("OPENAI_BASE_URL incompatible avec la destination OpenAI")
    model = os.getenv("LLM_MODEL", "gpt-4" if provider == "openai" else "").strip()
    if not model:
        raise ConfigurationError("LLM_MODEL manquant")
    key = os.getenv(key_variable, "").strip() if key_variable else ""
    if key_variable and not key:
        raise ConfigurationError(f"{key_variable} manquante")
    client = OpenAIClient if provider == "openai" else CompatibleClient
    return client(url, key, model)

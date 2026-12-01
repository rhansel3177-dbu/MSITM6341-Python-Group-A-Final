"""Suggestion providers: an LLM over an OpenAI compatible API, and rules.

DECISION: one provider class works with Groq (default, free tier), OpenRouter
and a local Ollama, because all three accept the OpenAI chat format. To switch,
change AI_BASE_URL and AI_MODEL in .env. No code change.
"""

import os

import requests
from dotenv import load_dotenv

from ai.base import SuggestionProvider
from ai.guardrails import remove_unsafe_suggestions
from ai.prompt import InvalidAIResponse, PromptBuilder, ResponseParser
from domain.suggestion import MIN_SUGGESTIONS
from ml.config import ROOT_DIR

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"
DEFAULT_TIMEOUT = 15  # seconds, as agreed in the implementation guide


class AIProviderError(RuntimeError):
    """The AI service could not be reached or returned an error."""


class OpenAICompatibleProvider(SuggestionProvider):
    """Call an LLM through the OpenAI style /chat/completions endpoint."""

    name = "ai"

    def __init__(self, base_url, model, api_key="", timeout=DEFAULT_TIMEOUT,
                 session=None):
        """
        Parameters:
            base_url (str): for example https://api.groq.com/openai/v1
            model (str): model id from the provider's console
            api_key (str): secret key (may be empty for a local Ollama)
            timeout (float): seconds before giving up
            session: object with a post() method (requests by default, a fake in tests)
        """
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout = timeout
        self.session = session or requests.Session()
        self.prompt_builder = PromptBuilder()
        self.parser = ResponseParser()

    @classmethod
    def from_env(cls):
        """Build a provider from .env, or return None when no key is set.

        Reads AI_BASE_URL, AI_MODEL, AI_API_KEY and AI_TIMEOUT. A local
        Ollama (localhost) does not need a key.

        Returns:
            OpenAICompatibleProvider or None
        """
        load_dotenv(ROOT_DIR / ".env")
        base_url = os.getenv("AI_BASE_URL") or DEFAULT_BASE_URL
        api_key = os.getenv("AI_API_KEY", "").strip()
        is_local = "localhost" in base_url or "127.0.0.1" in base_url
        if not api_key and not is_local:
            return None
        return cls(
            base_url=base_url,
            model=os.getenv("AI_MODEL") or DEFAULT_MODEL,
            api_key=api_key,
            timeout=float(os.getenv("AI_TIMEOUT") or DEFAULT_TIMEOUT),
        )

    def suggest(self, profile, prediction):
        """Ask the LLM for suggestions, validate the reply and drop unsafe ones.

        Suggestions that the model says would raise the risk are removed
        (see ai/guardrails.py). If fewer than 3 remain, the reply is treated
        as invalid, so RetentionAdvisor falls back to the rules.

        Raises:
            AIProviderError: network error, timeout or error status
            InvalidAIResponse: the reply is not usable JSON, or too few
                suggestions are left after the safety check
        """
        messages = self.prompt_builder.build(profile, prediction)
        suggestions = self.parser.parse(self._chat(messages))
        kept, removed = remove_unsafe_suggestions(suggestions, prediction.value_guide)
        if len(kept) < MIN_SUGGESTIONS:
            raise InvalidAIResponse(
                f"Only {len(kept)} AI suggestions agree with the model "
                f"({len(removed)} would raise the churn risk).")
        return kept

    def _chat(self, messages):
        """Send the messages and return the reply text.

        DECISION: ask for JSON mode first. Some models reject JSON mode with
        a 400 error, so in that case we try once more without it. The prompt
        still asks for JSON only, and the parser checks it.
        """
        # DECISION: low temperature, so the AI follows the what if table closely.
        payload = {"model": self.model, "messages": messages, "temperature": 0.2}
        response = self._post({**payload, "response_format": {"type": "json_object"}})
        if response.status_code == 400:
            response = self._post(payload)
        if response.status_code != 200:
            raise AIProviderError(
                f"AI service returned status {response.status_code}: {response.text[:200]}")
        try:
            return response.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise AIProviderError("AI service returned an unexpected response.") from error

    def _post(self, payload):
        """POST to /chat/completions, turning network problems into AIProviderError."""
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            return self.session.post(f"{self.base_url}/chat/completions", json=payload,
                                     headers=headers, timeout=self.timeout)
        except requests.RequestException as error:
            raise AIProviderError(f"Could not reach the AI service: {error}") from error

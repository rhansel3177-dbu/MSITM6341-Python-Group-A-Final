"""Tests for the AI suggestions, the response parser and the rule fallback.

No test calls a real AI service: a fake HTTP session stands in for it.
"""

import json

import pytest
import requests

from ai.prompt import InvalidAIResponse, PromptBuilder, ResponseParser
from ai.providers import AIProviderError, OpenAICompatibleProvider
from ai.rules import RuleBasedProvider
from ai.suggestions import RetentionAdvisor
from domain.suggestion import PRIORITIES, SUGGESTION_TYPES

GOOD_REPLY = {"suggestions": [
    {"priority": "High", "type": "Discount", "title": "Offer a one year contract discount",
     "reason": "Month-to-month contract raises the risk."},
    {"priority": "high", "type": "support", "title": "Free tech support for 3 months",
     "reason": "No tech support with fiber internet."},
    {"priority": "Medium", "type": "Billing", "title": "Credit for auto pay",
     "reason": "Electronic check raises the risk."},
]}


class FakeResponse:
    def __init__(self, status_code=200, content=None, text=""):
        self.status_code = status_code
        self._content = content
        self.text = text

    def json(self):
        return {"choices": [{"message": {"content": self._content}}]}


class FakeSession:
    """Returns the given responses in order and records each request."""

    def __init__(self, *responses, error=None):
        self.responses = list(responses)
        self.error = error
        self.calls = []

    def post(self, url, json=None, headers=None, timeout=None):
        self.calls.append({"url": url, "json": json, "headers": headers, "timeout": timeout})
        if self.error:
            raise self.error
        return self.responses.pop(0)


def make_provider(session):
    return OpenAICompatibleProvider(base_url="https://example.test/v1/", model="test-model",
                                    api_key="secret", session=session)


@pytest.fixture
def high_prediction(predictor, high_risk_profile):
    return predictor.predict(high_risk_profile)


# ----------------------------------------------------------------------------- parser

def test_parser_accepts_good_json():
    suggestions = ResponseParser().parse(json.dumps(GOOD_REPLY))
    assert len(suggestions) == 3
    assert suggestions[1].priority == "High"      # letter case normalized
    assert suggestions[1].type == "Support"


def test_parser_accepts_code_fence_and_bare_list():
    text = "```json\n" + json.dumps(GOOD_REPLY["suggestions"]) + "\n```"
    assert len(ResponseParser().parse(text)) == 3


def test_parser_cuts_to_five():
    items = GOOD_REPLY["suggestions"] * 3
    assert len(ResponseParser().parse(json.dumps(items))) == 5


@pytest.mark.parametrize("text", [
    "", "Sure! Here are some ideas.", '{"suggestions": []}',
    json.dumps({"suggestions": GOOD_REPLY["suggestions"][:2]}),
    json.dumps({"suggestions": [dict(GOOD_REPLY["suggestions"][0], priority="Urgent")] * 3}),
    json.dumps({"suggestions": [dict(GOOD_REPLY["suggestions"][0], title="")] * 3}),
])
def test_parser_rejects_bad_replies(text):
    with pytest.raises(InvalidAIResponse):
        ResponseParser().parse(text)


def test_prompt_contains_profile_probability_and_factors(high_risk_profile, high_prediction):
    messages = PromptBuilder().build(high_risk_profile, high_prediction)
    assert messages[0]["role"] == "system" and "JSON only" in messages[0]["content"]
    assert "Electronic check" in messages[1]["content"]
    assert "churn_probability" in messages[1]["content"]
    assert "Tenure: 3 months" in messages[1]["content"]


# ----------------------------------------------------------------------------- provider

def test_provider_sends_key_model_and_timeout(high_risk_profile, high_prediction):
    session = FakeSession(FakeResponse(content=json.dumps(GOOD_REPLY)))
    suggestions = make_provider(session).suggest(high_risk_profile, high_prediction)
    assert len(suggestions) == 3
    call = session.calls[0]
    assert call["url"] == "https://example.test/v1/chat/completions"
    assert call["headers"]["Authorization"] == "Bearer secret"
    assert call["json"]["model"] == "test-model"
    assert call["timeout"] == 15


def test_provider_retries_without_json_mode_after_400(high_risk_profile, high_prediction):
    session = FakeSession(FakeResponse(status_code=400, text="json mode not supported"),
                          FakeResponse(content=json.dumps(GOOD_REPLY)))
    make_provider(session).suggest(high_risk_profile, high_prediction)
    assert "response_format" in session.calls[0]["json"]
    assert "response_format" not in session.calls[1]["json"]


def test_provider_timeout_raises_provider_error(high_risk_profile, high_prediction):
    session = FakeSession(error=requests.Timeout("too slow"))
    with pytest.raises(AIProviderError):
        make_provider(session).suggest(high_risk_profile, high_prediction)


def test_provider_rate_limit_raises_provider_error(high_risk_profile, high_prediction):
    session = FakeSession(FakeResponse(status_code=429, text="rate limit"))
    with pytest.raises(AIProviderError, match="429"):
        make_provider(session).suggest(high_risk_profile, high_prediction)


def test_from_env_without_key_returns_none(monkeypatch):
    monkeypatch.setattr("ai.providers.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("AI_API_KEY", raising=False)
    monkeypatch.delenv("AI_BASE_URL", raising=False)
    assert OpenAICompatibleProvider.from_env() is None


def test_from_env_local_ollama_needs_no_key(monkeypatch):
    monkeypatch.setattr("ai.providers.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("AI_API_KEY", raising=False)
    monkeypatch.setenv("AI_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.setenv("AI_MODEL", "llama3.2")
    provider = OpenAICompatibleProvider.from_env()
    assert provider is not None and provider.model == "llama3.2"


# ----------------------------------------------------------------------------- rules

def test_rules_for_high_risk_customer(high_risk_profile, high_prediction):
    suggestions = RuleBasedProvider().suggest(high_risk_profile, high_prediction)
    assert 3 <= len(suggestions) <= 5
    titles = [s.title for s in suggestions]
    assert "Offer a discount on a one year contract" in titles
    assert "Add a bill credit for switching to auto pay" in titles
    assert suggestions[0].priority == "High"
    for item in suggestions:
        assert item.priority in PRIORITIES and item.type in SUGGESTION_TYPES


def test_rules_always_give_at_least_three(predictor, low_risk_profile):
    prediction = predictor.predict(low_risk_profile)
    suggestions = RuleBasedProvider().suggest(low_risk_profile, prediction)
    assert len(suggestions) >= 3
    assert all(s.priority == "Low" for s in suggestions)


# ----------------------------------------------------------------------------- advisor

def test_advisor_uses_ai_when_it_works(high_risk_profile, high_prediction):
    session = FakeSession(FakeResponse(content=json.dumps(GOOD_REPLY)))
    result = RetentionAdvisor(make_provider(session)).suggest(high_risk_profile, high_prediction)
    assert result.source == "ai"
    assert result.to_dict()["suggestions"][0]["type"] == "Discount"


@pytest.mark.parametrize("session", [
    FakeSession(error=requests.ConnectionError("AI is down")),
    FakeSession(FakeResponse(content="I cannot answer in JSON")),
    FakeSession(FakeResponse(status_code=500, text="server error")),
])
def test_advisor_falls_back_to_rules(high_risk_profile, high_prediction, session):
    result = RetentionAdvisor(make_provider(session)).suggest(high_risk_profile, high_prediction)
    assert result.source == "rules"
    assert 3 <= len(result.suggestions) <= 5


def test_advisor_without_ai_uses_rules(high_risk_profile, high_prediction):
    result = RetentionAdvisor(ai_provider=None).suggest(high_risk_profile, high_prediction)
    assert result.source == "rules"

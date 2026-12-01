"""Tests for the what if guide, the prompt rules and the AI safety check.

The main case is the one found in testing: a low risk customer with
paperless billing = No got the AI suggestion "Switch to paperless billing",
which our model says RAISES the churn risk.
"""

import json

import pytest

from ai.guardrails import is_safe, remove_unsafe_suggestions
from ai.prompt import SYSTEM_PROMPT, PromptBuilder, ResponseParser, what_if_table
from ai.providers import OpenAICompatibleProvider
from ai.suggestions import RetentionAdvisor
from domain import CustomerProfile, RiskLevel, ValueGuide
from domain.suggestion import Suggestion

# The low risk customer from the screenshot (7392-LOWRK, 6.2%).
SCREENSHOT_CUSTOMER = {
    "customerID": "7392-LOWRK", "gender": "Female", "SeniorCitizen": "No",
    "Partner": "Yes", "Dependents": "Yes", "tenure": 60, "PhoneService": "Yes",
    "MultipleLines": "No", "InternetService": "DSL", "OnlineSecurity": "Yes",
    "OnlineBackup": "Yes", "DeviceProtection": "Yes", "TechSupport": "Yes",
    "StreamingTV": "Yes", "StreamingMovies": "Yes", "Contract": "Two year",
    "PaperlessBilling": "No", "PaymentMethod": "Bank transfer (automatic)",
    "MonthlyCharges": 75, "TotalCharges": 4500,
}


def ai_item(title, field="none", value="none", priority="Low", kind="Engagement"):
    """One suggestion as the AI writes it in JSON."""
    return {"priority": priority, "type": kind, "title": title,
            "reason": "Test reason.", "change_field": field, "change_to": value}


class FakeResponse:
    def __init__(self, content):
        self.status_code = 200
        self._content = content
        self.text = ""

    def json(self):
        return {"choices": [{"message": {"content": self._content}}]}


class FakeSession:
    """Returns one AI reply and keeps the messages that were sent."""

    def __init__(self, items):
        self.reply = json.dumps({"suggestions": items})
        self.sent = None

    def post(self, url, json=None, headers=None, timeout=None):
        self.sent = json
        return FakeResponse(self.reply)


def provider_with(session):
    return OpenAICompatibleProvider(base_url="https://example.test/v1", model="test",
                                    api_key="secret", session=session)


@pytest.fixture
def low_profile():
    return CustomerProfile.from_dict(SCREENSHOT_CUSTOMER)


@pytest.fixture
def low_prediction(predictor, low_profile):
    return predictor.predict(low_profile, include_guide=True)


# ----------------------------------------------------------------------------- ValueGuide

GUIDE = ValueGuide(
    effects={"PaperlessBilling": {"No": 0.06, "Yes": 0.08},
             "Contract": {"Month-to-month": 0.90, "One year": 0.86, "Two year": 0.83}},
    current={"PaperlessBilling": "No", "Contract": "Month-to-month"},
)


def test_value_guide_compares_with_the_current_value():
    assert GUIDE.raises_risk("PaperlessBilling", "No", "Yes")
    assert not GUIDE.raises_risk("Contract", "Month-to-month", "Two year")
    assert GUIDE.safer_values("Contract", "Month-to-month") == ["Two year", "One year"]
    assert GUIDE.riskier_values("PaperlessBilling", "No") == ["Yes"]


def test_value_guide_does_not_block_unknown_fields():
    assert not GUIDE.raises_risk("MonthlyCharges", "75", "60")


# ----------------------------------------------------------------------------- what if

def test_screenshot_customer_is_low_risk(low_prediction):
    assert low_prediction.risk_level == RiskLevel.LOW
    assert low_prediction.probability == pytest.approx(0.062, abs=0.002)


def test_paperless_billing_raises_the_risk_for_the_screenshot_customer(low_prediction):
    guide = low_prediction.value_guide
    assert guide.current["PaperlessBilling"] == "No"
    assert guide.raises_risk("PaperlessBilling", "No", "Yes")


def test_what_if_covers_every_changeable_field(low_prediction):
    fields = low_prediction.value_guide.fields()
    for field in ["Contract", "PaymentMethod", "PaperlessBilling", "TechSupport",
                  "StreamingTV", "InternetService", "MultipleLines"]:
        assert field in fields


def test_what_if_skips_impossible_combinations(predictor, high_risk_data):
    """A customer with add-ons cannot be set to InternetService = No alone."""
    high_risk_data.update(OnlineSecurity="Yes")
    guide = predictor.predict(CustomerProfile.from_dict(high_risk_data),
                              include_guide=True).value_guide
    assert "No" not in guide.effects["InternetService"]


def test_two_year_contract_is_a_safer_value_for_the_high_risk_customer(predictor,
                                                                      high_risk_profile):
    guide = predictor.predict(high_risk_profile, include_guide=True).value_guide
    assert "Two year" in guide.safer_values("Contract", "Month-to-month")


def test_predict_json_is_unchanged(low_prediction):
    assert set(low_prediction.to_dict()) == {"probability", "risk_level", "model",
                                             "top_factors"}


# ----------------------------------------------------------------------------- prompt

def test_prompt_explains_lowers_and_what_if():
    assert '"lowers" means the current value PROTECTS the customer' in SYSTEM_PROMPT
    assert "changes_that_raise_risk" in SYSTEM_PROMPT
    assert "Never suggest removing a service" in SYSTEM_PROMPT
    assert "change_field" in SYSTEM_PROMPT


def test_prompt_includes_the_what_if_table(low_profile, low_prediction):
    content = PromptBuilder().build(low_profile, low_prediction)[1]["content"]
    data = json.loads(content.split("Customer data:\n", 1)[1].rsplit("\n\nReturn", 1)[0])
    paperless = next(row for row in data["what_if"] if row["field"] == "PaperlessBilling")
    assert paperless["now"] == "No"
    assert paperless["changes_that_raise_risk"] == ["Yes"]
    assert paperless["changes_that_lower_risk"] == []
    assert data["risk_guidance"].startswith("Low risk")


def test_what_if_table_matches_the_guide():
    table = what_if_table(GUIDE)
    contract = next(row for row in table if row["field"] == "Contract")
    assert contract["churn_now"] == 0.9
    assert [change["to"] for change in contract["changes_that_lower_risk"]] == \
        ["Two year", "One year"]


def test_parser_reads_change_field_and_defaults_to_none():
    items = [ai_item("Switch to paperless billing", "PaperlessBilling", "Yes"),
             {"priority": "Low", "type": "Engagement", "title": "Thank you note",
              "reason": "Loyal customer."},
             ai_item("Check in call")]
    parsed = ResponseParser().parse(json.dumps(items))
    assert (parsed[0].target_field, parsed[0].target_value) == ("PaperlessBilling", "Yes")
    assert not parsed[1].changes_a_field()
    assert "change_field" not in parsed[0].to_dict()      # frontend shape unchanged


# ----------------------------------------------------------------------------- safety check

@pytest.mark.parametrize("field, value, safe", [
    ("none", "none", True),                    # relationship action
    ("PaperlessBilling", "Yes", False),        # the screenshot case
    ("paperlessbilling", "yes", False),        # any letter case
    ("Contract", "Month-to-month", False),     # from Two year: raises the risk
    ("InternetService", "Fiber optic", False),
    ("PaperlessBilling", "Enrolled", False),   # unknown value cannot be checked
    ("PaymentMethod", "Credit card (automatic)", True),
    ("TechSupport", "Yes", True),              # keeping the current value
    ("MonthlyCharges", "60", True),            # not a changeable category field
])
def test_safety_check(low_prediction, field, value, safe):
    suggestion = Suggestion("Low", "Billing", "Title", "Reason", field, value)
    assert is_safe(suggestion, low_prediction.value_guide) is safe


def test_safety_check_is_skipped_without_a_guide():
    suggestion = Suggestion("Low", "Billing", "Switch to paperless", "Reason",
                            "PaperlessBilling", "Yes")
    kept, removed = remove_unsafe_suggestions([suggestion], None)
    assert kept == [suggestion] and removed == []


def test_provider_removes_the_screenshot_suggestion(low_profile, low_prediction):
    session = FakeSession([
        ai_item("Loyalty discount on next bill", kind="Discount"),
        ai_item("Invite to premium streaming bundle"),
        ai_item("Switch to paperless billing", "PaperlessBilling", "Yes", kind="Billing"),
        ai_item("Thank you call from the account manager"),
    ])
    suggestions = provider_with(session).suggest(low_profile, low_prediction)
    titles = [s.title for s in suggestions]
    assert "Switch to paperless billing" not in titles
    assert len(suggestions) == 3
    assert "what_if" in session.sent["messages"][1]["content"]


def test_advisor_uses_rules_when_too_few_safe_suggestions(low_profile, low_prediction):
    session = FakeSession([
        ai_item("Switch to paperless billing", "PaperlessBilling", "Yes", kind="Billing"),
        ai_item("Move to fiber optic", "InternetService", "Fiber optic", kind="Service"),
        ai_item("Thank you note"),
    ])
    result = RetentionAdvisor(provider_with(session)).suggest(low_profile, low_prediction)
    assert result.source == "rules"
    assert len(result.suggestions) >= 3


def test_api_suggestions_send_the_what_if_table(predictor):
    """End to end: the route asks the predictor for the guide."""
    from app import create_app

    session = FakeSession([ai_item("Thank you note"), ai_item("Check in call"),
                           ai_item("Satisfaction survey")])
    app = create_app(predictor=predictor,
                     advisor=RetentionAdvisor(provider_with(session)))
    response = app.test_client().post("/api/suggestions",
                                      json={"customer": SCREENSHOT_CUSTOMER})
    assert response.status_code == 200
    assert response.json["source"] == "ai"
    assert "what_if" in session.sent["messages"][1]["content"]

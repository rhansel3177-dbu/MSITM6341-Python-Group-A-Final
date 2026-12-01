"""PromptBuilder writes the LLM prompt. ResponseParser checks the LLM reply.

The reply must be JSON with 3 to 5 suggestions in the agreed shape. Anything
else raises InvalidAIResponse, and RetentionAdvisor then uses the rules.

DECISION: the prompt gives the AI the model's own what if results (the churn
probability for each value of each changeable field), so the AI never has to
guess whether a change helps. Without them, the AI used general knowledge and
suggested changes our model says raise the risk (for example "switch to
paperless billing" for a customer with paperless billing = No).
"""

import json
import re

from domain.prediction import RiskLevel
from domain.suggestion import (MAX_SUGGESTIONS, MIN_SUGGESTIONS, NO_FIELD, PRIORITIES,
                               SUGGESTION_TYPES, Suggestion)

MAX_TITLE_LENGTH = 120
MAX_REASON_LENGTH = 300

SYSTEM_PROMPT = f"""You help the retention team of a telecom company keep customers.
You receive one customer profile, the churn probability from a machine learning
model, the factors behind it, and a what if table from the same model.

Suggest {MIN_SUGGESTIONS} to {MAX_SUGGESTIONS} concrete retention actions for this customer.

How to read the data:
- top_factors: "raises" means the customer's current value adds churn risk, so an
  action may address it. "lowers" means the current value PROTECTS the customer:
  never suggest changing it.
- what_if: for each field the team can change, the churn probability now and with
  each other value. Only "changes_that_lower_risk" may be suggested.
  "changes_that_raise_risk" must never be suggested, even if they sound like good
  practice (the model learned them from real customers).

Rules:
- Base every action on the data. Do not invent facts or use general assumptions.
- Never suggest removing a service the customer pays for.
- Each reason must name the factor or what if result it responds to.
- Every action that changes a customer field must say which field and which value,
  in "change_field" and "change_to". Use "{NO_FIELD}" for both when the action
  changes no field (a call, a thank you note, a loyalty reward, a discount).
- A person reviews every action before contacting the customer.

What to suggest by risk level:
- High: address the strongest "raises" factors first, with clear offers.
- Medium: one or two small offers for the main "raises" factors, then relationship actions.
- Low: the customer is likely to stay. Suggest only relationship actions (loyalty
  reward, thank you note, check in call, satisfaction survey) with change_field
  "{NO_FIELD}". Do not change services, billing, payment or contract.

Answer with JSON only, no other text, in exactly this shape:
{{"suggestions": [{{"priority": "High", "type": "Discount",
"title": "short action, max 12 words", "reason": "one sentence",
"change_field": "Contract", "change_to": "One year"}}]}}
priority must be one of: {", ".join(PRIORITIES)}.
type must be one of: {", ".join(SUGGESTION_TYPES)}."""


class InvalidAIResponse(ValueError):
    """The AI reply is not valid JSON in the agreed shape."""


class PromptBuilder:
    """Build the chat messages sent to the LLM."""

    def build(self, profile, prediction):
        """Create the system and user messages for one customer.

        Parameters:
            profile (CustomerProfile): validated customer
            prediction (PredictionResult): output of ChurnPredictor.predict,
                with value_guide when the what if table should be included
        Returns:
            list[dict]: chat messages in the OpenAI format
        """
        details = {
            "customer_profile": profile.to_model_dict(),
            "churn_probability": round(prediction.probability, 3),
            "risk_level": prediction.risk_level.value,
            "risk_guidance": _risk_guidance(prediction.risk_level),
            "top_factors": [factor.to_dict() for factor in prediction.top_factors],
        }
        if prediction.value_guide is not None:
            details["what_if"] = what_if_table(prediction.value_guide)
        # DECISION: compact JSON (no indentation) keeps the prompt small for
        # the free tier token limits. The AI reads it just as well.
        user_prompt = ("Customer data:\n" + json.dumps(details, separators=(",", ":")) +
                       "\n\nReturn the JSON now.")
        return [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}]


def what_if_table(guide):
    """Turn a ValueGuide into the compact what if table sent to the AI.

    Example entry:
        {"field": "Contract", "now": "Month-to-month", "churn_now": 0.9,
         "changes_that_lower_risk": [{"to": "Two year", "churn": 0.83}, ...],
         "changes_that_raise_risk": []}

    Parameters:
        guide (ValueGuide): what if results for one customer
    Returns:
        list[dict]: one entry per changeable field
    """
    table = []
    for field in guide.fields():
        current = guide.current[field]
        effects = guide.effects[field]
        table.append({
            "field": field,
            "now": current,
            "churn_now": round(effects[current], 3),
            "changes_that_lower_risk": [
                {"to": value, "churn": round(effects[value], 3)}
                for value in guide.safer_values(field, current)],
            "changes_that_raise_risk": guide.riskier_values(field, current),
        })
    return table


def _risk_guidance(risk_level):
    """One line that repeats the rule for this customer's risk level."""
    if risk_level == RiskLevel.HIGH:
        return "High risk: address the strongest raises factors first."
    if risk_level == RiskLevel.MEDIUM:
        return "Medium risk: one or two small offers, then relationship actions."
    return ("Low risk: relationship actions only, change_field none. "
            "Do not change services, billing, payment or contract.")


class ResponseParser:
    """Turn the LLM text into a list of Suggestion objects, or raise."""

    def parse(self, text):
        """Parse and validate the LLM reply.

        Accepts {"suggestions": [...]} or a bare list, with or without a
        ```json code fence. More than 5 items are cut to 5.

        Parameters:
            text (str): raw reply content
        Returns:
            list[Suggestion]: 3 to 5 items
        Raises:
            InvalidAIResponse: if the reply cannot be used
        """
        if not isinstance(text, str) or not text.strip():
            raise InvalidAIResponse("The AI reply is empty.")
        try:
            data = json.loads(_strip_code_fence(text))
        except json.JSONDecodeError as error:
            raise InvalidAIResponse(f"The AI reply is not valid JSON: {error}") from error

        items = data.get("suggestions") if isinstance(data, dict) else data
        if not isinstance(items, list):
            raise InvalidAIResponse("The AI reply has no suggestions list.")

        suggestions = [_to_suggestion(item) for item in items[:MAX_SUGGESTIONS]]
        if len(suggestions) < MIN_SUGGESTIONS:
            raise InvalidAIResponse(
                f"The AI returned {len(suggestions)} suggestions, "
                f"at least {MIN_SUGGESTIONS} are needed.")
        return suggestions


def _strip_code_fence(text):
    """Remove a surrounding ```json ... ``` fence if the model added one."""
    match = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    return match.group(1) if match else text.strip()


def _match(value, options, field):
    """Return the option that matches value (any letter case), or raise."""
    if isinstance(value, str):
        for option in options:
            if option.lower() == value.strip().lower():
                return option
    raise InvalidAIResponse(f"Suggestion {field} '{value}' is not one of {options}.")


def _clean_text(value, field, max_length):
    """Return trimmed text, or raise when it is missing."""
    if not isinstance(value, str) or not value.strip():
        raise InvalidAIResponse(f"Suggestion {field} is missing.")
    return value.strip()[:max_length]


def _optional_text(value):
    """Return trimmed text, or "none" when the AI left it out or empty."""
    if not isinstance(value, str) or not value.strip():
        return NO_FIELD
    return value.strip()


def _to_suggestion(item):
    """Validate one suggestion dict from the AI reply."""
    if not isinstance(item, dict):
        raise InvalidAIResponse("Each suggestion must be a JSON object.")
    return Suggestion(
        priority=_match(item.get("priority"), PRIORITIES, "priority"),
        type=_match(item.get("type"), SUGGESTION_TYPES, "type"),
        title=_clean_text(item.get("title"), "title", MAX_TITLE_LENGTH),
        reason=_clean_text(item.get("reason"), "reason", MAX_REASON_LENGTH),
        target_field=_optional_text(item.get("change_field")),
        target_value=_optional_text(item.get("change_to")),
    )

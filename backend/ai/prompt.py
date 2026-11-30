"""PromptBuilder writes the LLM prompt. ResponseParser checks the LLM reply.

The reply must be JSON with 3 to 5 suggestions in the agreed shape. Anything
else raises InvalidAIResponse, and RetentionAdvisor then uses the rules.
"""

import json
import re

from domain.suggestion import (MAX_SUGGESTIONS, MIN_SUGGESTIONS, PRIORITIES,
                               SUGGESTION_TYPES, Suggestion)

MAX_TITLE_LENGTH = 120
MAX_REASON_LENGTH = 300

SYSTEM_PROMPT = f"""You help the retention team of a telecom company keep customers.
You receive one customer profile, the churn probability from a machine learning
model, and the factors that raise or lower that customer's churn risk.

Suggest {MIN_SUGGESTIONS} to {MAX_SUGGESTIONS} concrete retention actions for this customer.
Rules:
- Base every action on the profile and the factors. Do not invent facts.
- Each reason must name the factor or profile detail it responds to.
- Put the actions that address the strongest "raises" factors first.
- A person reviews every action before contacting the customer.

Answer with JSON only, no other text, in exactly this shape:
{{"suggestions": [{{"priority": "High", "type": "Discount",
"title": "short action, max 12 words", "reason": "one sentence"}}]}}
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
            prediction (PredictionResult): output of ChurnPredictor.predict
        Returns:
            list[dict]: chat messages in the OpenAI format
        """
        details = {
            "customer_profile": profile.to_model_dict(),
            "churn_probability": round(prediction.probability, 2),
            "risk_level": prediction.risk_level.value,
            "top_factors": [factor.to_dict() for factor in prediction.top_factors],
        }
        user_prompt = ("Customer data:\n" + json.dumps(details, indent=2) +
                       "\n\nReturn the JSON now.")
        return [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}]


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


def _to_suggestion(item):
    """Validate one suggestion dict from the AI reply."""
    if not isinstance(item, dict):
        raise InvalidAIResponse("Each suggestion must be a JSON object.")
    return Suggestion(
        priority=_match(item.get("priority"), PRIORITIES, "priority"),
        type=_match(item.get("type"), SUGGESTION_TYPES, "type"),
        title=_clean_text(item.get("title"), "title", MAX_TITLE_LENGTH),
        reason=_clean_text(item.get("reason"), "reason", MAX_REASON_LENGTH),
    )

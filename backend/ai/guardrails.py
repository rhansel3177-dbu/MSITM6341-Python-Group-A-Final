"""Safety check: drop AI suggestions that our model says would raise the risk.

The prompt tells the AI which changes lower or raise the risk, but an LLM can
still ignore it. This check makes sure such a suggestion never reaches the
retention team: every suggestion that changes a customer field is compared
with the model's what if results (ValueGuide).
"""

import logging

logger = logging.getLogger(__name__)


def is_safe(suggestion, guide):
    """Decide if one suggestion agrees with the model.

    Rules:
        1. No field change ("none"), or a field the guide does not cover
           (for example a discount on MonthlyCharges): safe.
        2. A changeable field with a value the model does not know
           (for example PaperlessBilling = "Enrolled"): not safe, because
           it cannot be checked.
        3. A value that raises the churn risk compared with today: not safe.

    Parameters:
        suggestion (Suggestion): one parsed AI suggestion
        guide (ValueGuide): what if results for the customer
    Returns:
        bool
    """
    if not suggestion.changes_a_field():
        return True
    field = _match_field(suggestion.target_field, guide)
    if field is None:
        return True
    value = _match_value(suggestion.target_value, guide.effects[field])
    if value is None:
        return False
    return not guide.raises_risk(field, guide.current[field], value)


def remove_unsafe_suggestions(suggestions, guide):
    """Keep only the suggestions that agree with the model.

    Parameters:
        suggestions (list[Suggestion]): parsed AI suggestions
        guide (ValueGuide or None): None skips the check
    Returns:
        kept (list[Suggestion]), removed (list[Suggestion])
    """
    if guide is None:
        return list(suggestions), []
    kept, removed = [], []
    for suggestion in suggestions:
        (kept if is_safe(suggestion, guide) else removed).append(suggestion)
    for suggestion in removed:
        logger.warning("Removed AI suggestion that raises the risk: %s (%s -> %s)",
                       suggestion.title, suggestion.target_field, suggestion.target_value)
    return kept, removed


def _match_field(name, guide):
    """Return the guide's field name that matches name (any letter case), or None."""
    for field in guide.fields():
        if field.lower() == name.strip().lower():
            return field
    return None


def _match_value(value, allowed):
    """Return the allowed value that matches value (any letter case), or None."""
    for option in allowed:
        if option.lower() == value.strip().lower():
            return option
    return None

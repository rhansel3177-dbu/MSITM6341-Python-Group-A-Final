"""Retention suggestion objects."""

from dataclasses import dataclass, field

PRIORITIES = ["High", "Medium", "Low"]
SUGGESTION_TYPES = ["Discount", "Contract", "Support", "Billing", "Engagement", "Service"]
MIN_SUGGESTIONS = 3
MAX_SUGGESTIONS = 5
# Used for target_field when an action changes no customer field
# (a thank you note, a call, a survey).
NO_FIELD = "none"


@dataclass(frozen=True)
class Suggestion:
    """One retention action for the retention team to review.

    Attributes:
        priority, type, title, reason: shown in the app
        target_field (str): customer field the action changes, or "none"
        target_value (str): the value the action moves that field to, or "none"

    target_field and target_value stay inside the backend: the safety check
    uses them, but to_dict() keeps the 4 field JSON shape the frontend uses.
    """

    priority: str
    type: str
    title: str
    reason: str
    target_field: str = NO_FIELD
    target_value: str = NO_FIELD

    def changes_a_field(self):
        """True if the action moves a customer field to a new value."""
        return self.target_field != NO_FIELD and self.target_value != NO_FIELD

    def to_dict(self):
        """Return the JSON shape agreed for /api/suggestions."""
        return {"priority": self.priority, "type": self.type,
                "title": self.title, "reason": self.reason}


@dataclass(frozen=True)
class SuggestionResult:
    """Everything /api/suggestions returns.

    Attributes:
        source (str): "ai" when the AI answered, "rules" for the fallback
        suggestions (list[Suggestion]): 3 to 5 items
    """

    source: str
    suggestions: list = field(default_factory=list)

    def to_dict(self):
        """Return the JSON shape agreed for /api/suggestions."""
        return {"source": self.source,
                "suggestions": [item.to_dict() for item in self.suggestions]}

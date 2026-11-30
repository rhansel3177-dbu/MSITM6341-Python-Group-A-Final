"""Retention suggestion objects."""

from dataclasses import dataclass, field

PRIORITIES = ["High", "Medium", "Low"]
SUGGESTION_TYPES = ["Discount", "Contract", "Support", "Billing", "Engagement", "Service"]
MIN_SUGGESTIONS = 3
MAX_SUGGESTIONS = 5


@dataclass(frozen=True)
class Suggestion:
    """One retention action for the retention team to review."""

    priority: str
    type: str
    title: str
    reason: str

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

"""Domain layer: plain Python objects for customers, predictions and suggestions.

Nothing in this package imports Flask, scikit-learn or an AI client, so these
classes are easy to test and every other layer can depend on them.
"""

from domain.customer import CustomerProfile, ValidationError
from domain.prediction import Factor, PredictionResult, RiskLevel, ValueGuide
from domain.suggestion import Suggestion, SuggestionResult

__all__ = [
    "CustomerProfile",
    "ValidationError",
    "Factor",
    "PredictionResult",
    "RiskLevel",
    "ValueGuide",
    "Suggestion",
    "SuggestionResult",
]

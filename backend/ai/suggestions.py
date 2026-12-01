"""RetentionAdvisor: try the AI first, fall back to rules on any problem.

Usage in Flask (create once at startup):

    from ai.suggestions import RetentionAdvisor

    advisor = RetentionAdvisor.from_env()
    profile = CustomerProfile.from_dict(request.json["customer"])
    prediction = predictor.predict(profile, include_guide=True)  # what if results for the AI
    result = advisor.suggest(profile, prediction)  # SuggestionResult
    return jsonify(result.to_dict())
"""

import logging

from ai.prompt import InvalidAIResponse
from ai.providers import AIProviderError, OpenAICompatibleProvider
from ai.rules import RuleBasedProvider
from domain.suggestion import SuggestionResult

logger = logging.getLogger(__name__)


class RetentionAdvisor:
    """Create retention suggestions with an AI provider and a rule fallback."""

    def __init__(self, ai_provider=None, fallback=None):
        """
        Parameters:
            ai_provider (SuggestionProvider or None): None means rules only
            fallback (SuggestionProvider): used when the AI fails
        """
        self.ai_provider = ai_provider
        self.fallback = fallback or RuleBasedProvider()

    @classmethod
    def from_env(cls):
        """Use the AI settings in .env. Without an AI key, rules only."""
        provider = OpenAICompatibleProvider.from_env()
        if provider is None:
            logger.warning("AI_API_KEY is not set: using rule based suggestions only.")
        return cls(ai_provider=provider)

    def suggest(self, profile, prediction):
        """Return suggestions from the AI, or from the rules if the AI fails.

        The AI can fail in many ways (no network, timeout, free tier limit,
        bad JSON). None of them should break the app, so all of them fall
        back to the rules with source "rules".

        Parameters:
            profile (CustomerProfile): validated customer
            prediction (PredictionResult): the churn prediction
        Returns:
            SuggestionResult
        """
        if self.ai_provider is not None:
            try:
                return SuggestionResult(source="ai",
                                        suggestions=self.ai_provider.suggest(profile, prediction))
            except (AIProviderError, InvalidAIResponse) as error:
                logger.warning("AI suggestions failed, using rules: %s", error)
            except Exception:  # noqa: BLE001  (an AI problem must never break the demo)
                logger.exception("Unexpected error in the AI provider, using rules.")
        return SuggestionResult(source="rules",
                                suggestions=self.fallback.suggest(profile, prediction))

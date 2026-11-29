"""SuggestionProvider: the interface every suggestion source follows."""

from abc import ABC, abstractmethod


class SuggestionProvider(ABC):
    """Anything that can create retention suggestions for one customer."""

    name = "provider"

    @abstractmethod
    def suggest(self, profile, prediction):
        """Return 3 to 5 Suggestion objects.

        Parameters:
            profile (CustomerProfile): validated customer
            prediction (PredictionResult): the churn prediction
        Returns:
            list[Suggestion]
        """

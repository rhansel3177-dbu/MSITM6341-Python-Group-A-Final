"""Prediction objects: risk level, top factors and the full result."""

from dataclasses import dataclass, field
from enum import Enum

# Risk cutoffs agreed in the implementation guide and the proposal.
MEDIUM_CUTOFF = 0.40
HIGH_CUTOFF = 0.70


class RiskLevel(str, Enum):
    """Low below 40%, Medium 40% to 70%, High above 70%."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"

    @classmethod
    def from_probability(cls, probability):
        """Map a churn probability to a risk level.

        Parameters:
            probability (float): churn probability between 0 and 1
        Returns:
            RiskLevel
        """
        if probability > HIGH_CUTOFF:
            return cls.HIGH
        if probability >= MEDIUM_CUTOFF:
            return cls.MEDIUM
        return cls.LOW


@dataclass(frozen=True)
class Factor:
    """One reason behind a prediction.

    Attributes:
        feature (str): readable label, for example "Contract: Month-to-month"
        direction (str): "raises" or "lowers" the churn risk
        impact (float): size of the effect (absolute log odds contribution)
        column (str): source column in the data, for example "Contract"
    """

    feature: str
    direction: str
    impact: float
    column: str = ""

    def to_dict(self):
        """Return the JSON shape agreed for /api/predict."""
        return {"feature": self.feature, "direction": self.direction,
                "impact": round(self.impact, 3)}


@dataclass(frozen=True)
class PredictionResult:
    """Everything /api/predict returns for one customer."""

    probability: float
    risk_level: RiskLevel
    model: str
    top_factors: list = field(default_factory=list)

    def to_dict(self):
        """Return the JSON shape agreed for /api/predict."""
        return {
            "probability": round(self.probability, 4),
            "risk_level": self.risk_level.value,
            "model": self.model,
            "top_factors": [factor.to_dict() for factor in self.top_factors],
        }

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
class ValueGuide:
    """What if analysis: the model's churn probability for each possible value.

    For one customer and each field a retention team can change (Contract,
    PaymentMethod, TechSupport, ...), it holds the churn probability the
    model predicts if only that field is set to each allowed value. The
    customer's current value is included, so changes can be compared.

    Example: {"PaperlessBilling": {"No": 0.06, "Yes": 0.08}} for a customer
    with "No" means that moving them to paperless billing RAISES the risk.

    Attributes:
        effects (dict): field -> {value: churn probability}
        current (dict): field -> the customer's current value
    """

    effects: dict
    current: dict = field(default_factory=dict)
    # Probability differences smaller than this are treated as "no change".
    TOLERANCE = 1e-6

    def fields(self):
        """Return the changeable fields, in a fixed order."""
        return list(self.effects)

    def effect(self, field, value):
        """Return the effect of one value, or None if the field or value is unknown."""
        return self.effects.get(field, {}).get(value)

    def raises_risk(self, field, current, target):
        """True if changing field from current to target raises the churn risk.

        Unknown fields or values return False: the guide only blocks changes
        it knows are harmful.
        """
        before, after = self.effect(field, current), self.effect(field, target)
        if before is None or after is None:
            return False
        return after > before + self.TOLERANCE

    def safer_values(self, field, current):
        """Values that would lower the risk compared with current, best first."""
        before = self.effect(field, current)
        if before is None:
            return []
        values = self.effects[field]
        return sorted((v for v in values if values[v] < before - self.TOLERANCE),
                      key=values.get)

    def riskier_values(self, field, current):
        """Values that would raise the risk compared with current."""
        before = self.effect(field, current)
        if before is None:
            return []
        values = self.effects[field]
        return [v for v in values if values[v] > before + self.TOLERANCE]


@dataclass(frozen=True)
class PredictionResult:
    """Everything /api/predict returns for one customer."""

    probability: float
    risk_level: RiskLevel
    model: str
    top_factors: list = field(default_factory=list)
    # Filled only when the suggestions need it (ChurnPredictor.predict with
    # include_guide=True). Not part of the /api/predict JSON.
    value_guide: ValueGuide = None

    def to_dict(self):
        """Return the JSON shape agreed for /api/predict."""
        return {
            "probability": round(self.probability, 4),
            "risk_level": self.risk_level.value,
            "model": self.model,
            "top_factors": [factor.to_dict() for factor in self.top_factors],
        }

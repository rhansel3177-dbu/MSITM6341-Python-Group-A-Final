"""RuleBasedProvider: retention suggestions without any AI.

Used when the AI is off, slow, out of free requests, or returns bad JSON,
so /api/suggestions always answers and the demo never breaks.
"""

from ai.base import SuggestionProvider
from domain.prediction import RiskLevel
from domain.suggestion import MAX_SUGGESTIONS, MIN_SUGGESTIONS, Suggestion

# Customers in their first year churn the most (47% in the midterm EDA).
NEW_CUSTOMER_MONTHS = 12
HIGH_MONTHLY_CHARGES = 70.0


def _rules(profile):
    """Return (column, type, title, reason) for every rule this customer matches.

    The column links each rule to the factor it answers, so the rules can be
    ordered by the customer's own top factors.
    """
    has_internet = profile.InternetService != "No"
    candidates = [
        (profile.Contract == "Month-to-month", "Contract", "Discount",
         "Offer a discount on a one year contract",
         "Month-to-month customers churn far more than customers on contracts."),
        (has_internet and profile.TechSupport == "No", "TechSupport", "Support",
         "Give 3 months of free tech support",
         "Customer has internet service but no tech support."),
        (has_internet and profile.OnlineSecurity == "No", "OnlineSecurity", "Service",
         "Offer a free online security trial",
         "Customers without online security leave more often."),
        (profile.PaymentMethod == "Electronic check", "PaymentMethod", "Billing",
         "Add a bill credit for switching to auto pay",
         "Electronic check payers churn more often than auto pay customers."),
        (profile.tenure <= NEW_CUSTOMER_MONTHS, "tenure", "Engagement",
         "Schedule a welcome call this week",
         f"Only {profile.tenure} months as a customer. Early contact builds loyalty."),
        (profile.InternetService == "Fiber optic", "InternetService", "Service",
         "Check fiber service quality and plan fit",
         "Fiber optic customers churn more, often over price or service issues."),
        (profile.MonthlyCharges >= HIGH_MONTHLY_CHARGES, "MonthlyCharges", "Discount",
         "Review the plan for a lower monthly price",
         f"Monthly charges of ${profile.MonthlyCharges:,.2f} are above average."),
    ]
    return [rule[1:] for rule in candidates if rule[0]]


# Always valid, used to reach at least 3 suggestions.
GENERIC_RULES = [
    ("", "Engagement", "Send a thank you note with a loyalty perk",
     "Regular appreciation keeps satisfied customers engaged."),
    ("", "Engagement", "Ask for feedback in a short satisfaction survey",
     "Feedback finds problems before the customer decides to leave."),
    ("", "Service", "Review the services the customer actually uses",
     "A plan that fits the customer's needs reduces the reasons to leave."),
]


class RuleBasedProvider(SuggestionProvider):
    """Create 3 to 5 suggestions from simple, explainable rules."""

    name = "rules"

    def suggest(self, profile, prediction):
        """Pick the rules that match this customer, top factors first.

        Parameters:
            profile (CustomerProfile): validated customer
            prediction (PredictionResult): the churn prediction
        Returns:
            list[Suggestion]: 3 to 5 items
        """
        factor_rank = {factor.column: index
                       for index, factor in enumerate(prediction.top_factors)
                       if factor.direction == "raises"}
        matched = sorted(_rules(profile),
                         key=lambda rule: factor_rank.get(rule[0], len(factor_rank)))
        chosen = matched[:MAX_SUGGESTIONS]
        for generic in GENERIC_RULES:
            if len(chosen) >= MIN_SUGGESTIONS:
                break
            chosen.append(generic)

        return [Suggestion(priority=_priority(prediction.risk_level, index),
                           type=kind, title=title, reason=reason)
                for index, (_column, kind, title, reason) in enumerate(chosen)]


def _priority(risk_level, index):
    """High risk: first two High, rest Medium. Medium risk: Medium. Low risk: Low."""
    if risk_level == RiskLevel.HIGH:
        return "High" if index < 2 else "Medium"
    if risk_level == RiskLevel.MEDIUM:
        return "Medium"
    return "Low"

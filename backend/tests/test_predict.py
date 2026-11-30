"""Tests for risk levels, ChurnPredictor and the factor explainer."""

import pytest

from domain import CustomerProfile, RiskLevel
from ml.predict import ChurnPredictor, ModelNotTrainedError, format_factor_label


@pytest.mark.parametrize("probability, expected", [
    (0.0, RiskLevel.LOW), (0.39, RiskLevel.LOW), (0.40, RiskLevel.MEDIUM),
    (0.70, RiskLevel.MEDIUM), (0.71, RiskLevel.HIGH), (1.0, RiskLevel.HIGH),
])
def test_risk_cutoffs(probability, expected):
    assert RiskLevel.from_probability(probability) == expected


def test_high_risk_customer(predictor, high_risk_profile):
    result = predictor.predict(high_risk_profile)
    assert 0 <= result.probability <= 1
    assert result.risk_level == RiskLevel.HIGH
    assert result.model == "logistic_regression"


def test_low_risk_customer(predictor, low_risk_profile):
    result = predictor.predict(low_risk_profile)
    assert result.risk_level == RiskLevel.LOW


def test_response_shape(predictor, high_risk_profile):
    data = predictor.predict(high_risk_profile).to_dict()
    assert set(data) == {"probability", "risk_level", "model", "top_factors"}
    assert len(data["top_factors"]) == 6
    for factor in data["top_factors"]:
        assert set(factor) == {"feature", "direction", "impact"}
        assert factor["direction"] in ("raises", "lowers")
        assert factor["impact"] >= 0


def test_factors_are_sorted_by_impact(predictor, high_risk_profile):
    impacts = [f.impact for f in predictor.predict(high_risk_profile).top_factors]
    assert impacts == sorted(impacts, reverse=True)


def test_high_risk_factors_raise_risk(predictor, high_risk_profile):
    factors = predictor.predict(high_risk_profile).top_factors
    assert factors[0].feature == "Tenure: 3 months"
    assert all(f.direction == "raises" for f in factors)


def test_month_to_month_contract_raises_risk(predictor, high_risk_profile):
    """The dropped dummy (Month-to-month) still shows up, against the average customer."""
    row = predictor.to_frame(high_risk_profile)
    assert predictor.explainer.contributions(row)["Contract"] > 0


def test_two_year_contract_lowers_risk(predictor, high_risk_data):
    month_to_month = predictor.predict(CustomerProfile.from_dict(high_risk_data))
    high_risk_data["Contract"] = "Two year"
    two_year = predictor.predict(CustomerProfile.from_dict(high_risk_data))
    assert two_year.probability < month_to_month.probability


def test_low_risk_factors_lower_risk(predictor, low_risk_profile):
    labels = {f.feature: f.direction for f in predictor.predict(low_risk_profile).top_factors}
    assert labels["Contract: Two year"] == "lowers"


def test_new_customer_with_blank_total(predictor, high_risk_data):
    high_risk_data.update(tenure=0, TotalCharges="")
    result = predictor.predict(CustomerProfile.from_dict(high_risk_data))
    assert 0 <= result.probability <= 1


def test_missing_model_files_give_a_clear_error(tmp_path):
    with pytest.raises(ModelNotTrainedError, match="train.py"):
        ChurnPredictor.load(tmp_path / "none.joblib", tmp_path / "none.json")


@pytest.mark.parametrize("column, value, expected", [
    ("tenure", 3, "Tenure: 3 months"),
    ("tenure", 1, "Tenure: 1 month"),
    ("MonthlyCharges", 89.5, "Monthly charges: $89.50"),
    ("Contract", "Month-to-month", "Contract: Month-to-month"),
    ("PaymentMethod", "Electronic check", "Payment: Electronic check"),
])
def test_factor_labels(column, value, expected):
    assert format_factor_label(column, value) == expected

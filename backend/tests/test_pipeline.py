"""Tests that the pipeline builds the midterm features and reproduces its results."""

import pandas as pd
import pytest

from ml.config import MIDTERM_METRICS
from ml.features import FeatureEngineer
from ml.train import METRIC_TOLERANCE, compare_with_midterm


def customers(**columns):
    """A small customer table with the columns FeatureEngineer needs."""
    base = {
        "tenure": [0, 12, 13, 48, 72],
        "MonthlyCharges": [20.0, 50.0, 70.0, 90.0, 100.0],
        "TotalCharges": [0.0, 600.0, 910.0, 4320.0, 7200.0],
        "PhoneService": ["Yes", "Yes", "No", "Yes", "Yes"],
        "MultipleLines": ["No", "Yes", "No", "Yes", "Yes"],
        "OnlineSecurity": ["No", "Yes", "No", "Yes", "Yes"],
        "OnlineBackup": ["No", "No", "No", "Yes", "Yes"],
        "DeviceProtection": ["No", "No", "No", "Yes", "Yes"],
        "TechSupport": ["No", "No", "No", "Yes", "Yes"],
        "StreamingTV": ["No", "No", "Yes", "Yes", "Yes"],
        "StreamingMovies": ["No", "No", "Yes", "Yes", "Yes"],
    }
    base.update(columns)
    return pd.DataFrame(base)


def test_num_services_counts_yes_values():
    result = FeatureEngineer().transform(customers())
    assert result["NumServices"].tolist() == [1, 3, 2, 8, 8]


def test_avg_monthly_spend_uses_monthly_charges_for_new_customers():
    result = FeatureEngineer().transform(customers())
    assert result["AvgMonthlySpend"].tolist() == [20.0, 50.0, 70.0, 90.0, 100.0]


def test_tenure_groups_use_the_midterm_bins():
    result = FeatureEngineer().transform(customers())
    assert result["TenureGroup"].tolist() == ["0-12m", "0-12m", "13-24m", "25-48m", "49-72m"]


def test_tenure_above_72_months_still_gets_a_group():
    data = customers(tenure=[80, 1, 1, 1, 1])
    assert FeatureEngineer().transform(data)["TenureGroup"].iloc[0] == "49-72m"


def test_feature_engineer_does_not_change_the_input():
    data = customers()
    FeatureEngineer().transform(data)
    assert "NumServices" not in data.columns


def test_metrics_match_midterm(trained_files):
    """Same split, same features, same model: same results as the midterm report."""
    _, _, metadata = trained_files
    assert len(metadata["feature_names"]) == 28
    assert metadata["n_train"] == 5634
    assert metadata["n_test"] == 1409
    assert compare_with_midterm(metadata["test_metrics"]) == {}
    for name, value in MIDTERM_METRICS.items():
        assert metadata["test_metrics"][name] == pytest.approx(value, abs=METRIC_TOLERANCE)


def test_confusion_matrix_matches_midterm(trained_files):
    """Midterm report, tuned Logistic Regression at threshold 0.5."""
    _, _, metadata = trained_files
    assert metadata["confusion_matrix"] == {"true_negative": 757, "false_positive": 278,
                                            "false_negative": 85, "true_positive": 289}


def test_risk_counts_cover_the_test_set(trained_files):
    _, _, metadata = trained_files
    assert sum(metadata["test_risk_counts"].values()) == 1409


def test_metadata_includes_the_cleaning_report(trained_files):
    _, _, metadata = trained_files
    assert metadata["data_cleaning"]["blank_total_charges"] == 11

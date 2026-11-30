"""Tests for TelcoDataLoader and TelcoDataCleaner."""

import pandas as pd
import pytest

from ml.cleaning import DataQualityError, TelcoDataCleaner
from ml.data import DataFileNotFoundError, TelcoDataLoader, load_clean_data


def raw_rows(**changes):
    """Two raw customers in the Kaggle format, with optional column changes."""
    rows = pd.DataFrame({
        "customerID": ["0001-A", "0002-B"],
        "gender": ["Female ", "Male"],
        "SeniorCitizen": [0, 1],
        "Partner": ["Yes", "No"],
        "Dependents": ["No", "No"],
        "tenure": [0, 12],
        "PhoneService": ["No", "Yes"],
        "MultipleLines": ["No phone service", "Yes"],
        "InternetService": ["No", "DSL"],
        "OnlineSecurity": ["No internet service", "Yes"],
        "OnlineBackup": ["No internet service", "No"],
        "DeviceProtection": ["No internet service", "No"],
        "TechSupport": ["No internet service", "Yes"],
        "StreamingTV": ["No internet service", "No"],
        "StreamingMovies": ["No internet service", "No"],
        "Contract": ["Month-to-month", "One year"],
        "PaperlessBilling": ["Yes", "No"],
        "PaymentMethod": ["Mailed check", "Electronic check"],
        "MonthlyCharges": [20.0, 50.0],
        "TotalCharges": [" ", "600.0"],
        "Churn": ["No", "Yes"],
    })
    for column, values in changes.items():
        rows[column] = values
    return rows


def test_cleaner_fixes_every_issue():
    clean, report = TelcoDataCleaner().clean(raw_rows())
    assert clean.loc[0, "gender"] == "Female"                # spaces stripped
    assert clean["TotalCharges"].tolist() == [0.0, 600.0]    # text -> number, blank -> 0
    assert clean["SeniorCitizen"].tolist() == ["No", "Yes"]
    assert clean.loc[0, "OnlineSecurity"] == "No"
    assert clean.loc[0, "MultipleLines"] == "No"
    assert report.blank_total_charges == 1
    assert report.recoded_values["OnlineSecurity"] == 1
    assert report.recoded_values["MultipleLines"] == 1


def test_cleaner_does_not_change_the_input():
    raw = raw_rows()
    TelcoDataCleaner().clean(raw)
    assert raw.loc[0, "TotalCharges"] == " "


def test_duplicates_are_removed():
    raw = pd.concat([raw_rows(), raw_rows().iloc[[0]]], ignore_index=True)
    clean, report = TelcoDataCleaner().clean(raw)
    assert len(clean) == 2
    assert report.duplicates_removed == 1


def test_blank_total_for_existing_customer_is_an_error():
    with pytest.raises(DataQualityError, match="tenure > 0"):
        TelcoDataCleaner().clean(raw_rows(TotalCharges=["10.0", " "]))


def test_inconsistent_charges_are_reported_not_removed():
    clean, report = TelcoDataCleaner().clean(raw_rows(TotalCharges=[" ", "100.0"]))
    assert report.inconsistent_charges == 1
    assert len(clean) == 2


def test_loader_explains_a_missing_file(tmp_path):
    with pytest.raises(DataFileNotFoundError, match="kaggle"):
        TelcoDataLoader(tmp_path / "missing.csv").load()


def test_loader_rejects_missing_columns(tmp_path):
    path = tmp_path / "bad.csv"
    raw_rows().drop(columns=["Contract"]).to_csv(path, index=False)
    with pytest.raises(ValueError, match="Contract"):
        TelcoDataLoader(path).load()


def test_real_data_matches_the_midterm_report():
    """Numbers from the midterm report: 7,043 customers, 11 blank totals, 26.5% churn."""
    clean, report = load_clean_data()
    assert clean.shape == (7043, 21)
    assert report.blank_total_charges == 11
    assert report.duplicates_removed == 0
    assert report.inconsistent_charges == 2
    assert sum(report.recoded_values[col] for col in
               ["OnlineSecurity", "OnlineBackup", "DeviceProtection",
                "TechSupport", "StreamingTV", "StreamingMovies"]) == 9156
    assert report.recoded_values["MultipleLines"] == 682
    assert clean["Churn"].eq("Yes").mean() == pytest.approx(0.265, abs=0.001)
    assert clean.isna().sum().sum() == 0

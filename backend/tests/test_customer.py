"""Tests for CustomerProfile validation (the 400 error cases)."""

import pytest

from domain import CustomerProfile, ValidationError


def test_valid_customer_is_normalized(high_risk_data):
    profile = CustomerProfile.from_dict(high_risk_data)
    assert profile.SeniorCitizen == "No"          # 0 -> "No"
    assert profile.tenure == 3
    assert profile.customer_id == "4821-KLMZQ"
    assert len(profile.to_model_dict()) == 19


def test_missing_field_is_rejected(high_risk_data):
    del high_risk_data["tenure"]
    with pytest.raises(ValidationError, match="tenure is required"):
        CustomerProfile.from_dict(high_risk_data)


def test_unknown_category_is_rejected(high_risk_data):
    high_risk_data["Contract"] = "Three year"
    with pytest.raises(ValidationError, match="Contract 'Three year' is not valid"):
        CustomerProfile.from_dict(high_risk_data)


@pytest.mark.parametrize("value", ["abc", -5, True])
def test_bad_monthly_charges_are_rejected(high_risk_data, value):
    high_risk_data["MonthlyCharges"] = value
    with pytest.raises(ValidationError, match="MonthlyCharges"):
        CustomerProfile.from_dict(high_risk_data)


def test_numbers_as_text_and_any_case_are_accepted(high_risk_data):
    high_risk_data.update(MonthlyCharges="89.50", tenure="3", Contract="month-to-month")
    profile = CustomerProfile.from_dict(high_risk_data)
    assert profile.MonthlyCharges == 89.5
    assert profile.Contract == "Month-to-month"


def test_fractional_tenure_is_rejected(high_risk_data):
    high_risk_data["tenure"] = 3.5
    with pytest.raises(ValidationError, match="whole number"):
        CustomerProfile.from_dict(high_risk_data)


def test_blank_total_charges_is_zero_for_new_customers(high_risk_data):
    high_risk_data.update(tenure=0, TotalCharges="")
    assert CustomerProfile.from_dict(high_risk_data).TotalCharges == 0.0


def test_blank_total_charges_is_rejected_after_month_zero(high_risk_data):
    high_risk_data["TotalCharges"] = " "
    with pytest.raises(ValidationError, match="TotalCharges is required"):
        CustomerProfile.from_dict(high_risk_data)


def test_no_internet_service_maps_to_no(high_risk_data):
    high_risk_data.update(InternetService="No", OnlineSecurity="No internet service",
                          OnlineBackup="No internet service",
                          DeviceProtection="No internet service",
                          TechSupport="No internet service",
                          StreamingTV="No internet service",
                          StreamingMovies="No internet service")
    profile = CustomerProfile.from_dict(high_risk_data)
    assert profile.OnlineSecurity == "No"


def test_addon_without_internet_is_rejected(high_risk_data):
    high_risk_data.update(InternetService="No", TechSupport="Yes")
    with pytest.raises(ValidationError, match="TechSupport"):
        CustomerProfile.from_dict(high_risk_data)


def test_multiple_lines_without_phone_is_rejected(high_risk_data):
    high_risk_data.update(PhoneService="No", MultipleLines="Yes")
    with pytest.raises(ValidationError, match="MultipleLines"):
        CustomerProfile.from_dict(high_risk_data)


def test_all_errors_are_reported_together(high_risk_data):
    del high_risk_data["gender"]
    high_risk_data["MonthlyCharges"] = "abc"
    with pytest.raises(ValidationError) as error:
        CustomerProfile.from_dict(high_risk_data)
    assert len(error.value.errors) == 2


def test_non_object_is_rejected():
    with pytest.raises(ValidationError):
        CustomerProfile.from_dict(["not", "a", "dict"])

"""TelcoDataCleaner: turn the raw Kaggle CSV into clean, consistent data.

Same steps and decisions as the midterm Task 2.1, rewritten as one class:
    1. Strip spaces from every text column.
    2. Convert TotalCharges from text to a number.
    3. Fill the blank TotalCharges with $0 (all are brand new customers).
    4. Remove duplicate customers.
    5. Check numeric ranges and charges consistency (reported, not changed).
    6. Standardize categories: SeniorCitizen 0/1 -> No/Yes, and
       "No internet service" / "No phone service" -> "No".

Each step is its own method, clean() runs them in order and returns the
cleaned data together with a CleaningReport of what changed.
"""

import logging
from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd

from ml.config import INTERNET_ADDONS

logger = logging.getLogger(__name__)

CUSTOMER_ID = "customerID"


class DataQualityError(ValueError):
    """The raw data breaks an assumption the cleaning relies on."""


@dataclass
class CleaningReport:
    """What the cleaner found and changed. Saved in the model metadata.

    Attributes:
        rows_in (int): rows in the raw file
        rows_out (int): rows after cleaning
        blank_total_charges (int): blank TotalCharges filled with $0
        duplicates_removed (int): duplicate customerIDs dropped
        negative_values (int): negative tenure or charges found
        inconsistent_charges (int): TotalCharges far from tenure x MonthlyCharges (kept)
        recoded_values (dict): column -> number of values standardized
    """

    rows_in: int = 0
    rows_out: int = 0
    blank_total_charges: int = 0
    duplicates_removed: int = 0
    negative_values: int = 0
    inconsistent_charges: int = 0
    recoded_values: dict = field(default_factory=dict)

    def to_dict(self):
        """Return the report as a plain dict (JSON serializable)."""
        return asdict(self)


class TelcoDataCleaner:
    """Clean the raw Telco churn data, like the midterm Task 2.1."""

    # Charges are flagged when TotalCharges is outside 50% to 150% of
    # tenure x MonthlyCharges. Prices change over time, so small gaps are normal.
    CONSISTENCY_LOW = 0.5
    CONSISTENCY_HIGH = 1.5

    def clean(self, raw_df):
        """Run every cleaning step in order.

        Parameters:
            raw_df (DataFrame): the raw Kaggle data (7,043 x 21)
        Returns:
            clean_df (DataFrame), report (CleaningReport)
        Raises:
            DataQualityError: if a blank TotalCharges belongs to a customer
                with tenure > 0 (the $0 rule would then be wrong)
        """
        report = CleaningReport(rows_in=len(raw_df))
        df = self._strip_whitespace(raw_df)
        df = self._convert_total_charges(df)
        df = self._fill_blank_total_charges(df, report)
        df = self._remove_duplicates(df, report)
        self._check_numeric_ranges(df, report)
        self._check_charges_consistency(df, report)
        df = self._standardize_categories(df, report)
        report.rows_out = len(df)
        logger.info("Cleaned data: %s", report.to_dict())
        return df, report

    @staticmethod
    def _strip_whitespace(df):
        """Strip leading and trailing spaces from every text column.

        Defensive step: "Yes" and "Yes " would otherwise be two categories.
        """
        df = df.copy()
        for column in df.select_dtypes(include=["object", "string"]).columns:
            df[column] = df[column].str.strip()
        return df

    @staticmethod
    def _convert_total_charges(df):
        """Convert TotalCharges from text to a number. Blank text becomes NaN."""
        df = df.copy()
        df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
        return df

    @staticmethod
    def _fill_blank_total_charges(df, report):
        """Fill blank TotalCharges with $0.

        DECISION: impute $0 instead of dropping the rows or using the mean.
        Every blank belongs to a customer with tenure 0: they just signed up
        and have not been billed, so their true total is $0. This keeps all
        7,043 customers. The mean would give new customers thousands of
        dollars they never paid.
        """
        blank = df["TotalCharges"].isna()
        if (df.loc[blank, "tenure"] != 0).any():
            raise DataQualityError(
                "Blank TotalCharges found for customers with tenure > 0. "
                "The $0 rule only applies to new customers.")
        report.blank_total_charges = int(blank.sum())
        df = df.copy()
        df["TotalCharges"] = df["TotalCharges"].fillna(0.0)
        return df

    @staticmethod
    def _remove_duplicates(df, report):
        """Keep the first row of each customerID.

        DECISION: keep this step even though the Kaggle file has no
        duplicates, so the cleaning stays safe if the data is refreshed.
        """
        cleaned = df.drop_duplicates(subset=CUSTOMER_ID, keep="first")
        report.duplicates_removed = len(df) - len(cleaned)
        return cleaned

    @staticmethod
    def _check_numeric_ranges(df, report):
        """Count negative tenure or charges. Reported, not changed."""
        numeric = df[["tenure", "MonthlyCharges", "TotalCharges"]]
        report.negative_values = int((numeric < 0).to_numpy().sum())
        if report.negative_values:
            logger.warning("Found %d negative numeric values.", report.negative_values)

    def _check_charges_consistency(self, df, report):
        """Count customers whose TotalCharges is far from tenure x MonthlyCharges.

        DECISION: keep these rows. They are short tenure customers whose plan
        price likely changed after their first bill, a normal real world
        pattern and not a data entry error.
        """
        expected = df["tenure"] * df["MonthlyCharges"]
        ratio = np.where(expected > 0, df["TotalCharges"] / expected.where(expected > 0), 1.0)
        flagged = (ratio < self.CONSISTENCY_LOW) | (ratio > self.CONSISTENCY_HIGH)
        report.inconsistent_charges = int(flagged.sum())

    @staticmethod
    def _standardize_categories(df, report):
        """Make category labels consistent and remove redundant values.

        DECISION: SeniorCitizen 0/1 -> "No"/"Yes", like every other yes/no column.

        DECISION: "No internet service" (six add-on columns) and "No phone
        service" (MultipleLines) -> "No". InternetService and PhoneService
        already hold that information, so the extra value would only add
        redundant columns. "No" is accurate: the customer does not have the add-on.
        """
        df = df.copy()
        recoded = {}
        if not df["SeniorCitizen"].isin(["No", "Yes"]).all():
            recoded["SeniorCitizen"] = int(df["SeniorCitizen"].notna().sum())
            df["SeniorCitizen"] = df["SeniorCitizen"].map({0: "No", 1: "Yes"})
        replacements = [(col, "No internet service") for col in INTERNET_ADDONS]
        replacements.append(("MultipleLines", "No phone service"))
        for column, value in replacements:
            matches = int((df[column] == value).sum())
            if matches:
                recoded[column] = matches
                df[column] = df[column].replace(value, "No")
        report.recoded_values = recoded
        return df

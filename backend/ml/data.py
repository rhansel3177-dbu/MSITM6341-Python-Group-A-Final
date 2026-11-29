"""Load the raw Kaggle CSV and prepare it for training.

TelcoDataLoader reads and checks the file, TelcoDataCleaner (ml/cleaning.py)
cleans it, and split_features_target() separates the inputs from the target.
"""

import pandas as pd

from domain.customer import MODEL_FIELDS
from ml.cleaning import CUSTOMER_ID, TelcoDataCleaner
from ml.config import RAW_DATA_FILE, TARGET

KAGGLE_URL = "https://www.kaggle.com/datasets/blastchar/telco-customer-churn"


class DataFileNotFoundError(FileNotFoundError):
    """The raw Kaggle CSV is not in the data/ folder."""


class TelcoDataLoader:
    """Read the raw Telco churn CSV and check it has every needed column."""

    REQUIRED_COLUMNS = [CUSTOMER_ID, *MODEL_FIELDS, TARGET]

    def __init__(self, path=RAW_DATA_FILE):
        """
        Parameters:
            path (Path): location of WA_Fn-UseC_-Telco-Customer-Churn.csv
        """
        self.path = path

    def load(self):
        """Read the CSV.

        Returns:
            DataFrame: the raw data, unchanged
        Raises:
            DataFileNotFoundError: if the file is missing
            ValueError: if a required column is missing
        """
        if not self.path.exists():
            raise DataFileNotFoundError(
                f"Raw data not found: {self.path}. Download it from {KAGGLE_URL} "
                "and place it in the data/ folder.")
        df = pd.read_csv(self.path)
        missing = [col for col in self.REQUIRED_COLUMNS if col not in df.columns]
        if missing:
            raise ValueError(f"The data file is missing columns: {', '.join(missing)}")
        return df


def load_clean_data(path=RAW_DATA_FILE):
    """Load and clean the data in one call.

    Parameters:
        path (Path): location of the raw Kaggle CSV
    Returns:
        clean_df (DataFrame): 7,043 cleaned customers, with customerID and Churn
        report (CleaningReport): what the cleaning changed
    """
    raw = TelcoDataLoader(path).load()
    return TelcoDataCleaner().clean(raw)


def split_features_target(clean_df):
    """Split the cleaned data into model inputs (X) and target (y).

    customerID is dropped (an identifier with no predictive value) and
    Churn is mapped to 1 = left, 0 = stayed.

    Parameters:
        clean_df (DataFrame): output of load_clean_data()
    Returns:
        X (DataFrame), y (Series)
    """
    X = clean_df[MODEL_FIELDS]
    y = clean_df[TARGET].map({"Yes": 1, "No": 0}).astype(int)
    return X, y

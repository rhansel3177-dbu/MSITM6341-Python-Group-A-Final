"""FeatureEngineer: the midterm engineered features, as a scikit-learn step.

DECISION: the engineered features are built INSIDE the saved pipeline, not in
Flask or React. The API sends the 19 raw fields and the pipeline does the rest,
so training and prediction can never compute them differently.
"""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from ml.config import SERVICE_COLS, TENURE_GROUPS


class FeatureEngineer(BaseEstimator, TransformerMixin):
    """Add NumServices, AvgMonthlySpend and TenureGroup.

    Same logic as engineer_features() in the midterm Task 2.1:
        NumServices: how many of the 8 phone and internet services are "Yes".
        AvgMonthlySpend: TotalCharges / tenure, or MonthlyCharges when tenure is 0.
        TenureGroup: 0-12m, 13-24m, 25-48m, 49-72m.

    The step learns nothing, so fit() only returns self.
    """

    def fit(self, X, y=None):
        """Nothing to learn. Returns self so it works inside a Pipeline."""
        return self

    def transform(self, X):
        """Return a copy of X with the three engineered columns added.

        Parameters:
            X (DataFrame): customers with the 19 model columns
        Returns:
            DataFrame: X plus NumServices, AvgMonthlySpend and TenureGroup
        """
        df = pd.DataFrame(X).copy()
        df["NumServices"] = (df[SERVICE_COLS] == "Yes").sum(axis=1)
        tenure = df["tenure"].astype(float)
        df["AvgMonthlySpend"] = (
            df["TotalCharges"].astype(float) / tenure.where(tenure > 0)
        ).where(tenure > 0, df["MonthlyCharges"].astype(float))
        # DECISION: the last bin is open ended (np.inf) instead of 72, so a
        # future customer with more than 72 months still gets a group. The
        # training data never goes above 72, so results match the midterm.
        df["TenureGroup"] = pd.cut(
            tenure, bins=[-1, 12, 24, 48, np.inf], labels=TENURE_GROUPS
        ).astype(str)
        return df

"""Load the saved pipeline once and predict churn for one customer.

Usage in Flask (load once at startup, reuse for every request):

    from domain import CustomerProfile
    from ml.predict import ChurnPredictor

    predictor = ChurnPredictor.load()
    profile = CustomerProfile.from_dict(request.json["customer"])
    result = predictor.predict(profile)          # PredictionResult
    return jsonify(result.to_dict())
"""

import json
import warnings

import joblib
import numpy as np
import pandas as pd
import sklearn

from domain.customer import CATEGORY_OPTIONS, CustomerProfile, ValidationError
from domain.prediction import Factor, PredictionResult, RiskLevel, ValueGuide
from ml.config import (CHANGEABLE_FIELDS, DISPLAY_NAMES, METADATA_FILE, MODEL_FILE,
                       MODEL_NAME, TOP_FACTORS)


class ModelNotTrainedError(FileNotFoundError):
    """Raised when the saved model files are missing."""


class FactorExplainer:
    """Find the factors that push one customer's churn risk up or down.

    DECISION: compare the customer with the AVERAGE training customer:
        contribution = coefficient x (customer value - average value)
    computed on the scaled and encoded features the model really sees.
    A plain coefficient x value would miss the dropped category: a
    Month-to-month customer has 0 in both Contract columns, so Contract
    would never appear, even though it is the top churn driver.

    The dummy columns of one raw column are added together (for example
    Contract_One year + Contract_Two year), so each factor is one readable
    line such as "Contract: Month-to-month".
    """

    def __init__(self, pipeline, feature_sources, feature_means):
        """
        Parameters:
            pipeline (Pipeline): fitted churn pipeline
            feature_sources (list[str]): raw column of each transformed feature
            feature_means (list[float]): average transformed training customer
        """
        self.transform = pipeline[:-1]
        self.coefficients = pipeline.named_steps["model"].coef_[0]
        self.sources = list(feature_sources)
        self.means = np.asarray(feature_means, dtype=float)
        if not (len(self.sources) == len(self.means) == len(self.coefficients)):
            raise ValueError("Model metadata does not match the pipeline. "
                             "Run python backend/ml/train.py again.")

    def contributions(self, row):
        """Return each raw column's total contribution for one customer.

        Parameters:
            row (DataFrame): one customer, 19 model columns
        Returns:
            dict: column -> contribution in log odds (positive raises risk)
        """
        values = np.asarray(self.transform.transform(row), dtype=float)[0]
        per_feature = self.coefficients * (values - self.means)
        totals = {}
        for source, value in zip(self.sources, per_feature):
            totals[source] = totals.get(source, 0.0) + float(value)
        return totals

    def top_factors(self, row, n=TOP_FACTORS):
        """Return the n factors with the biggest effect, largest first.

        Parameters:
            row (DataFrame): one customer, 19 model columns
            n (int): how many factors to return
        Returns:
            list[Factor]
        """
        engineered = self.transform.named_steps["features"].transform(row).iloc[0]
        ranked = sorted(self.contributions(row).items(),
                        key=lambda item: abs(item[1]), reverse=True)
        factors = []
        for column, value in ranked:
            if abs(value) < 1e-9:
                continue
            factors.append(Factor(
                feature=format_factor_label(column, engineered[column]),
                direction="raises" if value > 0 else "lowers",
                impact=abs(value),
                column=column,
            ))
            if len(factors) == n:
                break
        return factors


class ChurnPredictor:
    """Predict churn probability, risk level and top factors for one customer."""

    def __init__(self, pipeline, metadata):
        """
        Parameters:
            pipeline (Pipeline): fitted churn pipeline (from train.py)
            metadata (dict): content of churn_lr_metadata.json
        """
        self.pipeline = pipeline
        self.metadata = metadata
        self.model_name = metadata.get("model", MODEL_NAME)
        self.input_fields = metadata["input_schema"]["fields"]
        self.explainer = FactorExplainer(pipeline, metadata["feature_sources"],
                                         metadata["feature_means"])

    @classmethod
    def load(cls, model_path=MODEL_FILE, metadata_path=METADATA_FILE):
        """Load the saved pipeline and metadata.

        Raises:
            ModelNotTrainedError: if train.py has not been run yet
        Returns:
            ChurnPredictor
        """
        for path in (model_path, metadata_path):
            if not path.exists():
                raise ModelNotTrainedError(
                    f"Model file not found: {path}. "
                    "Run python backend/ml/train.py first.")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("sklearn_version") != sklearn.__version__:
            warnings.warn(
                f"Model trained with scikit-learn {metadata.get('sklearn_version')}, "
                f"running {sklearn.__version__}. Run train.py again if predictions fail.",
                stacklevel=2)
        return cls(joblib.load(model_path), metadata)

    def to_frame(self, profile):
        """Turn a CustomerProfile into the one row DataFrame the pipeline expects."""
        return pd.DataFrame([profile.to_model_dict()], columns=self.input_fields)

    def predict(self, profile, include_guide=False):
        """Predict one customer.

        Parameters:
            profile (CustomerProfile): a validated customer
            include_guide (bool): also run the what if analysis (value_guide),
                used by the retention suggestions
        Returns:
            PredictionResult with probability, risk level and top factors
        """
        row = self.to_frame(profile)
        probability = float(self.pipeline.predict_proba(row)[0, 1])
        return PredictionResult(
            probability=probability,
            risk_level=RiskLevel.from_probability(probability),
            model=self.model_name,
            top_factors=self.explainer.top_factors(row),
            value_guide=self.value_guide(profile) if include_guide else None,
        )

    def value_guide(self, profile):
        """What if analysis: churn probability for each value of each changeable field.

        DECISION: ask the model itself instead of reading its coefficients.
        Changing one field can also change engineered features (adding a
        service changes NumServices), so predicting each variant is the only
        exact answer. All variants are predicted in one batch (about 30 rows,
        a few milliseconds).

        Combinations that never happen in the data (an internet add-on
        without internet, multiple lines without phone service) are skipped.

        Parameters:
            profile (CustomerProfile): a validated customer
        Returns:
            ValueGuide
        """
        base = profile.to_model_dict()
        variants, keys = [], []
        for field in CHANGEABLE_FIELDS:
            for value in CATEGORY_OPTIONS[field]:
                candidate = {**base, field: value}
                try:
                    CustomerProfile.from_dict(candidate)
                except ValidationError:
                    continue
                variants.append(candidate)
                keys.append((field, value))

        frame = pd.DataFrame(variants, columns=self.input_fields)
        probabilities = self.pipeline.predict_proba(frame)[:, 1]
        effects = {}
        for (field, value), probability in zip(keys, probabilities, strict=True):
            effects.setdefault(field, {})[value] = round(float(probability), 4)
        current = {field: base[field] for field in effects}
        return ValueGuide(effects=effects, current=current)


def format_factor_label(column, value):
    """Build a readable factor label, for example "Tenure: 3 months".

    Parameters:
        column (str): raw or engineered column name
        value: the customer's value in that column
    Returns:
        str
    """
    name = DISPLAY_NAMES.get(column, column)
    if column == "tenure":
        months = int(value)
        return f"{name}: {months} month{'s' if months != 1 else ''}"
    if column in ("MonthlyCharges", "TotalCharges", "AvgMonthlySpend"):
        return f"{name}: ${float(value):,.2f}"
    if column == "NumServices":
        return f"{name}: {int(value)}"
    return f"{name}: {value}"

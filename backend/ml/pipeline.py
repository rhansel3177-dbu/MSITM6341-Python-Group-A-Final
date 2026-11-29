"""build_pipeline(): the one scikit-learn Pipeline we train and save.

Raw customer columns
  -> FeatureEngineer      (NumServices, AvgMonthlySpend, TenureGroup)
  -> ColumnTransformer    (one hot encoding + standard scaling)
  -> LogisticRegression   (C = 0.01, class_weight = "balanced")

This reproduces the midterm preprocessing exactly (28 features), but as one
object, so the saved file holds the encoder, the scaler and the model.
"""

from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.config import CATEGORY_COLS, CATEGORY_LEVELS, LR_C, RANDOM_STATE, SCALED_COLS
from ml.features import FeatureEngineer


def build_preprocessor():
    """Create the encoding and scaling step.

    DECISION: drop="first" removes the first category of each column, the
    same as the midterm get_dummies(drop_first=True). For Yes/No columns that
    leaves one 0/1 column (Yes = 1), the same as the midterm encode_binary.
    The category order is fixed from config, so the dropped category is
    always the same one (for example Contract drops "Month-to-month").

    DECISION: only the continuous columns are scaled. The 0/1 columns stay
    as they are, like the midterm.

    Returns:
        ColumnTransformer (unfitted)
    """
    encoder = OneHotEncoder(
        categories=[CATEGORY_LEVELS[col] for col in CATEGORY_COLS],
        drop="first",
        sparse_output=False,
        handle_unknown="error",
    )
    return ColumnTransformer(
        transformers=[
            ("scale", StandardScaler(), SCALED_COLS),
            ("onehot", encoder, CATEGORY_COLS),
        ],
        remainder="drop",
    )


def build_model(C=LR_C):
    """Create the tuned midterm Logistic Regression.

    DECISION: class_weight="balanced" because only 26.5% of customers churn.

    Parameters:
        C (float): inverse regularization strength (midterm best: 0.01)
    Returns:
        LogisticRegression (unfitted)
    """
    return LogisticRegression(C=C, class_weight="balanced", max_iter=1000,
                              random_state=RANDOM_STATE)


def build_pipeline(C=LR_C):
    """Create the full, unfitted churn pipeline.

    Parameters:
        C (float): inverse regularization strength
    Returns:
        Pipeline with steps "features", "preprocess" and "model"
    """
    return Pipeline([
        ("features", FeatureEngineer()),
        ("preprocess", build_preprocessor()),
        ("model", build_model(C)),
    ])


def feature_sources(pipeline):
    """Map every model input column back to the raw column it came from.

    Example: "onehot__Contract_Two year" comes from "Contract".

    Parameters:
        pipeline (Pipeline): a fitted churn pipeline
    Returns:
        names (list[str]): the 28 transformed feature names
        sources (list[str]): the source column for each name
    """
    preprocess = pipeline.named_steps["preprocess"]
    names, sources = [], []
    for name, transformer, columns in preprocess.transformers_:
        if name == "remainder":
            continue
        for column, out_name in _output_columns(transformer, columns):
            names.append(f"{name}__{out_name}")
            sources.append(column)
    return names, sources


def _output_columns(transformer, columns):
    """Yield (source column, output name) pairs for one fitted transformer."""
    if isinstance(transformer, OneHotEncoder):
        for column, levels, drop_index in zip(columns, transformer.categories_,
                                              transformer.drop_idx_):
            for index, level in enumerate(levels):
                if drop_index is not None and index == drop_index:
                    continue
                yield column, f"{column}_{level}"
    else:
        for column in columns:
            yield column, column

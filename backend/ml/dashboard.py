"""Numbers for the Dashboard screen (GET /api/dashboard).

The Dashboard mixes two kinds of numbers, and both are saved by train.py in
churn_lr_metadata.json:
- dataset numbers (total customers, churn rate, churn by contract), made by
  build_dataset_summary() while training
- model numbers (test metrics, risk level counts), already in the metadata

So the API only needs the model files to start. It never reads the CSV.
"""

from ml.config import MODEL_DISPLAY_NAME, TARGET
from ml.predict import ModelNotTrainedError

# DECISION: fixed order, so the bar chart always reads short to long contract.
CONTRACT_ORDER = ["Month-to-month", "One year", "Two year"]
RATE_DECIMALS = 4


def build_dataset_summary(clean_df):
    """Count customers and churn in the cleaned data (called by train.py).

    Parameters:
        clean_df (DataFrame): cleaned customers with Contract and Churn columns
    Returns:
        dict: total_customers, churned, churn_rate, churn_by_contract
    """
    left = clean_df[TARGET] == "Yes"
    contract_rates = left.groupby(clean_df["Contract"]).mean()
    return {
        "total_customers": int(len(clean_df)),
        "churned": int(left.sum()),
        "churn_rate": round(float(left.mean()), RATE_DECIMALS),
        "churn_by_contract": [
            {"contract": contract,
             "rate": round(float(contract_rates[contract]), RATE_DECIMALS)}
            for contract in CONTRACT_ORDER if contract in contract_rates.index
        ],
    }


def build_dashboard_summary(metadata):
    """Build the dictionary the Dashboard screen shows.

    Parameters:
        metadata (dict): content of churn_lr_metadata.json
    Returns:
        dict: JSON serializable summary (see the README for the shape)
    Raises:
        ModelNotTrainedError: if the metadata comes from an older train.py
    """
    if "dataset_summary" not in metadata:
        raise ModelNotTrainedError(
            "The model metadata has no dataset summary. "
            "Run python backend/ml/train.py again.")
    metrics = metadata["test_metrics"]
    matrix = metadata["confusion_matrix"]
    return {
        **metadata["dataset_summary"],
        "model": {
            "name": metadata.get("model_display_name", MODEL_DISPLAY_NAME),
            "accuracy": metrics["Accuracy"],
            "recall": metrics["Recall"],
            "churners_caught": matrix["true_positive"],
            "churners_total": matrix["true_positive"] + matrix["false_negative"],
            "test_size": metadata["n_test"],
        },
        "risk_counts": dict(metadata["test_risk_counts"]),
        "risk_cutoffs": dict(metadata["risk_cutoffs"]),
    }

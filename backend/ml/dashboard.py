"""Numbers for the Dashboard screen (GET /api/dashboard).

Two sources feed the Dashboard:
- the cleaned Kaggle data: total customers, churn rate, churn by contract
- the metadata saved by train.py: test set metrics and risk level counts

The summary is built once when the app starts, not on every request.
"""

from ml.config import MODEL_DISPLAY_NAME, TARGET

# DECISION: fixed order, so the bar chart always reads short to long contract.
CONTRACT_ORDER = ["Month-to-month", "One year", "Two year"]
RATE_DECIMALS = 4


def build_dashboard_summary(clean_df, metadata):
    """Build the dictionary the Dashboard screen shows.

    Parameters:
        clean_df (DataFrame): cleaned customers with Contract and Churn columns
        metadata (dict): content of churn_lr_metadata.json
    Returns:
        dict: JSON serializable summary (see the README for the shape)
    """
    left = clean_df[TARGET] == "Yes"
    matrix = metadata["confusion_matrix"]
    metrics = metadata["test_metrics"]

    contract_rates = left.groupby(clean_df["Contract"]).mean()
    churn_by_contract = [
        {"contract": contract, "rate": round(float(contract_rates[contract]), RATE_DECIMALS)}
        for contract in CONTRACT_ORDER if contract in contract_rates.index
    ]

    return {
        "total_customers": int(len(clean_df)),
        "churned": int(left.sum()),
        "churn_rate": round(float(left.mean()), RATE_DECIMALS),
        "churn_by_contract": churn_by_contract,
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

"""CustomerProfile: one customer, validated and normalized for the model.

The profile uses the cleaned, human readable format of the midterm Task 2.1
(for example Contract = "Two year", SeniorCitizen = "Yes"). from_dict() is
the single entry point: it checks every field and returns a profile that the
saved pipeline can use directly, or raises ValidationError with a clear
message that Flask can return as a 400 error.
"""

from dataclasses import asdict, dataclass

# Allowed values for each category column, exactly as in the training data.
CATEGORY_OPTIONS = {
    "gender": ["Female", "Male"],
    "SeniorCitizen": ["No", "Yes"],
    "Partner": ["No", "Yes"],
    "Dependents": ["No", "Yes"],
    "PhoneService": ["No", "Yes"],
    "MultipleLines": ["No", "Yes"],
    "InternetService": ["DSL", "Fiber optic", "No"],
    "OnlineSecurity": ["No", "Yes"],
    "OnlineBackup": ["No", "Yes"],
    "DeviceProtection": ["No", "Yes"],
    "TechSupport": ["No", "Yes"],
    "StreamingTV": ["No", "Yes"],
    "StreamingMovies": ["No", "Yes"],
    "Contract": ["Month-to-month", "One year", "Two year"],
    "PaperlessBilling": ["No", "Yes"],
    "PaymentMethod": [
        "Bank transfer (automatic)",
        "Credit card (automatic)",
        "Electronic check",
        "Mailed check",
    ],
}
NUMERIC_FIELDS = ["tenure", "MonthlyCharges", "TotalCharges"]
INTERNET_ADDONS = ["OnlineSecurity", "OnlineBackup", "DeviceProtection",
                   "TechSupport", "StreamingTV", "StreamingMovies"]

# The 19 model inputs, in the column order of the raw Kaggle file.
MODEL_FIELDS = [
    "gender", "SeniorCitizen", "Partner", "Dependents", "tenure",
    "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity",
    "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV",
    "StreamingMovies", "Contract", "PaperlessBilling", "PaymentMethod",
    "MonthlyCharges", "TotalCharges",
]

# Same recoding as the midterm cleaning step (standardize_categories).
_REDUNDANT_VALUES = {"no internet service": "No", "no phone service": "No"}
_SENIOR_NUMBERS = {0: "No", 1: "Yes", "0": "No", "1": "Yes"}


class ValidationError(ValueError):
    """Raised when customer input is missing or invalid.

    Attributes:
        errors (list[str]): one readable message per problem found
    """

    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__(" ".join(self.errors))


@dataclass(frozen=True)
class CustomerProfile:
    """One customer in the cleaned midterm format (19 model fields)."""

    gender: str
    SeniorCitizen: str
    Partner: str
    Dependents: str
    tenure: int
    PhoneService: str
    MultipleLines: str
    InternetService: str
    OnlineSecurity: str
    OnlineBackup: str
    DeviceProtection: str
    TechSupport: str
    StreamingTV: str
    StreamingMovies: str
    Contract: str
    PaperlessBilling: str
    PaymentMethod: str
    MonthlyCharges: float
    TotalCharges: float
    customer_id: str = ""

    @classmethod
    def from_dict(cls, data):
        """Validate raw JSON data and build a CustomerProfile.

        Accepted conveniences, so the form and the API stay forgiving:
        SeniorCitizen as 0/1, "No internet service" / "No phone service"
        (mapped to "No" like the midterm cleaning), any letter case for
        categories, and numbers sent as text such as "89.50".
        A blank TotalCharges is treated as $0 when tenure is 0, the same
        rule the midterm used for its 11 new customers.

        Parameters:
            data (dict): raw customer fields, for example request.json["customer"]
        Returns:
            CustomerProfile
        Raises:
            ValidationError: if any field is missing or invalid
        """
        if not isinstance(data, dict):
            raise ValidationError(["Customer must be a JSON object."])

        errors = []
        values = {}

        for field, options in CATEGORY_OPTIONS.items():
            values[field] = _parse_category(field, data.get(field), options, errors)

        values["tenure"] = _parse_number("tenure", data.get("tenure"), errors,
                                         integer=True)
        values["MonthlyCharges"] = _parse_number(
            "MonthlyCharges", data.get("MonthlyCharges"), errors)

        total = data.get("TotalCharges")
        if _is_blank(total) and values["tenure"] == 0:
            values["TotalCharges"] = 0.0
        else:
            values["TotalCharges"] = _parse_number("TotalCharges", total, errors)

        _check_consistency(values, errors)
        if errors:
            raise ValidationError(errors)

        customer_id = data.get("customerID", data.get("customer_id", ""))
        return cls(customer_id=str(customer_id or "").strip(), **values)

    def to_model_dict(self):
        """Return the 19 model fields as a dict (no customer_id).

        Returns:
            dict: column name -> value, ready for a one row DataFrame
        """
        row = asdict(self)
        return {field: row[field] for field in MODEL_FIELDS}

    def to_dict(self):
        """Return every field, including customerID, for JSON responses."""
        row = self.to_model_dict()
        row["customerID"] = self.customer_id
        return row


def _is_blank(value):
    """True for None or a string with only spaces."""
    return value is None or (isinstance(value, str) and value.strip() == "")


def _parse_category(field, value, options, errors):
    """Match a category value to its allowed option, or record an error."""
    if field == "SeniorCitizen" and not isinstance(value, bool) and value in _SENIOR_NUMBERS:
        return _SENIOR_NUMBERS[value]
    if _is_blank(value):
        errors.append(f"{field} is required.")
        return None
    if not isinstance(value, str):
        errors.append(f"{field} must be one of: {', '.join(options)}.")
        return None

    text = value.strip()
    text = _REDUNDANT_VALUES.get(text.lower(), text)
    for option in options:
        if option.lower() == text.lower():
            return option
    errors.append(f"{field} '{value}' is not valid. Use one of: {', '.join(options)}.")
    return None


def _parse_number(field, value, errors, integer=False):
    """Parse a non negative number (int for tenure), or record an error."""
    if _is_blank(value):
        errors.append(f"{field} is required.")
        return None
    if isinstance(value, bool):
        errors.append(f"{field} must be a number.")
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        errors.append(f"{field} must be a number, not '{value}'.")
        return None
    if number != number or number in (float("inf"), float("-inf")):
        errors.append(f"{field} must be a finite number.")
        return None
    if number < 0:
        errors.append(f"{field} cannot be negative.")
        return None
    if integer:
        if not number.is_integer():
            errors.append(f"{field} must be a whole number of months.")
            return None
        return int(number)
    return number


def _check_consistency(values, errors):
    """Reject combinations that never appear in the training data."""
    if values.get("InternetService") == "No":
        has_addon = [col for col in INTERNET_ADDONS if values.get(col) == "Yes"]
        if has_addon:
            errors.append("InternetService is No, so these must be No: "
                          f"{', '.join(has_addon)}.")
    if values.get("PhoneService") == "No" and values.get("MultipleLines") == "Yes":
        errors.append("PhoneService is No, so MultipleLines must be No.")

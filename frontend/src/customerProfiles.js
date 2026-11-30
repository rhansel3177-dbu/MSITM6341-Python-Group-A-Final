// Internet-dependent services used to enforce valid customer profiles.
export const internetAddons = [
    "OnlineSecurity", "OnlineBackup", "DeviceProtection",
    "TechSupport", "StreamingTV", "StreamingMovies"
]

// Sample customer profile for demonstrating a high-risk prediction.
export const highRiskExample = {
    customerID: "4821-KLMZQ",
    gender: "Female",
    SeniorCitizen: "No",
    Partner: "No",
    Dependents: "No",
    tenure: 3,
    PhoneService: "Yes",
    MultipleLines: "No",
    InternetService: "Fiber optic",
    OnlineSecurity: "No",
    OnlineBackup: "No",
    DeviceProtection: "No",
    TechSupport: "No",
    StreamingTV: "No",
    StreamingMovies: "No",
    Contract: "Month-to-month",
    PaperlessBilling: "Yes",
    PaymentMethod: "Electronic check",
    MonthlyCharges: 89.50,
    TotalCharges: 268.50
}

// Sample customer profile for demonstrating a low-risk prediction.
export const lowRiskExample = {
    ...highRiskExample,
    customerID: "7392-LOWRK",
    Partner: "Yes",
    Dependents: "Yes",
    tenure: 60,
    InternetService: "DSL",
    OnlineSecurity: "Yes",
    OnlineBackup: "Yes",
    DeviceProtection: "Yes",
    TechSupport: "Yes",
    StreamingTV: "Yes",
    StreamingMovies: "Yes",
    Contract: "Two year",
    PaperlessBilling: "No",
    PaymentMethod: "Bank transfer (automatic)",
    MonthlyCharges: 75,
    TotalCharges: 4500
}

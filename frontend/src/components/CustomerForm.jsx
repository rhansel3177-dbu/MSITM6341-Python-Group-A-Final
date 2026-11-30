import { highRiskExample, lowRiskExample, internetAddons } from "../customerProfiles.js"

const yesNo = ["No", "Yes"]

// Defines customer, service, and account fields for dynamic form rendering.
const sections = [
    {
        title: "1. CUSTOMER",
        fields: [
            ["customerID", "Customer ID", "text"],
            ["gender", "Gender", ["Female", "Male"]],
            ["SeniorCitizen", "Senior citizen", yesNo],
            ["Partner", "Partner", yesNo],
            ["Dependents", "Dependents", yesNo]
        ]
    },
    {
        title: "2. SERVICES",
        note: "Internet add-ons require internet service. Multiple lines require phone service.",
        fields: [
            ["PhoneService", "Phone service", yesNo],
            ["MultipleLines", "Multiple lines", yesNo],
            ["InternetService", "Internet service", ["DSL", "Fiber optic", "No"]],
            ["OnlineSecurity", "Online security", yesNo],
            ["OnlineBackup", "Online backup", yesNo],
            ["DeviceProtection", "Device protection", yesNo],
            ["TechSupport", "Tech support", yesNo],
            ["StreamingTV", "Streaming TV", yesNo],
            ["StreamingMovies", "Streaming movies", yesNo]
        ]
    },
    {
        title: "3. ACCOUNT",
        fields: [
            ["tenure", "Tenure (months)", "number"],
            ["Contract", "Contract", ["Month-to-month", "One year", "Two year"]],
            ["PaperlessBilling", "Paperless billing", yesNo],
            ["PaymentMethod", "Payment method", [
                "Bank transfer (automatic)",
                "Credit card (automatic)",
                "Electronic check",
                "Mailed check"
            ]],
            ["MonthlyCharges", "Monthly charges ($)", "number"],
            ["TotalCharges", "Total charges ($)", "number"]
        ]
    }
]

/**
 * Renders the customer profile form and prediction controls.
 * @param {object} props Customer data, callbacks, and request states.
 */
export default function CustomerForm({
    customer, onChange, onPredict, onSuggest,
    predicting, suggesting, prediction
}) {
    const busy = predicting || suggesting

    /**
     * Updates a customer field and clears incompatible service selections.
     * @param {string} name Customer field to update.
     * @param {string|number} value New field value.
     */
    function updateField(name, value) {
        const next = { ...customer, [name]: value }

        if (name === "InternetService" && value === "No") {
            internetAddons.forEach(field => {
                next[field] = "No"
            })
        }

        if (name === "PhoneService" && value === "No") {
            next.MultipleLines = "No"
        }

        onChange(next)
    }

    return (
        <form className="panel customer-form" onSubmit={event => {
            event.preventDefault()
            onPredict()
        }}>
            <div className="panel-heading">
                <h2>Customer profile</h2>
                <div className="example-buttons">
                    <button type="button" className="btn secondary"
                        disabled={busy}
                        onClick={() => onChange({ ...highRiskExample })}>
                        Load high risk example
                    </button>
                    <button type="button" className="btn secondary"
                        disabled={busy}
                        onClick={() => onChange({ ...lowRiskExample })}>
                        Load low risk example
                    </button>
                </div>
            </div>

            {sections.map(section => (
                <section className="form-section" key={section.title}>
                    <h3>{section.title}</h3>
                    {section.note && <p className="muted">{section.note}</p>}
                    <div className="form-grid">
                        {section.fields.map(([name, label, type]) => {
                            const disabled = busy ||
                                (internetAddons.includes(name) && customer.InternetService === "No") ||
                                (name === "MultipleLines" && customer.PhoneService === "No")

                            return (
                                <label className="field" key={name}>
                                    <span>{label}</span>
                                    {Array.isArray(type) ? (
                                        <select value={customer[name]}
                                            disabled={disabled}
                                            onChange={e => updateField(name, e.target.value)}>
                                            {type.map(option => (
                                                <option key={option}>{option}</option>
                                            ))}
                                        </select>
                                    ) : (
                                        <input type={type}
                                            value={customer[name]}
                                            disabled={disabled}
                                            min={type === "number" ? 0 : undefined}
                                            step={name === "tenure" ? 1 : "0.01"}
                                            required={name !== "customerID" &&
                                                !(name === "TotalCharges" && Number(customer.tenure) === 0)}
                                            onChange={e => updateField(name, e.target.value)}
                                        />
                                    )}
                                </label>
                            )
                        })}
                    </div>
                </section>
            ))}

            <div className="form-actions">
                <button type="submit" className="btn primary" disabled={busy}>
                    {predicting ? "Predicting..." : "Predict churn risk"}
                </button>
                <button type="button" className="btn purple-outline"
                    disabled={busy || !prediction}
                    onClick={onSuggest}>
                    {suggesting ? "Generating..." : "Generate retention suggestions"}
                </button>
            </div>
        </form>
    )
}

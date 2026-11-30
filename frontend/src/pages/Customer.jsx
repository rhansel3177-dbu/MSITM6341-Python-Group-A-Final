import { useState } from "react"
import CustomerForm from "../components/CustomerForm.jsx"
import RiskGauge from "../components/RiskGauge.jsx"
import RiskFactorsChart from "../components/RiskFactorsChart.jsx"
import RetentionSuggestions from "../components/RetentionSuggestions.jsx"
import { highRiskExample } from "../customerProfiles.js"
import { predictChurn, generateSuggestions } from "../api.js"

export default function Customer() {
    const [customer, setCustomer] = useState({ ...highRiskExample })
    const [prediction, setPrediction] = useState(null)
    const [suggestions, setSuggestions] = useState(null)
    const [predicting, setPredicting] = useState(false)
    const [suggesting, setSuggesting] = useState(false)
    const [error, setError] = useState("")

    function handleChange(nextCustomer) {
        setCustomer(nextCustomer)
        setPrediction(null)
        setSuggestions(null)
        setError("")
    }

    async function handlePredict() {
        if (predicting || suggesting) return

        setPredicting(true)
        setError("")
        setPrediction(null)
        setSuggestions(null)

        try {
            const result = await predictChurn(customer)
            setPrediction(result)
        } catch (err) {
            setError(err.message || "Prediction failed. Please try again.")
        } finally {
            setPredicting(false)
        }
    }

    async function handleSuggestions() {
        if (!prediction || predicting || suggesting) return

        setSuggesting(true)
        setSuggestions(null)
        setError("")

        try {
            const result = await generateSuggestions(customer)
            setSuggestions(result)
        } catch (err) {
            setError(err.message || "Unable to generate suggestions.")
        } finally {
            setSuggesting(false)
        }
    }

    return (
        <main className="page-container">
            <div className="page-heading">
                <h1>Customer</h1>
                <p>Enter a customer profile. Check the churn risk, then ask the AI for retention ideas.</p>
            </div>

            {error && (
                <div className="error-banner" role="alert">
                    {error}
                </div>
            )}

            <div className="customer-layout">
                <div className="customer-left">
                    <CustomerForm
                        customer={customer}
                        onChange={handleChange}
                        onPredict={handlePredict}
                        onSuggest={handleSuggestions}
                        predicting={predicting}
                        suggesting={suggesting}
                        prediction={prediction}
                    />

                    {prediction && (
                        <RiskFactorsChart factors={prediction.top_factors} />
                    )}
                </div>

                <div className="customer-right">
                    <RiskGauge prediction={prediction} />

                    <RetentionSuggestions key={suggestions ? "ready" : "empty"}
                        result={suggestions}
                        loading={suggesting}
                        prediction={prediction}
                        customerID={customer.customerID}
                        onRegenerate={handleSuggestions}
                    />
                </div>
            </div>
        </main>
    )
}

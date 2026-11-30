export default function RiskGauge({ prediction }) {
    const probability = prediction ? prediction.probability * 100 : 0
    const level = prediction?.risk_level || ""
    const colors = { Low: "#16a34a", Medium: "#f59e0b", High: "#dc2626" }
    const messages = {
        Low: "Customer is likely to stay. Continue monitoring.",
        Medium: "Keep an eye on this customer. A small offer may help.",
        High: "Customer may leave soon. Generate retention suggestions."
    }

    return (
        <section className="panel">
            <div className="panel-heading">
                <h2>Churn risk</h2>
                <span className="tag">Logistic Regression</span>
            </div>

            {!prediction ? (
                <div className="empty-state">
                    Click "Predict churn risk" to see the result.
                </div>
            ) : (
                <div className="risk-content">
                    <svg className="risk-gauge" viewBox="0 0 220 125">
                        <path d="M 20 110 A 90 90 0 0 1 200 110"
                            fill="none" stroke="#e5e7eb" strokeWidth="16"
                            strokeLinecap="round" />
                        <path d="M 20 110 A 90 90 0 0 1 200 110"
                            fill="none" stroke={colors[level]} strokeWidth="16"
                            strokeLinecap="round" pathLength="100"
                            strokeDasharray={`${probability} 100`} />
                        <text x="110" y="103" textAnchor="middle"
                            fontSize="36" fontWeight="700" fill="#111827">
                            {probability.toFixed(1)}%
                        </text>
                    </svg>
                    <p className="muted">churn probability</p>
                    <span className={`risk-badge ${level.toLowerCase()}`}>
                        {level} risk
                    </span>
                    <div className="risk-scale">
                        <div className="risk-pointer" style={{ left: `${probability}%` }} />
                    </div>
                    <div className="risk-labels">
                        <span>0%</span><span>40%</span><span>70%</span><span>100%</span>
                    </div>
                    <p>{messages[level]}</p>
                </div>
            )}
        </section>
    )
}

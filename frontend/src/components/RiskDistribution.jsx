/**
 * Displays the distribution of predicted risk levels in the test set.
 * @param {object} props Component properties.
 * @param {object} props.data Model results, risk counts, and risk cutoffs.
 */
export default function RiskDistribution({ data }) {
    return (
        <section className="panel">
            <h2>Customers by risk level</h2>
            <p className="muted">
                {data.modelName} on the test set ({data.testCustomers.toLocaleString()} customers).
            </p>

            <div className="risk-distribution">
                {data.risks.map(risk => {
                    const percent = data.testCustomers > 0
                        ? risk.count / data.testCustomers * 100
                        : 0

                    return (
                        <div className="distribution-item" key={risk.name}>
                            <div className="distribution-label">
                                <span>{risk.name} risk</span>
                                <strong>{risk.count.toLocaleString()}</strong>
                            </div>
                            <div className="distribution-track">
                                <div style={{
                                    width: `${percent}%`,
                                    background: risk.color
                                }} />
                            </div>
                            <small>
                                {percent.toFixed(1)}% of test customers
                            </small>
                        </div>
                    )
                })}
            </div>

            <p className="muted risk-note">
                Risk rules: Low below {data.mediumCutoff}%,
                Medium {data.mediumCutoff}% to {data.highCutoff}%,
                High above {data.highCutoff}%.
            </p>
        </section>
    )
}

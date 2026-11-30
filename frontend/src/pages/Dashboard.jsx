import {
    BarChart, Bar, XAxis, YAxis, CartesianGrid,
    Tooltip, Cell, LabelList, ResponsiveContainer
} from "recharts"
import KPICard from "../components/KPICard.jsx"
import { dashboardData as data } from "../dashboardData.js"

export default function Dashboard({ onCheckCustomer }) {
    const contractColors = ["#dc2626", "#f59e0b", "#16a34a"]

    return (
        <main className="page-container">
            <div className="dashboard-heading">
                <div className="page-heading">
                    <h1>Customer churn overview</h1>
                    <p>Data source: Kaggle Telco Customer Churn dataset</p>
                </div>

                <button className="btn primary" onClick={onCheckCustomer}>
                    Check a customer
                </button>
            </div>

            <div className="kpi-container">
                <KPICard
                    title="Total customers"
                    value={data.totalCustomers.toLocaleString()}
                    description="Rows in the dataset"
                />
                <KPICard
                    title="Churn rate"
                    value={`${data.churnRate}%`}
                    description={`${data.churnedCustomers.toLocaleString()} customers left`}
                    variant="danger"
                />
                <KPICard
                    title="Model recall"
                    value={`${data.recall}%`}
                    description={`Churners caught (${data.truePositive} of ${data.actualChurners}). Logistic Regression, test set.`}
                    variant="success"
                />
                <KPICard
                    title="Model accuracy"
                    value={`${data.accuracy}%`}
                    description={`Logistic Regression, test set of ${data.testCustomers.toLocaleString()} customers.`}
                />
            </div>

            <div className="dashboard-charts">
                <section className="panel">
                    <h2>Churn rate by contract type</h2>
                    <p className="muted">Observed churn rate in the dataset</p>

                    <div className="dashboard-chart">
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={data.contracts}
                                margin={{ top: 30, right: 15, left: 0, bottom: 10 }}>
                                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                                <YAxis domain={[0, 50]} tickFormatter={v => `${v}%`} />
                                <Tooltip formatter={v => [`${v}%`, "Churn rate"]} />
                                <Bar dataKey="rate" radius={[5, 5, 0, 0]} maxBarSize={85}>
                                    {data.contracts.map((item, index) => (
                                        <Cell key={item.name} fill={contractColors[index]} />
                                    ))}
                                    <LabelList dataKey="rate" position="top"
                                        formatter={v => `${v}%`} />
                                </Bar>
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </section>

                <section className="panel">
                    <h2>Customers by risk level</h2>
                    <p className="muted">
                        Logistic Regression on the test set ({data.testCustomers.toLocaleString()} customers).
                    </p>

                    <div className="risk-distribution">
                        {data.risks.map(risk => (
                            <div className="distribution-item" key={risk.name}>
                                <div className="distribution-label">
                                    <span>{risk.name} risk</span>
                                    <strong>{risk.count.toLocaleString()}</strong>
                                </div>
                                <div className="distribution-track">
                                    <div style={{
                                        width: `${risk.count / data.testCustomers * 100}%`,
                                        background: risk.color
                                    }} />
                                </div>
                                <small>
                                    {(risk.count / data.testCustomers * 100).toFixed(1)}% of test customers
                                </small>
                            </div>
                        ))}
                    </div>

                    <p className="muted risk-note">
                        Risk rules: Low below 40%, Medium 40% to 70%, High above 70%.
                    </p>
                </section>
            </div>

            <p className="dashboard-footer">
                Dashboard preview using verified dataset and model results.
            </p>
        </main>
    )
}

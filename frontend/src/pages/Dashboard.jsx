import { useEffect, useState } from "react"
import {
    BarChart, Bar, XAxis, YAxis, CartesianGrid,
    Tooltip, Cell, LabelList, ResponsiveContainer
} from "recharts"
import KPICard from "../components/KPICard.jsx"
import { getDashboard } from "../api.js"
import { transformDashboardData } from "../dashboardData.js"

const contractColors = {
    "Month-to-month": "#dc2626",
    "One year": "#f59e0b",
    "Two year": "#16a34a"
}

export default function Dashboard({ onCheckCustomer }) {
    const [data, setData] = useState(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState("")
    const [retryCount, setRetryCount] = useState(0)

    useEffect(() => {
        const controller = new AbortController()

        async function loadDashboard() {
            setLoading(true)
            setError("")
            setData(null)

            try {
                const response = await getDashboard(controller.signal)

                if (!controller.signal.aborted) {
                    setData(transformDashboardData(response))
                }
            } catch (err) {
                if (!controller.signal.aborted) {
                    setError(err.message || "Unable to load dashboard data.")
                }
            } finally {
                if (!controller.signal.aborted) {
                    setLoading(false)
                }
            }
        }

        loadDashboard()

        return () => controller.abort()
    }, [retryCount])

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

            {loading && (
                <section className="panel dashboard-status" role="status">
                    <div className="dashboard-spinner" />
                    <h2>Loading dashboard...</h2>
                    <p className="muted">
                        Retrieving dataset statistics and model results.
                    </p>
                </section>
            )}

            {!loading && error && (
                <section className="panel dashboard-status" role="alert">
                    <h2>Unable to load dashboard</h2>
                    <p className="muted">
                        Please make sure the backend server is running.
                    </p>
                    <p className="dashboard-error-detail">{error}</p>
                    <button
                        className="btn primary"
                        onClick={() => setRetryCount(count => count + 1)}
                    >
                        Retry
                    </button>
                </section>
            )}

            {!loading && !error && data && (
                <>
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
                            description={`Churners caught (${data.truePositive} of ${data.actualChurners}). ${data.modelName}, test set.`}
                            variant="success"
                        />
                        <KPICard
                            title="Model accuracy"
                            value={`${data.accuracy}%`}
                            description={`${data.modelName}, test set of ${data.testCustomers.toLocaleString()} customers.`}
                        />
                    </div>

                    <div className="dashboard-charts">
                        <section className="panel">
                            <h2>Churn rate by contract type</h2>
                            <p className="muted">
                                Observed churn rate in the dataset
                            </p>

                            <div className="dashboard-chart">
                                <ResponsiveContainer width="100%" height="100%">
                                    <BarChart
                                        data={data.contracts}
                                        margin={{ top: 30, right: 15, left: 0, bottom: 10 }}
                                    >
                                        <CartesianGrid
                                            strokeDasharray="3 3"
                                            vertical={false}
                                        />
                                        <XAxis
                                            dataKey="name"
                                            tick={{ fontSize: 12 }}
                                        />
                                        <YAxis
                                            domain={[0, 100]}
                                            tickFormatter={v => `${v}%`}
                                        />
                                        <Tooltip
                                            formatter={v => [`${v}%`, "Churn rate"]}
                                        />
                                        <Bar
                                            dataKey="rate"
                                            radius={[5, 5, 0, 0]}
                                            maxBarSize={85}
                                        >
                                            {data.contracts.map(item => (
                                                <Cell
                                                    key={item.name}
                                                    fill={contractColors[item.name] || "#2563eb"}
                                                />
                                            ))}
                                            <LabelList
                                                dataKey="rate"
                                                position="top"
                                                formatter={v => `${v}%`}
                                            />
                                        </Bar>
                                    </BarChart>
                                </ResponsiveContainer>
                            </div>
                        </section>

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
                    </div>

                    <p className="dashboard-footer">
                        <span className="dashboard-live-dot" />
                        Connected to backend API. Dataset and model results loaded successfully.
                    </p>
                </>
            )}
        </main>
    )
}

import { useEffect, useState } from "react"
import ContractChurnChart from "../components/ContractChurnChart.jsx"
import RiskDistribution from "../components/RiskDistribution.jsx"
import KPICard from "../components/KPICard.jsx"
import { getDashboard } from "../api.js"
import { transformDashboardData } from "../dashboardData.js"

/**
 * Displays live dataset statistics, model metrics, and churn risk charts.
 * @param {object} props Navigation callback for the customer page.
 */
export default function Dashboard({ onCheckCustomer }) {
    const [data, setData] = useState(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState("")
    const [retryCount, setRetryCount] = useState(0)

    // Load dashboard data on mount or retry, and cancel stale requests.
    useEffect(() => {
        const controller = new AbortController()

        /**
         * Fetches and transforms dashboard data while managing request states.
         */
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
                        <ContractChurnChart contracts={data.contracts} />

                        <RiskDistribution data={data} />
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

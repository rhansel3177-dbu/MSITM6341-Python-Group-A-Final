import KPICard from '../components/KPICard.jsx'

function Dashboard() {
    return (
        <div className="page-container">
            <h1>Telco Customer Churn Dashboard</h1>
            <p>Customer Churn Analysis and Business Insights</p>

            <div className="kpi-container">
                <KPICard title="Total Customers" value="7,043" variant="default" />
                <KPICard title="Churned Customers" value="1,869" variant="danger" />
                <KPICard title="Retained Customers" value="5,174" variant="success" />
                <KPICard title="Churn Rate" value="26.5%" variant="warning" />
            </div>
        </div>
    )
}

export default Dashboard
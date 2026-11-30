
function KPICard({ title, value, variant = "default" }) {
    return (
        <div className={`kpi-card ${variant}`}>
            <p>{title}</p>
            <h2>{value}</h2>
        </div>
    )
}

export default KPICard

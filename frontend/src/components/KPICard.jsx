export default function KPICard({
    title, value, description, variant = "default"
}) {
    return (
        <article className={`kpi-card ${variant}`}>
            <p className="kpi-title">{title}</p>
            <h2>{value}</h2>
            <p className="kpi-description">{description}</p>
        </article>
    )
}

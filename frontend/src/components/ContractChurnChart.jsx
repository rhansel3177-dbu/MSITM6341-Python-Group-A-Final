import {
    BarChart, Bar, XAxis, YAxis, CartesianGrid,
    Tooltip, Cell, LabelList, ResponsiveContainer
} from "recharts"

const contractColors = {
    "Month-to-month": "#dc2626",
    "One year": "#f59e0b",
    "Two year": "#16a34a"
}

/**
 * Displays observed customer churn rates by contract type.
 * @param {object} props Component properties.
 * @param {Array<object>} props.contracts Contract names and churn rates.
 */
export default function ContractChurnChart({ contracts }) {
    return (
        <section className="panel">
            <h2>Churn rate by contract type</h2>
            <p className="muted">
                Observed churn rate in the dataset
            </p>

            <div className="dashboard-chart">
                <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                        data={contracts}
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
                            {contracts.map(item => (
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
    )
}

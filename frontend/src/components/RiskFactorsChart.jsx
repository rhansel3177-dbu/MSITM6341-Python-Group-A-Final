import {
    BarChart, Bar, XAxis, YAxis, Cell,
    ReferenceLine, Tooltip, ResponsiveContainer
} from "recharts"

/**
 * Visualizes the model factors that raise or lower predicted churn risk.
 * @param {object} props Model factors and their directional impact scores.
 */
export default function RiskFactorsChart({ factors = [] }) {
    if (!factors.length) return null

    // Use negative values for protective factors and positive values
    // for factors that increase the predicted churn risk.
    const data = factors.map(factor => ({
        name: factor.feature,
        impact: factor.direction === "lowers"
            ? -Math.abs(factor.impact)
            : Math.abs(factor.impact)
    }))

    // Calculate a symmetric chart range so both directions share a zero axis.
    const maxImpact = Math.max(
        ...data.map(item => Math.abs(item.impact)), 0.1
    )

    const limit = Math.ceil(maxImpact * 1.15 * 5) / 5
    const ticks = [-limit, -limit / 2, 0, limit / 2, limit]

    return (
        <section className="panel factors-panel">
            <h2>Why this prediction</h2>
            <p className="muted">
                Top factors contributing to the predicted churn risk.
            </p>

            <div className="factor-legend">
                <span className="green-text">Lowers risk</span>
                <span className="red-text">Raises risk</span>
            </div>

            <div style={{ width: "100%", height: 320 }}>
                <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                        data={data}
                        layout="vertical"
                        margin={{ top: 10, right: 25, bottom: 10, left: 5 }}
                    >
                        <XAxis
                            type="number"
                            domain={[-limit, limit]}
                            ticks={ticks}
                            interval={0}
                            tick={{ fontSize: 11 }}
                            tickFormatter={value =>
                                value === 0
                                    ? "0"
                                    : `${value > 0 ? "+" : ""}${value.toFixed(2)}`
                            }
                        />

                        <YAxis
                            type="category"
                            dataKey="name"
                            width={155}
                            tick={{ fontSize: 11 }}
                        />

                        <ReferenceLine
                            x={0}
                            stroke="#64748b"
                            strokeWidth={1.5}
                        />

                        <Tooltip formatter={value => [
                            Math.abs(value).toFixed(3),
                            value < 0 ? "Lowers risk" : "Raises risk"
                        ]} />

                        <Bar dataKey="impact" barSize={20}>
                            {data.map((item, index) => (
                                <Cell
                                    key={index}
                                    fill={item.impact < 0 ? "#16a34a" : "#dc2626"}
                                />
                            ))}
                        </Bar>
                    </BarChart>
                </ResponsiveContainer>
            </div>

            <p className="muted">
                Impact scores represent model contributions, not percentage changes in churn probability.
            </p>
        </section>
    )
}

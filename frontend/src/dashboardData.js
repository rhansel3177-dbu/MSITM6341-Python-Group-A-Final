const toPercent = value => Number((value * 100).toFixed(1))

const riskColors = {
    High: "#dc2626",
    Medium: "#f59e0b",
    Low: "#16a34a"
}

export function transformDashboardData(response) {
    return {
        totalCustomers: response.total_customers,
        churnedCustomers: response.churned,
        churnRate: toPercent(response.churn_rate),
        recall: toPercent(response.model.recall),
        accuracy: toPercent(response.model.accuracy),
        modelName: response.model.name,
        truePositive: response.model.churners_caught,
        actualChurners: response.model.churners_total,
        testCustomers: response.model.test_size,
        contracts: response.churn_by_contract.map(item => ({
            name: item.contract,
            rate: toPercent(item.rate)
        })),
        risks: ["High", "Medium", "Low"].map(name => ({
            name,
            count: response.risk_counts[name],
            color: riskColors[name]
        })),
        mediumCutoff: toPercent(response.risk_cutoffs.medium),
        highCutoff: toPercent(response.risk_cutoffs.high)
    }
}

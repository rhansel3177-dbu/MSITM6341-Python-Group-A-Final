/**
 * Converts a decimal ratio to a percentage rounded to one decimal place.
 * @param {number} value Decimal ratio returned by the backend.
 * @returns {number} Rounded percentage.
 */
const toPercent = value => Number((value * 100).toFixed(1))

/**
 * Converts backend risk thresholds into percentages for display.
 * @param {object} cutoffs Backend medium and high risk thresholds.
 * @returns {object} Validated risk cutoff percentages.
 */
export function transformRiskCutoffs(cutoffs) {
    const medium = cutoffs?.medium
    const high = cutoffs?.high

    if (!Number.isFinite(medium) || !Number.isFinite(high) ||
        medium < 0 || high > 1 || medium >= high) {
        throw new Error("Invalid risk cutoffs returned by the backend.")
    }

    return {
        mediumCutoff: medium * 100,
        highCutoff: high * 100
    }
}

const riskColors = {
    High: "#dc2626",
    Medium: "#f59e0b",
    Low: "#16a34a"
}

/**
 * Converts the backend dashboard response into frontend display data.
 * @param {object} response Raw response from GET /api/dashboard.
 * @returns {object} Formatted metrics, chart data, and risk cutoffs.
 */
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
        ...transformRiskCutoffs(response.risk_cutoffs)
    }
}

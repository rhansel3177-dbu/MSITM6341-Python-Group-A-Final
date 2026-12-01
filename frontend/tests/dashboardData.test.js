import { test } from "node:test"
import assert from "node:assert/strict"
import {
    transformDashboardData,
    transformRiskCutoffs
} from "../src/dashboardData.js"

// Representative dashboard API response from the trained model.
const sampleResponse = {
    total_customers: 7043,
    churned: 1869,
    churn_rate: 0.2654,
    churn_by_contract: [
        { contract: "Month-to-month", rate: 0.4271 },
        { contract: "One year", rate: 0.1127 },
        { contract: "Two year", rate: 0.0283 }
    ],
    model: {
        name: "Logistic Regression",
        accuracy: 0.7424,
        recall: 0.7727,
        churners_caught: 289,
        churners_total: 374,
        test_size: 1409
    },
    risk_counts: {
        Low: 704,
        Medium: 402,
        High: 303
    },
    risk_cutoffs: {
        medium: 0.4,
        high: 0.7
    }
}

// Verify dataset counts and churn rate.
test("transforms customer counts and churn rate", () => {
    const data = transformDashboardData(sampleResponse)

    assert.equal(data.totalCustomers, 7043)
    assert.equal(data.churnedCustomers, 1869)
    assert.equal(data.churnRate, 26.5)
})

// Verify model metrics and evaluation counts.
test("transforms model evaluation metrics", () => {
    const data = transformDashboardData(sampleResponse)

    assert.equal(data.accuracy, 74.2)
    assert.equal(data.recall, 77.3)
    assert.equal(data.modelName, "Logistic Regression")
    assert.equal(data.truePositive, 289)
    assert.equal(data.actualChurners, 374)
    assert.equal(data.testCustomers, 1409)
})

// Verify chart labels and percentage conversion.
test("transforms contract churn rates", () => {
    const data = transformDashboardData(sampleResponse)

    assert.deepEqual(data.contracts, [
        { name: "Month-to-month", rate: 42.7 },
        { name: "One year", rate: 11.3 },
        { name: "Two year", rate: 2.8 }
    ])
})

// Verify risk ordering, colors, and test population.
test("transforms risk distribution consistently", () => {
    const data = transformDashboardData(sampleResponse)

    assert.deepEqual(data.risks, [
        { name: "High", count: 303, color: "#dc2626" },
        { name: "Medium", count: 402, color: "#f59e0b" },
        { name: "Low", count: 704, color: "#16a34a" }
    ])

    const total = data.risks.reduce(
        (sum, risk) => sum + risk.count, 0
    )

    assert.equal(total, data.testCustomers)
})

// Verify dashboard thresholds follow the API.
test("dashboard uses dynamic backend risk cutoffs", () => {
    const data = transformDashboardData({
        ...sampleResponse,
        risk_cutoffs: { medium: 0.35, high: 0.8 }
    })

    assert.equal(data.mediumCutoff, 35)
    assert.equal(data.highCutoff, 80)
})

// Verify the current backend thresholds.
test("converts standard risk cutoffs to percentages", () => {
    assert.deepEqual(
        transformRiskCutoffs({ medium: 0.4, high: 0.7 }),
        { mediumCutoff: 40, highCutoff: 70 }
    )
})

// Verify that alternative thresholds are supported.
test("supports custom risk cutoffs", () => {
    assert.deepEqual(
        transformRiskCutoffs({ medium: 0.25, high: 0.85 }),
        { mediumCutoff: 25, highCutoff: 85 }
    )
})

// Verify that missing thresholds are rejected.
test("rejects missing risk cutoffs", () => {
    assert.throws(
        () => transformRiskCutoffs(undefined),
        /Invalid risk cutoffs/
    )
})

// Verify that reversed thresholds are rejected.
test("rejects reversed risk cutoffs", () => {
    assert.throws(
        () => transformRiskCutoffs({ medium: 0.8, high: 0.4 }),
        /Invalid risk cutoffs/
    )
})

// Verify that identical thresholds are rejected.
test("rejects equal risk cutoffs", () => {
    assert.throws(
        () => transformRiskCutoffs({ medium: 0.5, high: 0.5 }),
        /Invalid risk cutoffs/
    )
})

// Verify invalid values, types, and numeric ranges.
test("rejects invalid risk cutoff values", () => {
    const invalidCutoffs = [
        { medium: -0.1, high: 0.7 },
        { medium: 0.4, high: 1.1 },
        { medium: "0.4", high: 0.7 },
        { medium: NaN, high: 0.7 },
        { medium: 0.4, high: Infinity }
    ]

    for (const cutoffs of invalidCutoffs) {
        assert.throws(
            () => transformRiskCutoffs(cutoffs),
            /Invalid risk cutoffs/
        )
    }
})

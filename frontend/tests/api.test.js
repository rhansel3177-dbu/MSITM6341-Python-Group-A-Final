import { test } from "node:test"
import assert from "node:assert/strict"
import {
    getHealth,
    getDashboard,
    predictChurn,
    generateSuggestions
} from "../src/api.js"

/**
 * Creates a simulated JSON response without a running backend.
 * @param {object} data Response body.
 * @param {number} status HTTP status code.
 * @returns {Response} Mock HTTP response.
 */
function jsonResponse(data, status = 200) {
    return new Response(JSON.stringify(data), {
        status,
        headers: { "Content-Type": "application/json" }
    })
}

// Verify a successful health request.
test("returns successful JSON responses", async (t) => {
    t.mock.method(globalThis, "fetch", async () =>
        jsonResponse({ status: "ok" })
    )

    assert.deepEqual(await getHealth(), { status: "ok" })
})

// Verify the prediction endpoint and request body.
test("sends the correct prediction request", async (t) => {
    const customer = { customerID: "TEST-001", tenure: 12 }

    const fetchMock = t.mock.method(
        globalThis, "fetch", async () =>
            jsonResponse({ probability: 0.5, risk_level: "Medium" })
    )

    const result = await predictChurn(customer)
    const [url, options] = fetchMock.mock.calls[0].arguments

    assert.ok(url.endsWith("/predict"))
    assert.equal(options.method, "POST")
    assert.deepEqual(JSON.parse(options.body), { customer })
    assert.equal(options.headers["Content-Type"], "application/json")
    assert.equal(result.risk_level, "Medium")
})

// Verify the suggestions endpoint and request body.
test("sends the correct retention suggestions request", async (t) => {
    const customer = { customerID: "TEST-002" }

    const fetchMock = t.mock.method(
        globalThis, "fetch", async () =>
            jsonResponse({ source: "rules", suggestions: [] })
    )

    const result = await generateSuggestions(customer)
    const [url, options] = fetchMock.mock.calls[0].arguments

    assert.ok(url.endsWith("/suggestions"))
    assert.equal(options.method, "POST")
    assert.deepEqual(JSON.parse(options.body), { customer })
    assert.equal(result.source, "rules")
})

// Verify dashboard request cancellation support.
test("passes the abort signal to the dashboard request", async (t) => {
    const controller = new AbortController()

    const fetchMock = t.mock.method(
        globalThis, "fetch", async () =>
            jsonResponse({ total_customers: 7043 })
    )

    await getDashboard(controller.signal)

    const [url, options] = fetchMock.mock.calls[0].arguments

    assert.ok(url.endsWith("/dashboard"))
    assert.equal(options.signal, controller.signal)
})

// Verify connection failure handling.
test("provides a clear network error message", async (t) => {
    t.mock.method(globalThis, "fetch", async () => {
        throw new TypeError("Failed to fetch")
    })

    await assert.rejects(
        getHealth(),
        /Could not reach the server/
    )
})

// Verify handling of HTML and other non-JSON responses.
test("handles non-JSON server errors", async (t) => {
    t.mock.method(globalThis, "fetch", async () =>
        new Response("<html>Server Error</html>", {
            status: 500,
            headers: { "Content-Type": "text/html" }
        })
    )

    await assert.rejects(
        getHealth(),
        /unexpected response \(HTTP 500\)/
    )
})

// Verify that backend validation messages are preserved.
test("preserves JSON API error messages", async (t) => {
    t.mock.method(globalThis, "fetch", async () =>
        jsonResponse({ error: "Invalid customer profile." }, 400)
    )

    await assert.rejects(
        predictChurn({}),
        /Invalid customer profile/
    )
})

// Verify invalid successful response data is rejected.
test("rejects invalid JSON response data", async (t) => {
    t.mock.method(globalThis, "fetch", async () =>
        jsonResponse(null)
    )

    await assert.rejects(
        getHealth(),
        /server returned invalid data/
    )
})

// Verify cancelled requests are not converted to network errors.
test("preserves AbortError when a request is cancelled", async (t) => {
    t.mock.method(globalThis, "fetch", async () => {
        throw new DOMException("Request cancelled", "AbortError")
    })

    await assert.rejects(
        getDashboard(),
        { name: "AbortError" }
    )
})

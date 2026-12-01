const API_BASE = import.meta.env?.VITE_API_BASE_URL || "http://127.0.0.1:5000/api"

/**
 * Sends an HTTP request to the Flask backend and returns JSON data.
 * Handles connection failures, invalid responses, and API errors.
 * @param {string} path API endpoint relative to the base URL.
 * @param {object} [options] Fetch configuration, including method and body.
 * @returns {Promise<object>} Parsed API response.
 */
async function request(path, options = {}) {
    let response

    try {
        response = await fetch(`${API_BASE}${path}`, {
            ...options,
            headers: {
                "Content-Type": "application/json",
                ...options.headers
            }
        })
    } catch (error) {
        // Preserve cancellation when a page is unmounted.
        if (error.name === "AbortError") {
            throw error
        }

        throw new Error(
            "Could not reach the server. Please check that the backend is running."
        )
    }

    let data

    try {
        data = await response.json()
    } catch (error) {
        if (error.name === "AbortError") {
            throw error
        }

        throw new Error(
            `The server returned an unexpected response (HTTP ${response.status}). Please try again.`
        )
    }

    if (!response.ok) {
        throw new Error(
            data?.error || `Request failed: HTTP ${response.status}`
        )
    }

    if (!data || typeof data !== "object" || Array.isArray(data)) {
        throw new Error(
            "The server returned invalid data. Please try again."
        )
    }

    return data
}

/**
 * Requests a churn prediction for the supplied customer profile.
 * @param {object} customer Customer information and model input fields.
 * @returns {Promise<object>} Churn probability, risk level, and factors.
 */
export function predictChurn(customer) {
    return request("/predict", {
        method: "POST",
        body: JSON.stringify({ customer })
    })
}

/**
 * Requests AI-generated or rule-based retention suggestions.
 * @param {object} customer Customer profile used for the recommendation.
 * @returns {Promise<object>} Retention suggestions and their source.
 */
export function generateSuggestions(customer) {
    return request("/suggestions", {
        method: "POST",
        body: JSON.stringify({ customer })
    })
}

/**
 * Checks the backend service and model availability.
 * @returns {Promise<object>} Backend health information.
 */
export function getHealth() {
    return request("/health")
}

/**
 * Retrieves dataset statistics and model evaluation results.
 * @param {AbortSignal} [signal] Optional signal for cancelling the request.
 * @returns {Promise<object>} Dashboard API response.
 */
export function getDashboard(signal) {
    return request("/dashboard", { signal })
}

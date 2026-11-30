const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5000/api"

async function request(path, options = {}) {
    const response = await fetch(`${API_BASE}${path}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        }
    })

    const data = await response.json()

    if (!response.ok) {
        throw new Error(data.error || `Request failed: ${response.status}`)
    }

    return data
}

export function predictChurn(customer) {
    return request("/predict", {
        method: "POST",
        body: JSON.stringify({ customer })
    })
}

export function generateSuggestions(customer) {
    return request("/suggestions", {
        method: "POST",
        body: JSON.stringify({ customer })
    })
}

export function getHealth() {
    return request("/health")
}

export function getDashboard(signal) {
    return request("/dashboard", { signal })
}

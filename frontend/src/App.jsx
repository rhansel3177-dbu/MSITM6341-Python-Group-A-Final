import { useState } from "react"
import Dashboard from "./pages/Dashboard.jsx"
import Customer from "./pages/Customer.jsx"
import "./App.css"

/**
 * Main application component that manages navigation
 * between the dashboard and customer pages.
 */
export default function App() {
    const [page, setPage] = useState("dashboard")

    return (
        <>
            <nav className="navbar">
                <button className="brand" onClick={() => setPage("dashboard")}>
                    <span className="brand-icon">CP</span>
                    Churn Predictor
                </button>

                <div className="nav-links">
                    <button
                        className={page === "dashboard" ? "active" : ""}
                        onClick={() => setPage("dashboard")}>
                        Dashboard
                    </button>
                    <button
                        className={page === "customer" ? "active" : ""}
                        onClick={() => setPage("customer")}>
                        Customer
                    </button>
                </div>
            </nav>

            {page === "dashboard"
                ? <Dashboard onCheckCustomer={() => setPage("customer")} />
                : <Customer />}
        </>
    )
}

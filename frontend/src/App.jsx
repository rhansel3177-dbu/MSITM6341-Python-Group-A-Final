import { useState } from 'react'
import Dashboard from './pages/Dashboard.jsx'
import Customer from './pages/Customer.jsx'
import './App.css'

function App() {
    const [page, setPage] = useState('dashboard')

    return (
        <div>
            <nav>
                <button onClick={() => setPage('dashboard')}>
                    Dashboard
                </button>

                <button onClick={() => setPage('customer')}>
                    Customer Prediction
                </button>
            </nav>

            {page === 'dashboard' ? <Dashboard /> : <Customer />}
        </div>
    )
}

export default App
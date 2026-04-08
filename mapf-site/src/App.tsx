import { useState } from 'react'
import Navbar from './components/Navbar'
import Home from './pages/Home'
import './App.css'

export type Page = 'home' | 'cbs' | 'deadline_cbs' | 'multi_waypoint_cbs' | 'decentralised'

export default function App() {
  const [page, setPage] = useState<Page>('home')

  return (
    <div className="app">
      <Navbar current={page} onNavigate={setPage} />
      <main className="main-content">
        {page === 'home' && <Home />}
        {page !== 'home' && (
          <div className="algo-placeholder">
            <span className="algo-placeholder__tag">// coming soon</span>
            <h1 className="algo-placeholder__title">{page.toUpperCase()}</h1>
            <p className="algo-placeholder__desc">Algorithm explanation will go here.</p>
          </div>
        )}
      </main>
    </div>
  )
}
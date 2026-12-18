import { useEffect, useState } from 'react'
import { CircleHelp, Flame, Menu, X } from 'lucide-react'
import Dashboard from './pages/Dashboard.jsx'
import Home from './pages/Home.jsx'
import './powerwarm.css'

function App() {
  const [page, setPage] = useState(() => window.location.hash.slice(2) || 'home')
  const [menuOpen, setMenuOpen] = useState(false)

  useEffect(() => {
    const syncPage = () => setPage(window.location.hash.slice(2) || 'home')
    window.addEventListener('hashchange', syncPage)
    return () => window.removeEventListener('hashchange', syncPage)
  }, [])

  const navigate = (nextPage) => {
    setMenuOpen(false)
    window.location.hash = nextPage === 'home' ? '' : `/${nextPage}`
  }

  return (
    <div className="app-frame">
      <header className="site-header">
        <a className="brand" href="#" onClick={() => navigate('home')} aria-label="PowerWarm home">
          <span className="brand-mark"><Flame size={19} strokeWidth={2.5} /></span>
          <span>powerwarm</span>
        </a>
        <nav className="desktop-nav" aria-label="Main navigation">
          <a className={page === 'home' ? 'nav-link active' : 'nav-link'} href="#" onClick={() => navigate('home')}>Home</a>
          <a className={page === 'dashboard' ? 'nav-link active' : 'nav-link'} href="#/dashboard" onClick={() => navigate('dashboard')}>Dashboard</a>
        </nav>
        <div className="header-actions">
          <a className="help-link" href="mailto:hello@powerwarm.app"><CircleHelp size={16} /> Help</a>
          <button className="header-start" type="button" onClick={() => navigate('dashboard')}>Get started <span aria-hidden="true">→</span></button>
          <button className="mobile-menu" type="button" aria-label={menuOpen ? 'Close menu' : 'Open menu'} aria-expanded={menuOpen} onClick={() => setMenuOpen(!menuOpen)}>
            {menuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
        {menuOpen && <nav className="mobile-nav" aria-label="Mobile navigation">
          <a href="#" onClick={() => navigate('home')}>Home</a>
          <a href="#/dashboard" onClick={() => navigate('dashboard')}>Dashboard</a>
        </nav>}
      </header>

      {page === 'dashboard' ? <Dashboard onHome={() => navigate('home')} /> : <Home onStart={() => navigate('dashboard')} />}

      <footer className="site-footer">
        <a className="brand footer-brand" href="#" onClick={() => navigate('home')}><span className="brand-mark"><Flame size={15} strokeWidth={2.5} /></span><span>powerwarm</span></a>
        <span>Comfort first. Clarity always.</span>
      </footer>
    </div>
  )
}

export default App

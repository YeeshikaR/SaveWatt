import { lazy, Suspense, useCallback, useEffect, useState } from 'react'
import { CircleHelp, Flame, Menu, X } from 'lucide-react'
import AppliancesPage from './pages/AppliancesPage.jsx'
import BillPage from './pages/BillPage.jsx'
import Home from './pages/Home.jsx'
import InsightsPage from './pages/InsightsPage.jsx'
import WeeklyPlanPage from './pages/WeeklyPlanPage.jsx'
import {
  analyze,
  getHealth,
  getHistory,
  getRecommendations,
  isDemoMode,
  saveAppliances,
  updateWeeklyTask,
} from './services/api.js'
import './savewatt.css'

const AnalysisPage = lazy(() => import('./pages/AnalysisPage.jsx'))
const Dashboard = lazy(() => import('./pages/Dashboard.jsx'))

const navigation = [
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'appliances', label: 'Appliances' },
  { id: 'bill', label: 'Bill' },
  { id: 'analysis', label: 'Analysis' },
  { id: 'insights', label: 'AI insights' },
  { id: 'weekly-plan', label: 'Weekly plan' },
]

function App() {
  const [page, setPage] = useState(() => window.location.hash.slice(2) || 'home')
  const [menuOpen, setMenuOpen] = useState(false)
  const [apiState, setApiState] = useState(isDemoMode ? 'demo' : 'checking')
  const [bill, setBill] = useState(null)
  const [appliances, setAppliances] = useState([])
  const [analysis, setAnalysis] = useState(null)
  const [activeAnalysisId, setActiveAnalysisId] = useState(null)
  const [history, setHistory] = useState([])
  const [historyError, setHistoryError] = useState('')
  const [analysisError, setAnalysisError] = useState('')
  const [analysisLoading, setAnalysisLoading] = useState(false)
  const [recommendations, setRecommendations] = useState([])
  const [recommendationError, setRecommendationError] = useState('')
  const [recommendationLoading, setRecommendationLoading] = useState(false)
  const [weeklyPlanError, setWeeklyPlanError] = useState('')
  const [weeklyPlan, setWeeklyPlan] = useState(() => {
    try {
      return JSON.parse(window.localStorage.getItem('savewatt-weekly-plan') || '[]')
    } catch {
      return []
    }
  })

  const refreshHistory = useCallback(async () => {
    try {
      setHistory(await getHistory())
      setHistoryError('')
    } catch (error) {
      setHistoryError(error.response?.data?.detail || 'Saved analysis history is unavailable.')
    }
  }, [])

  useEffect(() => {
    const syncPage = () => setPage(window.location.hash.slice(2) || 'home')
    window.addEventListener('hashchange', syncPage)
    return () => window.removeEventListener('hashchange', syncPage)
  }, [])

  useEffect(() => {
    let active = true
    const checkApiHealth = () => {
      getHealth()
        .then(({ status }) => {
          if (active) setApiState(status === 'healthy' ? 'connected' : 'demo')
        })
        .catch(() => {
          if (active) setApiState('unavailable')
        })
    }

    checkApiHealth()
    const healthCheck = window.setInterval(checkApiHealth, 15000)
    getHistory()
      .then((entries) => {
        if (active) {
          setHistory(entries)
          setHistoryError('')
        }
      })
      .catch((error) => {
        if (active) {
          setHistoryError(error.response?.data?.detail || 'Saved analysis history is unavailable.')
        }
      })
    return () => {
      active = false
      window.clearInterval(healthCheck)
    }
  }, [])

  useEffect(() => {
    window.localStorage.setItem('savewatt-weekly-plan', JSON.stringify(weeklyPlan))
  }, [weeklyPlan])

  const navigate = (nextPage) => {
    setMenuOpen(false)
    window.location.hash = nextPage === 'home' ? '' : `/${nextPage}`
  }

  const makeAnalysisPayload = (verifiedBill, currentAppliances, analysisId = activeAnalysisId) => ({
    bill_units: verifiedBill.units,
    bill_amount: verifiedBill.amount,
    tariff: verifiedBill.tariff,
    ...(verifiedBill.bill_id ? { bill_id: verifiedBill.bill_id } : {}),
    ...(analysisId ? { analysis_id: analysisId } : {}),
    appliances: currentAppliances.map(({ name, watts, hours, quantity, days }) => ({ name, watts, hours, quantity, days })),
  })

  const updateWeeklyPlan = (nextPlan) => {
    if (!Array.isArray(nextPlan)) return
    setWeeklyPlan((current) => nextPlan.map((task, index) => {
      const previous = current.find((item) => item.day === task.day && item.task === task.task)
      return { ...task, completed: previous?.completed ?? Boolean(task.completed), id: task.id || previous?.id || `${task.day || index}-${index}` }
    }))
  }

  const handleSaveAppliances = async (nextAppliances) => {
    await saveAppliances(nextAppliances)
    setAppliances(nextAppliances)
    setAnalysis(null)
    setActiveAnalysisId(null)
    navigate('bill')
  }

  const requestRecommendations = async (payload) => {
    setRecommendationLoading(true)
    setRecommendationError('')
    try {
      const result = await getRecommendations(payload)
      setRecommendations(Array.isArray(result.recommendations) ? result.recommendations : [])
      updateWeeklyPlan(result.weekly_plan)
      await refreshHistory()
    } catch (error) {
      setRecommendationError(error.response?.data?.detail || 'Recommendations are unavailable right now. Try again.')
      throw error
    } finally {
      setRecommendationLoading(false)
    }
  }

  const runAnalysis = async (verifiedBill, currentAppliances = appliances) => {
    if (!verifiedBill || !currentAppliances.length) return
    const payload = makeAnalysisPayload(verifiedBill, currentAppliances, null)
    let analysisId = null
    setAnalysisLoading(true)
    setAnalysisError('')
    try {
      const result = await analyze(payload)
      setAnalysis(result)
      analysisId = result.analysis_id || null
      setActiveAnalysisId(analysisId)
      if (Array.isArray(result.weekly_plan)) updateWeeklyPlan(result.weekly_plan)
      if (Array.isArray(result.recommendations) && result.recommendations.length) setRecommendations(result.recommendations)
    } catch (error) {
      setAnalysisError(error.response?.data?.detail || 'Analysis is unavailable right now. Check the API connection and retry.')
    } finally {
      setAnalysisLoading(false)
    }

    try {
      await requestRecommendations(
        analysisId ? { ...payload, analysis_id: analysisId } : payload,
      )
    } catch {
      return
    }
  }

  const handleBillVerified = async (verifiedBill) => {
    setBill(verifiedBill)
    setActiveAnalysisId(null)
    navigate('analysis')
    await runAnalysis(verifiedBill)
  }

  const handleGenerateRecommendations = async () => {
    if (!bill || !appliances.length) {
      setRecommendationError('Add appliances and verify a bill before generating personalized insights.')
      return
    }
    try {
      await requestRecommendations(makeAnalysisPayload(bill, appliances))
    } catch {
      return
    }
  }

  const toggleWeeklyTask = (index) => {
    const task = weeklyPlan[index]
    if (!task) return
    const completed = !task.completed
    setWeeklyPlan((current) => current.map((item, itemIndex) => (
      itemIndex === index ? { ...item, completed } : item
    )))
    setWeeklyPlanError('')
    if (!isDemoMode && task.id && /^[0-9a-f-]{36}$/i.test(task.id)) {
      updateWeeklyTask(task.id, completed).catch((error) => {
        setWeeklyPlanError(error.response?.data?.detail || 'Could not save your plan progress.')
      })
    }
  }

  const currentPage = (() => {
    switch (page) {
      case 'home': return <Home onStart={() => navigate('dashboard')} />
      case 'dashboard': return <Dashboard bill={bill} appliances={appliances} analysis={analysis} history={history} historyError={historyError} recommendations={recommendations} weeklyPlan={weeklyPlan} onNavigate={navigate} />
      case 'appliances': return <AppliancesPage appliances={appliances} onSave={handleSaveAppliances} onNavigate={navigate} />
      case 'bill': return <BillPage onVerified={handleBillVerified} onNavigate={navigate} />
      case 'analysis': return bill && appliances.length ? <AnalysisPage bill={bill} appliances={appliances} analysis={analysis} analysisError={analysisError} analysisLoading={analysisLoading} onAnalyze={() => runAnalysis(bill)} onNavigate={navigate} /> : <Dashboard bill={bill} appliances={appliances} analysis={analysis} history={history} historyError={historyError} recommendations={recommendations} weeklyPlan={weeklyPlan} onNavigate={navigate} />
      case 'insights': return <InsightsPage appliances={appliances} recommendations={recommendations} loading={recommendationLoading} error={recommendationError} onGenerate={handleGenerateRecommendations} onNavigate={navigate} />
      case 'weekly-plan': return <WeeklyPlanPage weeklyPlan={weeklyPlan} error={weeklyPlanError} onToggle={toggleWeeklyTask} onNavigate={navigate} />
      default: return <Home onStart={() => navigate('dashboard')} />
    }
  })()

  return (
    <div className="app-frame">
      <header className="site-header">
        <a className="brand" href="#" onClick={() => navigate('home')} aria-label="SaveWatt home">
          <span className="brand-mark"><Flame size={19} strokeWidth={2.5} /></span><span>SaveWatt</span>
        </a>
        <nav className="desktop-nav" aria-label="Main navigation">
          {navigation.map((item) => <a key={item.id} className={page === item.id ? 'nav-link active' : 'nav-link'} href={`#/${item.id}`} onClick={() => setMenuOpen(false)}>{item.label}</a>)}
        </nav>
        <div className="header-actions">
          <a className="help-link" href="mailto:hello@savewatt.app"><CircleHelp size={16} /> Help</a>
          <span className={`api-status ${apiState}`} aria-live="polite">{apiState === 'connected' ? 'API connected' : apiState === 'unavailable' ? 'API unavailable' : apiState === 'checking' ? 'Connecting' : 'Demo data'}</span>
          <button className="header-start" type="button" onClick={() => navigate('appliances')}>Start setup <span aria-hidden="true">→</span></button>
          <button className="mobile-menu" type="button" aria-label={menuOpen ? 'Close menu' : 'Open menu'} aria-expanded={menuOpen} onClick={() => setMenuOpen(!menuOpen)}>{menuOpen ? <X size={20} /> : <Menu size={20} />}</button>
        </div>
        {menuOpen && <nav className="mobile-nav" aria-label="Mobile navigation">
          <a href="#" onClick={() => navigate('home')}>Home</a>
          {navigation.map((item) => <a key={item.id} href={`#/${item.id}`} onClick={() => navigate(item.id)}>{item.label}</a>)}
        </nav>}
      </header>

      <Suspense fallback={<div className="page-loading" role="status">Loading view…</div>}>
        {currentPage}
      </Suspense>

      <footer className="site-footer">
        <a className="brand footer-brand" href="#" onClick={() => navigate('home')}><span className="brand-mark"><Flame size={15} strokeWidth={2.5} /></span><span>SaveWatt</span></a>
        <span>Comfort first. Clarity always.</span>
      </footer>
    </div>
  )
}

export default App

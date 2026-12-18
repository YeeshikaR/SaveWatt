import { ArrowRight, Zap } from 'lucide-react'

function Dashboard({ onHome }) {
  return (
    <main className="dashboard-empty">
      <div className="dashboard-kicker"><span className="status-dot" /> YOUR HOME ENERGY</div>
      <h1>Your energy picture<br />starts <span>here.</span></h1>
      <p>Once you add a bill and your appliances, your consumption breakdown and personalized savings plan will show up here.</p>
      <div className="empty-actions">
        <button type="button" className="primary-button" onClick={onHome}>Back to overview <ArrowRight size={17} /></button>
        <span>Dashboard setup is the next step.</span>
      </div>
      <div className="empty-mark" aria-hidden="true"><Zap size={28} fill="currentColor" /></div>
    </main>
  )
}

export default Dashboard
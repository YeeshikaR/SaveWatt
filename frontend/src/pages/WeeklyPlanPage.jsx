import { ArrowRight, CalendarDays, Check, RotateCcw, Sparkles } from 'lucide-react'
import { isDemoMode } from '../services/api.js'

function WeeklyPlanPage({ weeklyPlan, error, onToggle, onNavigate }) {
  const completed = weeklyPlan.filter((item) => item.completed).length
  const progress = weeklyPlan.length ? Math.round(completed / weeklyPlan.length * 100) : 0

  return (
    <main className="workspace-page weekly-page">
      <div className="page-heading"><div><span className="section-label">ONE COMFORTABLE CHANGE AT A TIME</span><h1>Your 7-day saving plan</h1><p>{isDemoMode ? 'Illustrative plan · ' : ''}Check off actions as you complete them. Your progress stays on this device.</p></div><div className="heading-mark"><CalendarDays size={21} /></div></div>
      <section className="plan-progress">
        <div className="progress-topline"><div><span>THIS WEEK</span><strong>{completed} of {weeklyPlan.length} complete</strong></div><span>{progress}%</span></div>
        <div className="progress-track" role="progressbar" aria-label="Weekly plan progress" aria-valuenow={progress} aria-valuemin="0" aria-valuemax="100"><i style={{ width: `${progress}%` }} /></div>
      </section>

      {error && <p className="form-error" role="alert">{error}</p>}

      {weeklyPlan.length ? <div className="plan-list">{weeklyPlan.map((item, index) => <label className={item.completed ? 'plan-task completed' : 'plan-task'} key={`${item.day}-${index}`}>
        <input type="checkbox" checked={Boolean(item.completed)} onChange={() => onToggle(index)} />
        <span className="task-check"><Check size={14} /></span>
        <span className="task-day">{item.day || `Day ${index + 1}`}</span>
        <span className="task-copy">{item.task}</span>
        <span className="task-state">{item.completed ? 'Done' : 'To do'}</span>
      </label>)}</div> : <section className="insight-empty"><span className="insight-empty-icon"><Sparkles size={23} /></span><h2>Your plan is not ready yet</h2><p>Generate AI recommendations first to get a plan based on your home and verified bill.</p><button className="primary-button" type="button" onClick={() => onNavigate('insights')}>Go to AI insights <ArrowRight size={16} /></button></section>}

      {completed > 0 && <button className="quiet-button reset-button" type="button" onClick={() => weeklyPlan.forEach((item, index) => item.completed && onToggle(index))}><RotateCcw size={14} /> Reset completed tasks</button>}
      <aside className="form-note"><Sparkles size={17} /><p><strong>Progress, not perfection.</strong> Skip or adapt any task that doesn’t suit your household or comfort.</p></aside>
      <div className="page-next-actions"><button className="primary-button" type="button" onClick={() => onNavigate('dashboard')}>Back to dashboard <ArrowRight size={16} /></button></div>
    </main>
  )
}

export default WeeklyPlanPage
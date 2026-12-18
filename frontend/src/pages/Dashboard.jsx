import { ArrowRight, BarChart3, FileUp, Lightbulb, Plus, Sparkles, Zap } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { isDemoMode } from '../services/api.js'
import { estimateApplianceKwh, formatRupees, formatUnits } from '../utils/energy.js'

function HistoryPanel({ history, historyError }) {
  if (isDemoMode) return null

  return (
    <section className="panel history-panel">
      <div className="panel-heading"><div><h2>Recent analyses</h2><p>Your saved bill and appliance estimates</p></div></div>
      {historyError ? <p className="form-error" role="alert">{historyError}</p> : history.length ? <div className="history-list">
        {history.slice(0, 5).map((item) => <article className="history-row" key={item.id}>
          <span>{item.created_at ? new Date(item.created_at).toLocaleDateString() : 'Saved analysis'}</span>
          <span>Bill: {formatUnits(item.total_units)} kWh</span>
          <span>Estimated appliances: {formatUnits(item.estimated_appliance_units)} kWh</span>
          <strong>{formatRupees(item.estimated_appliance_cost)}</strong>
        </article>)}
      </div> : <p className="empty-inline">No saved analyses yet. Your next analysis will appear here.</p>}
    </section>
  )
}

function Dashboard({ bill, appliances, analysis, history, historyError, recommendations, weeklyPlan, onNavigate }) {
  const breakdown = appliances.map((appliance) => ({
    name: appliance.name,
    units: estimateApplianceKwh(appliance),
  })).sort((first, second) => second.units - first.units)
  const highest = breakdown[0]
  const suggestion = recommendations?.[0]
  const tasksDone = weeklyPlan.filter((task) => task.completed).length
  const hasData = Boolean(bill && appliances.length)

  if (!hasData) {
    return (
      <main className="workspace-page dashboard-page">
        <div className="page-heading"><div><span className="section-label">YOUR HOME ENERGY</span><h1>Your energy picture starts here.</h1><p>Add your appliances and bill to see a clear view of your winter usage.</p></div><div className="heading-mark"><Zap size={21} /></div></div>
        <div className="setup-empty">
          <div className="setup-empty-icon"><BarChart3 size={25} /></div>
          <div><h2>No energy overview yet</h2><p>Your monthly bill and estimated appliance usage will appear here after setup.</p></div>
          <div className="setup-actions"><button className="primary-button" type="button" onClick={() => onNavigate('appliances')}><Plus size={16} /> Add appliances <ArrowRight size={16} /></button><button className="quiet-button" type="button" onClick={() => onNavigate('bill')}><FileUp size={16} /> Upload a bill</button></div>
        </div>
        <HistoryPanel history={history} historyError={historyError} />
      </main>
    )
  }

  return (
    <main className="workspace-page dashboard-page">
      <div className="page-heading"><div><span className="section-label">YOUR HOME ENERGY</span><h1>Winter energy overview</h1><p>{bill.billing_period || 'Verified billing period'} · {isDemoMode ? 'Illustrative demo values' : 'Bill values verified by you'}</p></div><button className="secondary-button" type="button" onClick={() => onNavigate('bill')}><FileUp size={15} /> Update bill</button></div>
      <div className="metric-grid">
        <section className="metric-card"><span>Monthly bill</span><strong>{formatRupees(bill.amount)}</strong><small>{isDemoMode ? 'Illustrative amount' : 'Bill amount'}</small></section>
        <section className="metric-card"><span>Bill units</span><strong>{formatUnits(bill.units)} <em>kWh</em></strong><small>{isDemoMode ? 'Illustrative units' : 'Actual meter consumption'}</small></section>
        <section className="metric-card estimate-card"><span>Appliance use</span><strong>{analysis?.estimated_appliance_units != null ? formatUnits(analysis.estimated_appliance_units) : formatUnits(breakdown.reduce((sum, item) => sum + item.units, 0))} <em>kWh</em></strong><small>Estimated · separate from bill units</small></section>
        <section className="metric-card"><span>Weekly plan</span><strong>{tasksDone}<em> / 7</em></strong><small>Tasks completed</small></section>
      </div>

      <div className="dashboard-grid">
        <section className="panel chart-panel">
          <div className="panel-heading"><div><h2>Estimated appliance use</h2><p>Calculated from watts, hours, quantity, and days</p></div><span className="estimate-tag">ESTIMATED</span></div>
          {breakdown.length ? <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><BarChart data={breakdown} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
            <CartesianGrid vertical={false} stroke="#e8eef0" />
            <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#738690', fontSize: 11 }} />
            <YAxis axisLine={false} tickLine={false} tick={{ fill: '#82939b', fontSize: 10 }} width={43} />
            <Tooltip formatter={(value) => [`${formatUnits(value)} kWh`, 'Estimated']} cursor={{ fill: '#eef5f6' }} />
            <Bar dataKey="units" fill="#df8a54" radius={[4, 4, 0, 0]} maxBarSize={54} />
          </BarChart></ResponsiveContainer></div> : <p className="empty-inline">No appliance estimates yet.</p>}
          <p className="chart-note">Bill units are actual meter readings; appliance totals are estimates and may differ.</p>
        </section>
        <section className="panel focus-panel">
          <div className="panel-heading"><div><h2>Where to focus</h2><p>Based on your appliance estimates</p></div><Lightbulb size={18} /></div>
          {highest ? <div className="focus-content"><span className="focus-icon"><Zap size={19} /></span><span className="focus-label">HIGHEST ESTIMATED USE</span><strong>{highest.name}</strong><span>{formatUnits(highest.units)} kWh estimated</span></div> : <p className="empty-inline">Add appliances to find your highest estimated consumer.</p>}
          {suggestion?.estimated_savings != null && <div className="backend-saving"><Sparkles size={16} /><span>{isDemoMode ? 'Illustrative savings' : 'Backend estimate'}</span><strong>{formatRupees(suggestion.estimated_savings)}</strong></div>}
          <button className="text-action" type="button" onClick={() => onNavigate('analysis')}>Open analysis <ArrowRight size={15} /></button>
        </section>
      </div>

      <HistoryPanel history={history} historyError={historyError} />

      <div className="dashboard-links">
        <button type="button" onClick={() => onNavigate('appliances')}><Plus size={16} /><span><strong>Manage appliances</strong><small>{appliances.length} appliance{appliances.length === 1 ? '' : 's'} added</small></span><ArrowRight size={16} /></button>
        <button type="button" onClick={() => onNavigate('insights')}><Sparkles size={16} /><span><strong>AI insights</strong><small>Personalized winter recommendations</small></span><ArrowRight size={16} /></button>
        <button type="button" onClick={() => onNavigate('weekly-plan')}><BarChart3 size={16} /><span><strong>Weekly plan</strong><small>{tasksDone} of 7 tasks complete</small></span><ArrowRight size={16} /></button>
      </div>
    </main>
  )
}

export default Dashboard
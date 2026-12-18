import { useEffect, useMemo, useState } from 'react'
import { ArrowRight, LoaderCircle, RotateCcw, SlidersHorizontal, Zap } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { isDemoMode, simulate } from '../services/api.js'
import { estimateApplianceKwh, formatRupees, formatUnits } from '../utils/energy.js'

function AnalysisPage({ bill, appliances, analysis, analysisError, analysisLoading, onAnalyze, onNavigate }) {
  const [hours, setHours] = useState(() => Object.fromEntries(appliances.map((item, index) => [index, item.hours])))
  const [simulation, setSimulation] = useState(null)
  const [simulationError, setSimulationError] = useState('')
  const [simulationLoading, setSimulationLoading] = useState(false)
  const adjustedAppliances = useMemo(() => appliances.map((item, index) => ({ ...item, hours: Number(hours[index] ?? item.hours) })), [appliances, hours])
  const breakdown = adjustedAppliances.map((item) => ({ name: item.name, units: estimateApplianceKwh(item) })).sort((a, b) => b.units - a.units)
  const shownUnits = simulation?.estimated_appliance_units ?? analysis?.estimated_appliance_units
  const shownCost = simulation?.estimated_appliance_cost ?? analysis?.estimated_appliance_cost

  useEffect(() => {
    const changed = appliances.some((item, index) => Number(hours[index]) !== Number(item.hours))
    if (!changed) return undefined
    let active = true

    const timer = window.setTimeout(async () => {
      if (active) {
        setSimulationLoading(true)
        setSimulationError('')
      }
      try {
        const result = await simulate({
          bill_units: bill.units,
          bill_amount: bill.amount,
          tariff: bill.tariff,
          appliances: adjustedAppliances.map(({ name, watts, hours: dailyHours, quantity, days }, index) => ({
            name,
            watts,
            hours: dailyHours,
            original_hours: appliances[index].hours,
            quantity,
            days,
          })),
        })
        if (active) setSimulation(result)
      } catch (error) {
        if (active) setSimulationError(error.response?.data?.detail || 'The simulator could not update. Check your API connection and try again.')
      } finally {
        if (active) setSimulationLoading(false)
      }
    }, 350)

    return () => {
      active = false
      window.clearTimeout(timer)
    }
  }, [adjustedAppliances, appliances, bill.amount, bill.tariff, bill.units, hours])

  const reset = () => {
    setHours(Object.fromEntries(appliances.map((item, index) => [index, item.hours])))
    setSimulation(null)
    setSimulationError('')
  }

  return (
    <main className="workspace-page analysis-page">
      <div className="page-heading"><div><span className="section-label">ENERGY ANALYSIS</span><h1>Know what’s using power</h1><p>Your bill and estimated appliance use are shown separately.</p></div><span className="estimate-tag">{isDemoMode ? 'ILLUSTRATIVE DATA' : 'VERIFIED BILL'}</span></div>

      {analysisError && <div className="inline-alert" role="alert"><span>{analysisError}</span><button type="button" className="text-action" disabled={analysisLoading} onClick={onAnalyze}>{analysisLoading ? 'Retrying…' : 'Retry analysis'} <RotateCcw size={14} /></button></div>}
      {analysisLoading && <div className="loading-line"><LoaderCircle size={18} className="spin" /> Updating analysis…</div>}

      <div className="analysis-summary">
        <section className="summary-block actual"><span>{isDemoMode ? 'Illustrative bill units' : 'Actual bill units'}</span><strong>{formatUnits(bill.units)} <em>kWh</em></strong><small>{isDemoMode ? 'Sample value for the demo' : 'From your verified meter bill'}</small></section>
        <section className="summary-divider" aria-hidden="true">≠</section>
        <section className="summary-block estimated"><span>Estimated appliance units</span><strong>{shownUnits != null ? `${formatUnits(shownUnits)} kWh` : `${formatUnits(breakdown.reduce((sum, item) => sum + item.units, 0))} kWh`}</strong><small>Calculated from appliance usage</small></section>
        <section className="summary-block cost"><span>Estimated appliance cost</span><strong>{shownCost != null ? formatRupees(shownCost) : 'Pending'}</strong><small>{shownCost != null ? 'Returned by the analysis service' : 'Available when returned by the backend'}</small></section>
      </div>

      <div className="analysis-grid">
        <section className="panel chart-panel analysis-chart">
          <div className="panel-heading"><div><h2>Appliance breakdown</h2><p>Monthly energy estimate · kWh</p></div><span className="estimate-tag">ESTIMATED</span></div>
          {breakdown.length ? <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><BarChart data={breakdown} layout="vertical" margin={{ top: 4, right: 22, left: 12, bottom: 4 }}>
            <CartesianGrid horizontal={false} stroke="#e8eef0" />
            <XAxis type="number" axisLine={false} tickLine={false} tick={{ fill: '#82939b', fontSize: 10 }} />
            <YAxis type="category" dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#536c79', fontSize: 11 }} width={100} />
            <Tooltip formatter={(value) => [`${formatUnits(value)} kWh`, 'Estimated']} cursor={{ fill: '#eef5f6' }} />
            <Bar dataKey="units" fill="#df8a54" radius={[0, 4, 4, 0]} maxBarSize={25} />
          </BarChart></ResponsiveContainer></div> : <p className="empty-inline">Add appliances to see the breakdown.</p>}
          <p className="chart-note">Estimate formula: watts × hours/day × days × quantity ÷ 1,000.</p>
        </section>

        <section className="panel simulator-panel">
          <div className="panel-heading"><div><h2>What-if simulator</h2><p>Adjust daily hours to see the backend estimate update.</p></div><SlidersHorizontal size={18} /></div>
          {appliances.map((item, index) => <label className="slider-row" key={`${item.name}-${index}`}>
            <span className="slider-name"><Zap size={15} />{item.name}</span>
            <input type="range" min="0" max="24" step="0.5" value={hours[index] ?? item.hours} onChange={(event) => setHours((current) => ({ ...current, [index]: event.target.value }))} aria-label={`${item.name} hours per day`} />
            <span className="slider-value">{Number(hours[index] ?? item.hours)}h</span>
          </label>)}
          <div className="simulation-result" aria-live="polite">
            <span>{simulationLoading ? <><LoaderCircle size={14} className="spin" /> Updating…</> : 'Updated estimate'}</span>
            <strong>{shownUnits != null ? `${formatUnits(shownUnits)} kWh` : '—'}</strong>
            <small>{shownCost != null ? formatRupees(shownCost) : 'Cost estimate not returned'}</small>
          </div>
          {simulation?.estimated_savings != null && <p className="backend-saving simulator-saving">Backend estimated savings: <strong>{formatRupees(simulation.estimated_savings)}</strong></p>}
          {simulationError && <p className="form-error" role="alert">{simulationError}</p>}
          <button type="button" className="quiet-button reset-button" onClick={reset}><RotateCcw size={14} /> Reset hours</button>
        </section>
      </div>

      <div className="page-next-actions"><button className="primary-button" type="button" onClick={() => onNavigate('insights')}>View AI insights <ArrowRight size={16} /></button><button className="quiet-button" type="button" onClick={() => onNavigate('dashboard')}>Back to dashboard</button></div>
    </main>
  )
}

export default AnalysisPage
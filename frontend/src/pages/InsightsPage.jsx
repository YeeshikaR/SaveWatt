import { ArrowRight, Heart, Lightbulb, LoaderCircle, RefreshCw, Sparkles, ThermometerSun, Zap } from 'lucide-react'
import { isDemoMode } from '../services/api.js'
import { estimateApplianceKwh, formatUnits } from '../utils/energy.js'

function InsightsPage({ appliances, recommendations, loading, error, onGenerate, onNavigate }) {
  const topConsumers = appliances.map((item) => ({
    name: item.name,
    units: estimateApplianceKwh(item),
  })).sort((first, second) => second.units - first.units).slice(0, 3)

  return (
    <main className="workspace-page insights-page">
      <div className="page-heading"><div><span className="section-label">PERSONALIZED FOR YOUR HOME</span><h1>AI energy insights</h1><p>Practical changes that balance energy use with winter comfort.</p></div><button className="secondary-button" type="button" disabled={loading} onClick={onGenerate}>{loading ? <LoaderCircle size={15} className="spin" /> : <RefreshCw size={15} />}{loading ? 'Thinking…' : 'Refresh insights'}</button></div>

      {topConsumers.length > 0 && <section className="consumer-section">
        <div className="panel-heading"><div><h2>Your top estimated consumers</h2><p>Based on the appliance details you entered</p></div><span className="estimate-tag">ESTIMATED</span></div>
        <div className="consumer-list">{topConsumers.map((item, index) => <div className="consumer-row" key={`${item.name}-${index}`}><span className="consumer-rank">0{index + 1}</span><strong>{item.name}</strong><span>{formatUnits(item.units)} kWh / month</span><div className="consumer-meter"><i style={{ width: `${Math.max(7, item.units / (topConsumers[0].units || 1) * 100)}%` }} /></div></div>)}</div>
      </section>}

      {error && <div className="inline-alert" role="alert">{error}<button className="text-action" type="button" onClick={onGenerate}>Try again <RefreshCw size={14} /></button></div>}

      {!recommendations.length ? <section className="insight-empty"><span className="insight-empty-icon"><Sparkles size={23} /></span><h2>Make your advice personal</h2><p>Generate recommendations from your verified bill and appliance list.</p><button className="primary-button" type="button" disabled={loading} onClick={onGenerate}>{loading ? 'Generating…' : 'Generate recommendations'} <ArrowRight size={16} /></button></section> : <section className="recommendation-section">
        <div className="panel-heading"><div><h2>Suggestions for your household</h2><p>Small, practical changes to try at your own pace.</p></div><span className="suggestion-count">{recommendations.length} suggestions</span></div>
        <div className="recommendation-list">{recommendations.map((item, index) => <article className="recommendation-row" key={`${item.appliance}-${index}`}>
          <span className="recommendation-icon"><Lightbulb size={18} /></span>
          <div className="recommendation-copy"><span className="recommendation-appliance">{item.appliance || 'Household'}{item.category ? ` · ${item.category}` : ''}</span><h3>{item.action || item.suggestion}</h3>{item.reason && <p>{item.reason}</p>}</div>
          {item.estimated_savings != null && <div className="recommendation-saving"><span>{isDemoMode ? 'Illustrative savings' : 'Estimated savings'}</span><strong>₹{Number(item.estimated_savings).toLocaleString('en-IN')}</strong></div>}
        </article>)}</div>
        <p className="backend-note">Savings estimates are provided by the analysis service and may vary with your usage and tariff.</p>
      </section>}

      <section className="comfort-note"><span className="comfort-icon"><ThermometerSun size={18} /></span><div><strong>Comfort is part of the plan</strong><p>Choose changes that work for your household. Keep rooms warm, use timers thoughtfully, and stop any adjustment that makes you uncomfortable.</p></div><Heart size={16} /></section>
      <div className="page-next-actions"><button className="primary-button" type="button" onClick={() => onNavigate('weekly-plan')}><Zap size={16} /> View weekly plan <ArrowRight size={16} /></button><button className="quiet-button" type="button" onClick={() => onNavigate('dashboard')}>Back to dashboard</button></div>
    </main>
  )
}

export default InsightsPage
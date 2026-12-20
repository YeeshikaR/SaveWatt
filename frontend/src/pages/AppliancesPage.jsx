import { useState } from 'react'
import { ArrowRight, Plus, Trash2, Zap } from 'lucide-react'

const emptyAppliance = () => ({ name: '', watts: '', quantity: 1, hours: '', days: 30 })

function AppliancesPage({ appliances, onSave, onNavigate }) {
  const [draft, setDraft] = useState(appliances.length ? appliances : [emptyAppliance()])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const updateAppliance = (index, key, value) => {
    setDraft((current) => current.map((item, itemIndex) => (
      itemIndex === index ? { ...item, [key]: value } : item
    )))
  }

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    const prepared = draft.map((item) => ({
      name: item.name.trim(),
      watts: Number(item.watts),
      quantity: Number(item.quantity),
      hours: Number(item.hours),
      days: Number(item.days),
    }))

    if (prepared.some((item) => !item.name || item.watts <= 0 || item.quantity < 1 || item.hours < 0 || item.hours > 24 || item.days < 1 || item.days > 31)) {
      setError('Check each appliance: wattage, quantity, and days must be valid; hours must be 0–24.')
      return
    }

    setBusy(true)
    try {
      await onSave(prepared)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      const message = requestError.message === 'Network Error'
        ? 'Cannot reach the API. Check the backend URL and CORS settings, then try again.'
        : requestError.message
      setError(detail || message || 'Could not save your appliances. Try again.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="workspace-page">
      <div className="page-heading">
        <div><span className="section-label">STEP 1 OF 3</span><h1>Add your appliances</h1><p>Start with the appliances you use most. You can edit these details later.</p></div>
        <div className="heading-mark"><Zap size={21} /></div>
      </div>
      <form className="form-stack" onSubmit={submit}>
        {draft.map((appliance, index) => (
          <section className="appliance-form-row" key={index}>
            <div className="form-row-heading"><span>Appliance {index + 1}</span>
              {draft.length > 1 && <button className="icon-button danger-button" type="button" aria-label={`Remove appliance ${index + 1}`} onClick={() => setDraft((current) => current.filter((_, itemIndex) => itemIndex !== index))}><Trash2 size={16} /></button>}
            </div>
            <div className="field-grid appliance-fields">
              <label className="field"><span>Appliance name</span><input required value={appliance.name} placeholder="e.g. Room Heater" onChange={(event) => updateAppliance(index, 'name', event.target.value)} /></label>
              <label className="field"><span>Power rating <small>watts</small></span><input required type="number" min="1" step="1" value={appliance.watts} placeholder="2000" onChange={(event) => updateAppliance(index, 'watts', event.target.value)} /></label>
              <label className="field"><span>Quantity</span><input required type="number" min="1" step="1" value={appliance.quantity} onChange={(event) => updateAppliance(index, 'quantity', event.target.value)} /></label>
              <label className="field"><span>Hours per day</span><input required type="number" min="0" max="24" step="0.5" value={appliance.hours} placeholder="4" onChange={(event) => updateAppliance(index, 'hours', event.target.value)} /></label>
              <label className="field"><span>Days used <small>default 30</small></span><input required type="number" min="1" max="31" step="1" value={appliance.days} onChange={(event) => updateAppliance(index, 'days', event.target.value)} /></label>
            </div>
          </section>
        ))}
        <button className="add-row-button" type="button" onClick={() => setDraft((current) => [...current, emptyAppliance()])}><Plus size={16} /> Add another appliance</button>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="form-actions">
          <button className="primary-button" type="submit" disabled={busy}>{busy ? 'Saving…' : 'Save and continue'} <ArrowRight size={17} /></button>
          <button className="quiet-button" type="button" onClick={() => onNavigate('dashboard')}>Back to overview</button>
        </div>
      </form>
      <aside className="form-note"><Zap size={17} /><p><strong>Usage is an estimate.</strong> Appliance estimates are kept separate from your bill’s actual meter units.</p></aside>
    </main>
  )
}

export default AppliancesPage
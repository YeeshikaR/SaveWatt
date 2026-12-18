import { useState } from 'react'
import { ArrowRight, Check, FileUp, ShieldCheck } from 'lucide-react'
import { isDemoMode, uploadBill } from '../services/api.js'

const billFields = [
  { key: 'units', label: 'Bill units', unit: 'kWh' },
  { key: 'amount', label: 'Bill amount', unit: '₹' },
  { key: 'billing_period', label: 'Billing period', unit: '' },
  { key: 'previous_reading', label: 'Previous meter reading', unit: 'kWh' },
  { key: 'current_reading', label: 'Current meter reading', unit: 'kWh' },
  { key: 'tariff', label: 'Tariff', unit: '₹ / kWh' },
]

function BillPage({ onVerified, onNavigate }) {
  const [file, setFile] = useState(null)
  const [draft, setDraft] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const chooseFile = (nextFile) => {
    setError('')
    setDraft(null)
    if (!nextFile) return
    const extension = nextFile.name.match(/\.(pdf|png|jpe?g)$/i)?.[1]?.toLowerCase()
    const expectedType = extension === 'pdf'
      ? 'application/pdf'
      : extension === 'png'
        ? 'image/png'
        : extension === 'jpg' || extension === 'jpeg'
          ? 'image/jpeg'
          : null
    if (!expectedType || nextFile.type !== expectedType) {
      setFile(null)
      setError('Choose a PDF, PNG, or JPG file with a matching file type.')
      return
    }
    setFile(nextFile)
  }

  const extractBill = async () => {
    if (!file) return
    setBusy(true)
    setError('')
    try {
      const extracted = await uploadBill(file)
      setDraft({
        ...extracted,
        storage_error: extracted.storage_error ?? '',
        units: extracted.units ?? '',
        amount: extracted.amount ?? '',
        billing_period: extracted.billing_period ?? '',
        previous_reading: extracted.previous_reading ?? '',
        current_reading: extracted.current_reading ?? '',
        tariff: extracted.tariff ?? '',
      })
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'We could not read that bill. Check the file and try again.')
    } finally {
      setBusy(false)
    }
  }

  const verifyBill = (event) => {
    event.preventDefault()
    const numericFields = ['units', 'amount', 'previous_reading', 'current_reading', 'tariff']
    if (!draft.billing_period.trim() || numericFields.some((key) => draft[key] === '' || !Number.isFinite(Number(draft[key])) || Number(draft[key]) < 0)) {
      setError('Review every field. Values must be zero or greater and the billing period is required.')
      return
    }
    onVerified({
      ...draft,
      units: Number(draft.units),
      amount: Number(draft.amount),
      previous_reading: Number(draft.previous_reading),
      current_reading: Number(draft.current_reading),
      tariff: Number(draft.tariff),
      verified: true,
    })
  }

  return (
    <main className="workspace-page">
      <div className="page-heading">
        <div><span className="section-label">STEP 2 OF 3</span><h1>Upload your electricity bill</h1><p>We’ll extract the details, then you’ll review and confirm every value.</p></div>
        <div className="heading-mark"><FileUp size={21} /></div>
      </div>

      {!draft && <section className="upload-panel">
        <label className="drop-zone" htmlFor="bill-file">
          <span className="upload-icon"><FileUp size={23} /></span>
          <strong>{file ? file.name : 'Choose a bill to upload'}</strong>
          <span>{file ? 'Ready to extract' : 'PDF or image file'}</span>
          <input id="bill-file" type="file" accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg" onChange={(event) => chooseFile(event.target.files?.[0])} />
        </label>
        <div className="upload-privacy"><ShieldCheck size={16} /> Bill files are sent securely to the configured backend.</div>
        {isDemoMode && <p className="demo-notice">Demo mode: sample extraction values will be shown for review. They are illustrative, not from your file.</p>}
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="primary-button" type="button" disabled={!file || busy} onClick={extractBill}>{busy ? 'Reading bill…' : 'Extract bill details'} <ArrowRight size={17} /></button>
      </section>}

      {draft && <form className="verification-panel" onSubmit={verifyBill}>
        <div className="verification-heading"><span className="verified-icon"><Check size={17} /></span><div><strong>Review extracted details</strong><span>{file?.name}</span></div><span className="verification-tag">EDITABLE</span></div>
        {draft.storage_error && <p className="form-error" role="alert">Bill details were extracted, but the file could not be stored: {draft.storage_error}</p>}
        {isDemoMode && <p className="demo-notice">Illustrative extraction values. Replace them with your bill’s actual details before continuing.</p>}
        <div className="field-grid verification-grid">
          {billFields.map(({ key, label, unit }) => <label className="field" key={key}><span>{label}{unit && <small>{unit}</small>}</span><input required type={key === 'billing_period' ? 'text' : 'number'} min={key === 'billing_period' ? undefined : '0'} step={key === 'units' || key === 'tariff' ? '0.01' : 'any'} value={draft[key]} onChange={(event) => setDraft((current) => ({ ...current, [key]: event.target.value }))} /></label>)}
        </div>
        {Array.isArray(draft.missing_fields) && draft.missing_fields.length > 0 && <p className="form-hint">Please fill the fields marked as missing: {draft.missing_fields.join(', ')}.</p>}
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="form-actions">
          <button className="primary-button" type="submit">Confirm details and continue <ArrowRight size={17} /></button>
          <button className="quiet-button" type="button" onClick={() => { setDraft(null); setFile(null) }}>Choose a different file</button>
        </div>
        <p className="verification-reminder"><ShieldCheck size={15} /> Continuing confirms these bill values have been reviewed by you.</p>
      </form>}

      <button className="quiet-button back-link" type="button" onClick={() => onNavigate('appliances')}>Back to appliances</button>
    </main>
  )
}

export default BillPage
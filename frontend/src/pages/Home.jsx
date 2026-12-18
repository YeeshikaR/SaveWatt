import {
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  Check,
  ChevronRight,
  Flame,
  Leaf,
  Snowflake,
  Sparkles,
  Thermometer,
  Zap,
} from 'lucide-react'

const applianceUsage = [
  { name: 'Room heater', share: 38, width: '82%', kind: 'heater', Icon: Flame },
  { name: 'Geyser', share: 25, width: '54%', kind: 'geyser', Icon: Thermometer },
  { name: 'Lighting', share: 14, width: '31%', kind: 'lights', Icon: Zap },
]

function Home({ onStart }) {
  return (
    <main>
      <section className="hero-section">
        <div className="hero-copy">
          <div className="eyebrow"><Snowflake size={15} /> A WARMER WINTER, FOR LESS</div>
          <h1>Stay warm.<br /><span>Waste less.</span></h1>
          <p className="hero-description">Know what’s driving your winter electricity bill, then make small changes that add up to real savings.</p>
          <div className="hero-actions">
            <button type="button" className="primary-button" onClick={onStart}>Get started <ArrowRight size={17} /></button>
            <a className="text-link" href="#how-it-works">See how it works <ChevronRight size={16} /></a>
          </div>
          <div className="trust-note"><span className="trust-icon"><Check size={14} /></span> Your bill stays private and in your control</div>
        </div>

        <div className="preview-wrap" aria-label="Illustrative energy overview preview">
          <div className="preview-card">
            <div className="preview-head">
              <div><span className="preview-label">YOUR WINTER SNAPSHOT</span><h2>Energy overview</h2></div>
              <span className="preview-period">ILLUSTRATIVE</span>
            </div>
            <div className="snapshot-total">
              <div>
                <span className="metric-label">Monthly bill</span>
                <strong>₹3,500</strong>
                <span className="metric-caption"><ArrowDownRight size={14} /> sample amount</span>
              </div>
              <div className="bill-icon"><Zap size={21} /></div>
            </div>
            <div className="usage-heading"><span>Estimated appliance use</span><span>Illustrative</span></div>
            {applianceUsage.map(({ name, share, width, kind, Icon }) => (
              <div className="usage-row" key={name}>
                <span className={`usage-icon ${kind}`}><Icon size={16} /></span>
                <div className="usage-details"><span>{name}</span><div className={`usage-track ${kind}`}><i style={{ width }} /></div></div>
                <strong>{share}%</strong>
              </div>
            ))}
            <div className="preview-foot"><span className="legend-dot" /> Appliance estimates are separate from meter readings</div>
          </div>
          <div className="tip-note">
            <span><Sparkles size={16} /></span>
            <div><strong>Small shifts matter</strong><p>Try a shorter heater run and track the difference.</p></div>
            <ArrowUpRight size={16} className="tip-arrow" />
          </div>
          <div className="decor-snow snow-one" aria-hidden="true"><Snowflake size={29} /></div>
          <div className="decor-snow snow-two" aria-hidden="true"><Snowflake size={17} /></div>
        </div>
      </section>

      <section className="value-strip" aria-label="PowerWarm benefits">
        <div><span className="value-icon orange"><Zap size={17} /></span><p><strong>See the whole picture</strong><span>Bill and appliance use, side by side</span></p></div>
        <div><span className="value-icon blue"><Sparkles size={17} /></span><p><strong>Get advice that fits</strong><span>Practical ideas for your home</span></p></div>
        <div><span className="value-icon green"><Leaf size={17} /></span><p><strong>Save without the chill</strong><span>Comfort-first winter changes</span></p></div>
      </section>

      <section className="how-section" id="how-it-works">
        <div className="how-intro"><span className="section-label">A CLEARER WAY TO SAVE</span><h2>From bill to better<br />habits, in a few steps.</h2></div>
        <div className="step-list">
          <div className="step-item"><span className="step-number">01</span><div><strong>Bring your bill</strong><p>Upload it, then review every extracted detail before continuing.</p></div><ArrowRight size={17} /></div>
          <div className="step-item"><span className="step-number">02</span><div><strong>Add your appliances</strong><p>Estimate household use from wattage and your daily routine.</p></div><ArrowRight size={17} /></div>
          <div className="step-item"><span className="step-number">03</span><div><strong>Make a plan that feels good</strong><p>Get clear recommendations and gentle weekly actions.</p></div><ArrowRight size={17} /></div>
        </div>
      </section>
    </main>
  )
}

export default Home
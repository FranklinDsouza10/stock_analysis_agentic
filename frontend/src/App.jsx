import { useState } from 'react'
import './App.css'

function Section({ title, children }) {
  return <div className="section">{title && <h3>{title}</h3>}{children}</div>
}

function MetricGrid({ data, excludeKeys = [] }) {
  return (
    <div className="metrics-grid">
      {Object.entries(data).filter(([k]) => !excludeKeys.includes(k)).map(([key, val]) => (
        <div key={key} className="metric">
          <span className="metric-label">{key.replace(/_/g, ' ')}</span>
          <span className="metric-value">{String(val ?? 'N/A')}</span>
        </div>
      ))}
    </div>
  )
}

function PeerTable({ peers }) {
  if (!peers?.length) return null
  const keys = Object.keys(peers[0])
  return (
    <table className="competitors-table">
      <thead><tr>{keys.map(k => <th key={k}>{k.replace(/_/g, ' ')}</th>)}</tr></thead>
      <tbody>
        {peers.map((p, i) => (
          <tr key={i}>{keys.map(k => <td key={k}>{String(p[k] ?? '')}</td>)}</tr>
        ))}
      </tbody>
    </table>
  )
}

function DetailSection({ icon, items }) {
  if (!items?.length) return null
  return (
    <div className={icon === '⚠' ? 'section red-flags' : 'section'}>
      {icon && <h3>{icon} {icon === '⚠' ? 'Risk Factors' : ''}</h3>}
      <ul>{items.map((item, i) => <li key={i}>{item}</li>)}</ul>
    </div>
  )
}

const RENDERERS = {
  'Valuation Analysis': (r) => (
    <>
      {r.multiples && <Section title="Value Multiples"><MetricGrid data={r.multiples} /></Section>}
      {r.value_estimates && <Section title="Intrinsic Value Estimates"><MetricGrid data={r.value_estimates} /></Section>}
    </>
  ),
  'Business Quality & Moat': (r) => (
    <>
      {r.moat_score !== undefined && (
        <div className="moat-badge">
          <span>Moat Score: {r.moat_score}/10</span>
          <span className="moat-label">{r.moat_assessment}</span>
        </div>
      )}
      {r.profitability_trend && <Section title="Profitability Trends"><MetricGrid data={r.profitability_trend} /></Section>}
      {r.returns_profile && <Section title="Returns Profile"><MetricGrid data={r.returns_profile} /></Section>}
      {r.consistency?.score && <Section title="Consistency"><MetricGrid data={r.consistency} excludeKeys={['revenue_growth_years', 'total_years', 'profitable_years', 'total_profit_years']} /></Section>}
    </>
  ),
  'Peer Value Comparison': (r) => (
    <>
      {r.peers && <Section title="Peer Comparison"><PeerTable peers={r.peers} /></Section>}
      {r.ranking && <Section title="Value Ranking vs Peers"><MetricGrid data={r.ranking} /></Section>}
    </>
  ),
  'Margin of Safety & Risk': (r) => (
    <>
      {r.downside_metrics && <Section title="Downside Metrics"><MetricGrid data={r.downside_metrics} /></Section>}
      {r.worst_case_value && <Section title="Worst Case Valuation"><MetricGrid data={r.worst_case_value} /></Section>}
      {r.risk_factors?.length > 0 && <DetailSection icon="⚠" items={r.risk_factors} />}
    </>
  ),
  'Capital Allocation': (r) => (
    <>
      {r.buyback_analysis && Object.keys(r.buyback_analysis).length && <Section title="Buyback Activity"><MetricGrid data={r.buyback_analysis} /></Section>}
      {r.dividend_analysis && Object.keys(r.dividend_analysis).length && <Section title="Dividend Analysis"><MetricGrid data={r.dividend_analysis} /></Section>}
      {r.debt_management && Object.keys(r.debt_management).length && <Section title="Debt Management"><MetricGrid data={r.debt_management} /></Section>}
      {r.reinvestment && Object.keys(r.reinvestment).length && <Section title="Reinvestment"><MetricGrid data={r.reinvestment} /></Section>}
      {r.allocation_score && <p className="score-tag">{r.allocation_score}</p>}
    </>
  ),
  'Financial Health Deep Dive': (r) => (
    <>
      {r.owner_earnings && <Section title="Owner Earnings (Buffett)"><MetricGrid data={r.owner_earnings} /></Section>}
      {r.earnings_quality && <Section title="Earnings Quality"><MetricGrid data={r.earnings_quality} /></Section>}
      {r.balance_sheet_strength && <Section title="Balance Sheet"><MetricGrid data={r.balance_sheet_strength} /></Section>}
      {r.altman_z_score && <Section title="Altman Z-Score"><MetricGrid data={r.altman_z_score} /></Section>}
      {r.overall_health && <p className="verdict">Overall health: <strong>{r.overall_health}</strong> (score: {r.health_score}/10)</p>}
    </>
  ),
}

function AnalysisCard({ result }) {
  const render = RENDERERS[result.agent]
  return (
    <div className="card">
      <div className="card-header">
        <h2>{result.agent}</h2>
      </div>
      <div className="card-body">
        <p className="summary">{result.summary}</p>
        {result.error ? (
          <p className="error-inline">Analysis unavailable: {result.error}</p>
        ) : (
          <>
            {render ? render(result) : null}
            {result.verdict && <p className="verdict">{result.verdict}</p>}
          </>
        )}
      </div>
    </div>
  )
}

export default function App() {
  const [stockName, setStockName] = useState('')
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(e) {
    e.preventDefault()
    if (!stockName.trim()) return
    setLoading(true)
    setError('')
    setResults(null)
    try {
      const controller = new AbortController()
      const timeout = setTimeout(() => controller.abort(), 60000)
      const res = await fetch(`/api/analyze?stock_name=${encodeURIComponent(stockName)}`, {
        signal: controller.signal,
      })
      clearTimeout(timeout)
      if (!res.ok) {
        const errBody = await res.json().catch(() => ({}))
        throw new Error(errBody.detail || `Request failed: ${res.statusText}`)
      }
      const data = await res.json()
      setResults(data)
    } catch (err) {
      setError(err.name === 'AbortError' ? 'Request timed out after 60s. The stock may not exist.' : err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <header className="header">
        <h1>Value Stock Analysis</h1>
        <p>Enter a ticker to run 6 value-investor analysis agents in parallel</p>
      </header>

      <form className="search-form" onSubmit={handleSubmit}>
        <input
          type="text"
          value={stockName}
          onChange={e => setStockName(e.target.value)}
          placeholder="e.g. AAPL, BRK.B, MSFT, GOOGL"
          className="search-input"
        />
        <button type="submit" className="search-button" disabled={loading}>
          {loading ? 'Analyzing...' : 'Analyze'}
        </button>
      </form>

      {error && <div className="error">{error}</div>}

      {loading && (
        <div className="loading-grid">
          {['Valuation Analysis', 'Business Quality & Moat', 'Peer Value Comparison', 'Margin of Safety & Risk', 'Capital Allocation', 'Financial Health Deep Dive'].map((name) => (
            <div key={name} className="card loading-card">
              <div className="card-header"><h2>{name}</h2></div>
              <div className="card-body">
                <div className="skeleton-line" />
                <div className="skeleton-line" />
                <div className="skeleton-line short" />
              </div>
            </div>
          ))}
        </div>
      )}

      {results && (
        <div className="results">
          <h2 className="results-title">Analysis for {results.stock_name}</h2>
          {results.errors?.length > 0 && (
            <div className="error">Some agents had errors: {results.errors.join('; ')}</div>
          )}
          <div className="results-grid">
            {results.results.map((r, i) => (
              <AnalysisCard key={i} result={r} />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

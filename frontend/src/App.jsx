import { useState } from 'react'
import './App.css'

function AnalysisCard({ result }) {
  return (
    <div className="card">
      <div className="card-header">
        <h2>{result.agent}</h2>
        {result.sector && (
          <span className="card-subtitle">{result.sector}{result.industry ? ` > ${result.industry}` : ''}</span>
        )}
      </div>
      <div className="card-body">
        <p className="summary">{result.summary}</p>

        {result.metrics && (
          <div className="metrics-grid">
            {Object.entries(result.metrics).map(([key, val]) => (
              <div key={key} className="metric">
                <span className="metric-label">{key.replace(/_/g, ' ')}</span>
                <span className="metric-value">{String(val)}</span>
              </div>
            ))}
          </div>
        )}

        {result.developments && (
          <div className="section">
            <h3>Recent News ({result.developments.length} items)</h3>
            {result.sentiment && (
              <span className={`sentiment-tag ${result.sentiment}`}>{result.sentiment}</span>
            )}
            <ul className="developments-list">
              {result.developments.map((d, i) => (
                <li key={i}>
                  <a href={d.link} target="_blank" rel="noopener noreferrer" className="news-link">
                    {d.title}
                  </a>
                  {d.publisher && <span className="news-publisher"> — {d.publisher}</span>}
                  {d.related && <span className="news-related"> [{d.related}]</span>}
                </li>
              ))}
            </ul>
          </div>
        )}

        {result.trends && (
          <div className="section">
            <h3>Key Trends</h3>
            <ul>{result.trends.map((t, i) => <li key={i}>{t}</li>)}</ul>
          </div>
        )}

        {result.sector_metrics && Object.keys(result.sector_metrics).length > 0 && (
          <div className="section">
            <h3>Sector Averages (sample of {result.peer_count} peers)</h3>
            <div className="metrics-grid">
              {Object.entries(result.sector_metrics).map(([k, v]) => (
                <div key={k} className="metric">
                  <span className="metric-label">{k.replace(/_/g, ' ')}</span>
                  <span className="metric-value">{String(v)}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {result.competitors && (
          <div className="section">
            <h3>Peer Comparison</h3>
            <table className="competitors-table">
              <thead>
                <tr>
                  <th>Ticker</th>
                  <th>Name</th>
                  <th>Mkt Cap</th>
                  <th>P/E</th>
                  <th>Rev Growth</th>
                  <th>Profit Margin</th>
                </tr>
              </thead>
              <tbody>
                {result.competitors.map((c, i) => (
                  <tr key={i}>
                    <td><strong>{c.ticker}</strong></td>
                    <td>{c.name}</td>
                    <td>{c.market_cap}</td>
                    <td>{c.pe_ratio}</td>
                    <td>{c.revenue_growth}</td>
                    <td>{c.profit_margin}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {result.projections && (
          <div className="section">
            <h3>Projections & Targets</h3>
            <div className="metrics-grid">
              {Object.entries(result.projections).map(([key, val]) => (
                <div key={key} className="metric">
                  <span className="metric-label">{key.replace(/_/g, ' ')}</span>
                  <span className="metric-value">{String(val)}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {result.analyst_ratings && Object.keys(result.analyst_ratings).length > 0 && (
          <div className="section">
            <h3>Analyst Ratings Breakdown</h3>
            <div className="metrics-grid">
              {Object.entries(result.analyst_ratings).map(([k, v]) => (
                <div key={k} className="metric">
                  <span className="metric-label">{k.replace(/_/g, ' ')}</span>
                  <span className="metric-value">{String(v)}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {result.financial_health && (
          <div className="section">
            <h3>Financial Health Breakdown</h3>
            {Object.entries(result.financial_health).map(([category, data]) => (
              <details key={category} className="financial-section">
                <summary className="financial-summary">{category.replace(/_/g, ' ')} — {data.assessment}</summary>
                <div className="metrics-grid">
                  {Object.entries(data).filter(([k]) => k !== 'assessment').map(([k, v]) => (
                    <div key={k} className="metric">
                      <span className="metric-label">{k.replace(/_/g, ' ')}</span>
                      <span className="metric-value">{String(v)}</span>
                    </div>
                  ))}
                </div>
              </details>
            ))}
          </div>
        )}

        {result.red_flags && result.red_flags.length > 0 && (
          <div className="section red-flags">
            <h3>⚠ Red Flags</h3>
            <ul>{result.red_flags.map((f, i) => <li key={i} className="flag-item">{f}</li>)}</ul>
          </div>
        )}
        {result.red_flags && result.red_flags.length === 0 && (
          <p className="safe">No red flags identified</p>
        )}

        {result.catalysts && (
          <div className="section">
            <h3>Catalysts</h3>
            <ul>{result.catalysts.map((c, i) => <li key={i}>{c}</li>)}</ul>
          </div>
        )}

        {result.risks && (
          <div className="section">
            <h3>Risks</h3>
            <ul>{result.risks.map((r, i) => <li key={i}>{r}</li>)}</ul>
          </div>
        )}

        {result.verdict && <p className="verdict">{result.verdict}</p>}
        {result.positioning && <p className="verdict">{result.positioning}</p>}
        {result.outlook && <p className="verdict">{result.outlook}</p>}

        {result.recommendation && (
          <div className="recommendation">
            <span className={`badge ${result.recommendation.toLowerCase()}`}>
              {result.recommendation}
            </span>
            {result.conviction && <span className="conviction">Conviction: {result.conviction}</span>}
          </div>
        )}

        {result.overall_health && (
          <p className="verdict">Overall health: <strong>{result.overall_health}</strong></p>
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
        <h1>Stock Analysis Agents</h1>
        <p>Enter a stock name to run 6 analysis agents in parallel</p>
      </header>

      <form className="search-form" onSubmit={handleSubmit}>
        <input
          type="text"
          value={stockName}
          onChange={e => setStockName(e.target.value)}
          placeholder="e.g. AAPL, TSLA, MSFT, or any company name"
          className="search-input"
        />
        <button type="submit" className="search-button" disabled={loading}>
          {loading ? 'Analyzing...' : 'Analyze'}
        </button>
      </form>

      {error && <div className="error">{error}</div>}

      {loading && (
        <div className="loading-grid">
          {['Fundamental Analysis', 'Recent Developments', 'Sector Outlook', 'Competitor Benchmarking', 'Future Outlook', 'Financial Due Diligence'].map((name) => (
            <div key={name} className="card loading-card">
              <div className="card-header">
                <h2>{name}</h2>
              </div>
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

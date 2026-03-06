import { useState } from 'react'
import './App.css'

const API_BASE = import.meta.env.VITE_API_URL || ''

function App() {
  const [company, setCompany] = useState('')
  const [designation, setDesignation] = useState('')
  const [useAgentic, setUseAgentic] = useState(false)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setResult(null)
    setLoading(true)
    const endpoint = useAgentic ? `${API_BASE}/api/find-agentic` : `${API_BASE}/api/find`
    try {
      const res = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ company: company.trim(), designation: designation.trim() }),
      })
      const data = await res.json()
      if (!res.ok) {
        setError(data.message || 'Request failed')
        return
      }
      setResult(data)
    } catch (err) {
      setError(err.message || 'Network error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <header className="header">
        <h1>Valid Person Finder Tool</h1>
        <p className="tagline">Find the name of a person by company and designation</p>
      </header>

      <form onSubmit={handleSubmit} className="form">
        <div className="field">
          <label htmlFor="company">Company name</label>
          <input
            id="company"
            type="text"
            placeholder="e.g. Facebook, Microsoft"
            value={company}
            onChange={(e) => setCompany(e.target.value)}
            disabled={loading}
          />
        </div>
        <div className="field">
          <label htmlFor="designation">Designation</label>
          <input
            id="designation"
            type="text"
            placeholder="e.g. CEO, Chief Executive Officer"
            value={designation}
            onChange={(e) => setDesignation(e.target.value)}
            disabled={loading}
          />
        </div>
        <div className="field checkbox-field">
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={useAgentic}
              onChange={(e) => setUseAgentic(e.target.checked)}
              disabled={loading}
            />
            Use agentic search (CrewAI: Researcher → Validator → Reporter)
          </label>
        </div>
        <button type="submit" className="submit" disabled={loading}>
          {loading ? (useAgentic ? 'Agentic search…' : 'Searching…') : 'Search'}
        </button>
      </form>

      {error && (
        <div className="message error" role="alert">
          {error}
        </div>
      )}

      {result && !error && (
        <section className="result" aria-live="polite">
          <h2>Result {result.agentic && <span className="badge agentic-badge">Agentic</span>}</h2>
          {result.found ? (
            <div className="result-card success">
              <div className="name">
                {result.first_name} {result.last_name}
              </div>
              <dl className="details">
                <dt>Current title</dt>
                <dd>{result.current_title}</dd>
                <dt>Confidence</dt>
                <dd>{Math.round((result.confidence_score ?? 0) * 100)}%</dd>
                {result.source_url && (
                  <>
                    <dt>Source</dt>
                    <dd>
                      <a href={result.source_url} target="_blank" rel="noopener noreferrer">
                        {result.source_url}
                      </a>
                    </dd>
                  </>
                )}
                {result.source_count > 1 && (
                  <>
                    <dt>Cross-validated</dt>
                    <dd>{result.source_count} sources</dd>
                  </>
                )}
              </dl>
              {result.message && <p className="result-message">{result.message}</p>}
            </div>
          ) : (
            <div className="result-card no-result">
              <p>No person could be found for this company and designation.</p>
              {result.message && <p className="result-message">{result.message}</p>}
            </div>
          )}
        </section>
      )}
    </div>
  )
}

export default App

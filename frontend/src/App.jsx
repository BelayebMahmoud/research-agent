import { useState, useRef } from 'react'
import ReactMarkdown from 'react-markdown'
import './App.css'

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

const STEP_ICONS = {
  start:     '>>',
  searching: '[S]',
  result:    '[R]',
  writing:   '[W]',
  emailing:  '[E]',
  complete:  '[DONE]',
  error:     '[ERR]',
}

export default function App() {
  const [topic, setTopic]   = useState('')
  const [email, setEmail]   = useState('')
  const [phase, setPhase]   = useState('input')   // input | running | complete
  const [steps, setSteps]   = useState([])
  const [report, setReport] = useState('')
  const [meta,   setMeta]   = useState(null)
  const esRef = useRef(null)

  function startResearch() {
    if (!topic.trim()) return

    setPhase('running')
    setSteps([])
    setReport('')
    setMeta(null)

    const params = new URLSearchParams({ topic })
    if (email.trim()) params.append('email', email.trim())

    const es = new EventSource(`${API_BASE}/research/stream?${params}`)
    esRef.current = es

    es.onmessage = (e) => {
      const data = JSON.parse(e.data)

      setSteps(prev => [...prev, data])

      if (data.type === 'complete') {
        setReport(data.content)
        setMeta(data.meta || null)
        setPhase('complete')
        es.close()
      }

      if (data.type === 'error') {
        setPhase('complete')
        es.close()
      }
    }

    es.onerror = () => {
      setSteps(prev => [...prev, { type: 'error', content: 'Connection lost.' }])
      setPhase('complete')
      es.close()
    }
  }

  function reset() {
    esRef.current?.close()
    setPhase('input')
    setSteps([])
    setReport('')
    setMeta(null)
  }

  function downloadReport() {
    const blob = new Blob([report], { type: 'text/markdown' })
    const url  = URL.createObjectURL(blob)
    const a    = document.createElement('a')
    a.href     = url
    a.download = `research-${topic.slice(0, 40).replace(/\s+/g, '-')}.md`
    a.click()
    URL.revokeObjectURL(url)
  }

  // ---- INPUT PHASE ----
  if (phase === 'input') return (
    <div className="container">
      <h1>Research Agent</h1>
      <p className="subtitle">Autonomous multi-step research powered by LangGraph</p>
      <div className="card">
        <label>Research topic</label>
        <input
          type="text"
          placeholder="e.g. Agentic AI trends 2025"
          value={topic}
          onChange={e => setTopic(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && startResearch()}
          autoFocus
        />
        <label>Email (optional — receive the report)</label>
        <input
          type="email"
          placeholder="you@example.com"
          value={email}
          onChange={e => setEmail(e.target.value)}
        />
        <button onClick={startResearch} disabled={!topic.trim()}>
          Start Research
        </button>
        <p className="hint">Estimated time: 30-90 seconds</p>
      </div>
    </div>
  )

  // ---- RUNNING PHASE ----
  if (phase === 'running') return (
    <div className="container">
      <h1>Researching...</h1>
      <p className="subtitle">{topic}</p>
      <div className="card feed">
        {steps.map((s, i) => (
          <div key={i} className={`step step-${s.type}`}>
            <span className="step-icon">{STEP_ICONS[s.type] ?? '  '}</span>
            <span className="step-content">{s.content}</span>
          </div>
        ))}
        <div className="spinner" />
      </div>
    </div>
  )

  // ---- COMPLETE PHASE ----
  return (
    <div className="container">
      <div className="report-header">
        <h1>Research Complete</h1>
        {meta && (
          <p className="subtitle">
            {meta.iterations} iterations &middot; {meta.searches_performed} searches
            {meta.email_sent ? ' - report emailed' : ''}
          </p>
        )}
        <div className="report-actions">
          {report && <button onClick={downloadReport}>Download .md</button>}
          <button className="secondary" onClick={reset}>Research Another Topic</button>
        </div>
      </div>

      {report ? (
        <div className="card report">
          <ReactMarkdown>{report}</ReactMarkdown>
        </div>
      ) : (
        <div className="card feed">
          {steps.map((s, i) => (
            <div key={i} className={`step step-${s.type}`}>
              <span className="step-icon">{STEP_ICONS[s.type] ?? '  '}</span>
              <span className="step-content">{s.content}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

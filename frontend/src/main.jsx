import { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './styles.css';

const API = '/api';
const title = (key) => key.replaceAll('_', ' ').replace(/\b\w/g, c => c.toUpperCase());

function App() {
  const [scan, setScan] = useState(null);
  const [loading, setLoading] = useState(false);
  const [question, setQuestion] = useState('What was our revenue last month?');
  const [answer, setAnswer] = useState(null);
  const [error, setError] = useState('');
  const [externalUrl, setExternalUrl] = useState('');

  async function runScan(url = '') {
    setLoading(true); setError(''); setAnswer(null);
    try {
      const response = await fetch(`${API}/scans`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ database_url: url || null }) });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || 'Scan failed');
      setScan(body);
    } catch (err) { setError(err.message); } finally { setLoading(false); }
  }

  async function ask(event) {
    event.preventDefault();
    if (!scan) return;
    setLoading(true); setError('');
    try {
      const response = await fetch(`${API}/questions`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ scan_id: scan.id, question }) });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || 'Could not analyze question');
      setAnswer(body);
    } catch (err) { setError(err.message); } finally { setLoading(false); }
  }

  useEffect(() => { runScan(); }, []);
  const metrics = scan?.readiness.metrics || {};

  return <main>
    <header><div><span className="eyebrow">DATA QUALITY & CONTEXT AGENT</span><h1>Data<span>Doctor</span></h1></div><button className="secondary" onClick={() => runScan()} disabled={loading}>↻ Re-scan demo</button></header>
    <section className="intro"><div><h2>Can an AI safely use this database?</h2><p>Scan an e-commerce database, identify trust gaps, and see the evidence behind every answer.</p></div><div className="connect"><input value={externalUrl} onChange={e => setExternalUrl(e.target.value)} placeholder="Optional read-only PostgreSQL URL" /><button onClick={() => runScan(externalUrl)} disabled={loading || !externalUrl}>Scan database</button></div></section>
    {error && <div className="error">{error}</div>}
    {!scan ? <div className="loading">Inspecting your data model…</div> : <>
      <section className="overview"><div className="readiness"><span>AI READINESS</span><strong>{scan.readiness.score}<small>/100</small></strong><p>{scan.readiness.score >= 80 ? 'Usable with documented caveats' : 'Needs context before AI use'}</p></div><div className="health"><h3>Data health</h3><div className="metrics">{Object.entries(metrics).map(([key, value]) => <div key={key}><strong>{value}</strong><span>{title(key)}</span></div>)}</div></div></section>
      <section className="two-col">
        <div className="panel"><div className="panel-head"><h3>Trust findings</h3><span>{scan.findings.length} detected</span></div>{scan.findings.map((finding, i) => <article className={`finding ${finding.severity}`} key={i}><b>{finding.severity}</b><div><h4>{finding.subject}</h4><p>{finding.evidence}</p><small>{finding.recommendation}</small></div></article>)}</div>
        <div className="panel"><div className="panel-head"><h3>Relationships discovered</h3><span>{scan.relationships.length} links</span></div>{scan.relationships.map((relation, i) => <article className="relation" key={i}><code>{relation.from}</code><span>→</span><code>{relation.to}</code><p>{relation.meaning}</p></article>)}</div>
      </section>
      <section className="ask panel"><div className="panel-head"><div><h3>Ask your data</h3><p>Answers include SQL, business context, warnings, and confidence.</p></div></div><form onSubmit={ask}><input value={question} onChange={e => setQuestion(e.target.value)} aria-label="Question" /><button disabled={loading}>Ask</button></form>{answer && <Answer answer={answer} />}</section>
      <section className="panel schema"><div className="panel-head"><h3>Generated business context</h3><span>inferred transparently</span></div>{scan.context.map(table => <details key={table.table}><summary><b>{table.table}</b><span>{table.description}</span></summary>{table.columns.map(column => <div className="column" key={column.name}><code>{column.name}</code><p>{column.description}</p><small>{column.source}</small></div>)}</details>)}</section>
    </>}
  </main>;
}

function Answer({ answer }) {
  return <div className="answer"><div className="verdict"><span>{answer.verdict}</span><strong>{answer.confidence}% confidence</strong></div><h3>{answer.answer}</h3>{answer.llm_explanation && <p className="model-note"><b>AI explanation:</b> {answer.llm_explanation}</p>}{answer.suggested_definition && <p className="definition">Suggested definition: <b>{answer.suggested_definition}</b></p>}{answer.sql && <><h4>Proposed read-only SQL</h4><pre>{answer.sql}</pre></>}<div className="evidence"><div><h4>Context used</h4><ul>{answer.context_used.map(item => <li key={item}>{item}</li>)}</ul></div><div><h4>Warnings</h4><ul>{answer.warnings.map(item => <li key={item}>{item}</li>)}</ul></div></div></div>;
}

createRoot(document.getElementById('root')).render(<App />);

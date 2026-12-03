import { useCallback, useEffect, useMemo, useState } from 'react';

const TARGET_TYPES = ['supported', 'in_between', 'contradicted', 'off_topic'];
const CASE_ORDER = ['supported', 'not_supported', 'in_between', 'contradicted_number', 'contradicted_polarity', 'off_topic'];

const SUITE_META = {
  ecommerce_returns: { icon: '↩', eyebrow: 'CUSTOMER POLICY' },
  saas_sla: { icon: '◷', eyebrow: 'SERVICE AGREEMENT' },
  remote_work: { icon: '⌂', eyebrow: 'PEOPLE & EQUIPMENT' },
};

const VERDICT_META = {
  SUPPORTED: { label: 'Supported', className: 'supported', symbol: '✓' },
  CONTRADICTED: { label: 'Contradicted', className: 'contradicted', symbol: '!' },
  UNSUPPORTED: { label: 'Unsupported', className: 'unsupported', symbol: '?' },
  OFF_TOPIC: { label: 'Off topic', className: 'off-topic', symbol: '↗' },
};

function formatCaseName(value) {
  return value.replaceAll('_', ' ');
}

function Icon({ name, size = 16 }) {
  const common = { width: size, height: size, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 1.8, strokeLinecap: 'round', strokeLinejoin: 'round', 'aria-hidden': true };
  if (name === 'spark') return <svg {...common}><path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z" /><path d="m19 16 .8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16Z" /></svg>;
  if (name === 'arrow') return <svg {...common}><path d="M5 12h14M13 6l6 6-6 6" /></svg>;
  if (name === 'refresh') return <svg {...common}><path d="M20 7v5h-5M4 17v-5h5" /><path d="M5.6 9A7 7 0 0 1 18 6l2 2M4 16l2 2a7 7 0 0 0 12.4-3" /></svg>;
  if (name === 'plus') return <svg {...common}><path d="M12 5v14M5 12h14" /></svg>;
  if (name === 'close') return <svg {...common}><path d="m6 6 12 12M18 6 6 18" /></svg>;
  if (name === 'document') return <svg {...common}><path d="M7 3h7l5 5v13H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z" /><path d="M14 3v5h5M9 13h6M9 17h6" /></svg>;
  return null;
}

function StatusPill({ verdict }) {
  const meta = VERDICT_META[verdict] || VERDICT_META.UNSUPPORTED;
  return <span className={`status-pill ${meta.className}`}><span className="status-symbol">{meta.symbol}</span>{meta.label}</span>;
}

function EvidenceText({ reference, evidence, verdict }) {
  if (!reference) return <span className="empty-evidence">No reference text loaded.</span>;
  if (!evidence || !Number.isInteger(evidence.start) || !Number.isInteger(evidence.end) || evidence.start === evidence.end) {
    return <span className="empty-evidence">No matching evidence span found in the reference.</span>;
  }
  const start = Math.max(0, Math.min(evidence.start, reference.length));
  const end = Math.max(start, Math.min(evidence.end, reference.length));
  return <>{reference.slice(0, start)}<mark className={`evidence-mark ${VERDICT_META[verdict]?.className || 'unsupported'}`}>{reference.slice(start, end)}</mark>{reference.slice(end)}</>;
}

export default function App() {
  const [suites, setSuites] = useState({});
  const [okfBundle, setOkfBundle] = useState(null);
  const [suiteId, setSuiteId] = useState('ecommerce_returns');
  const [referenceText, setReferenceText] = useState('');
  const [requiredFacts, setRequiredFacts] = useState([]);
  const [aiAnswer, setAiAnswer] = useState('');
  const [result, setResult] = useState(null);
  const [selectedClaim, setSelectedClaim] = useState(0);
  const [newFact, setNewFact] = useState('');
  const [targetType, setTargetType] = useState('in_between');
  const [generationSource, setGenerationSource] = useState('');
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');

  const suite = suites[suiteId];
  const selectedClaimResult = result?.claims?.[selectedClaim];
  const presentFacts = new Set(result?.present_facts || []);
  const counts = useMemo(() => {
    const claims = result?.claims || [];
    return claims.reduce((total, claim) => {
      total[claim.verdict] = (total[claim.verdict] || 0) + 1;
      return total;
    }, {});
  }, [result]);
  const supportedCount = counts.SUPPORTED || 0;
  const totalClaims = result?.claims?.length || 0;
  const faithfulness = totalClaims ? Math.round((supportedCount / totalClaims) * 100) : 0;

  const verifyAnswer = useCallback(async (answer = aiAnswer) => {
    if (!referenceText.trim()) {
      setError('Add a reference policy before running the check.');
      return;
    }
    setBusy('verify');
    setError('');
    setGenerationSource('');
    try {
      const response = await fetch('/api/check', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          reference_text: referenceText,
          ai_answer: answer,
          required_facts: requiredFacts,
          source_id: suite?.source_id || suite?.id || null,
          source_title: suite?.title || null,
          source_domain: suite?.domain || null,
          source_trust: suite?.trust || null,
        }),
      });
      if (!response.ok) throw new Error(`Check failed (${response.status}).`);
      const data = await response.json();
      setResult(data);
      setSelectedClaim(0);
    } catch (cause) {
      setError(cause.message || 'Could not reach the grounding API. Is the backend running?');
    } finally {
      setBusy('');
    }
  }, [aiAnswer, referenceText, requiredFacts, suite]);

  useEffect(() => {
    let active = true;
    Promise.all([
      fetch('/api/suites').then((response) => {
        if (!response.ok) throw new Error(`Could not load policy suites (${response.status}).`);
        return response.json();
      }),
      fetch('/api/okf-bundle').then((response) => {
        if (!response.ok) throw new Error(`Could not load OKF bundle metadata (${response.status}).`);
        return response.json();
      }),
    ])
      .then(([suiteData, bundleData]) => {
        if (!active) return;
        setSuites(suiteData);
        setOkfBundle(bundleData);
        const initial = suiteData.ecommerce_returns || Object.values(suiteData)[0];
        if (initial) {
          setSuiteId(initial.id);
          setReferenceText(initial.reference_text);
          setRequiredFacts(initial.required_facts || []);
        }
      })
      .catch((cause) => active && setError(cause.message || 'Could not load policy suites.'));
    return () => { active = false; };
  }, []);

  function changeSuite(nextId) {
    const next = suites[nextId];
    if (!next) return;
    setSuiteId(nextId);
    setReferenceText(next.reference_text);
    setRequiredFacts(next.required_facts || []);
    setAiAnswer('');
    setResult(null);
    setGenerationSource('');
    setError('');
    setSelectedClaim(0);
  }

  async function generateCase() {
    if (!referenceText.trim()) {
      setError('Add a reference policy before generating a test case.');
      return;
    }
    setBusy('generate');
    setError('');
    try {
      const response = await fetch('/api/generate-case', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reference_text: referenceText, target_type: targetType }),
      });
      if (!response.ok) throw new Error(`Generation failed (${response.status}).`);
      const generated = await response.json();
      setAiAnswer(generated.ai_answer);
      setGenerationSource(generated.source);
      await verifyAnswer(generated.ai_answer);
      setGenerationSource(generated.source);
    } catch (cause) {
      setError(cause.message || 'Could not generate a test case.');
      setBusy('');
    }
  }

  async function loadPreset(caseName) {
    const caseData = suite?.cases?.[caseName];
    if (!caseData) return;
    setAiAnswer(caseData.answer);
    setGenerationSource('');
    await verifyAnswer(caseData.answer);
  }

  function addFact(event) {
    event.preventDefault();
    const fact = newFact.trim();
    if (!fact) return;
    setRequiredFacts((current) => [...current, fact]);
    setNewFact('');
  }

  function removeFact(index) {
    setRequiredFacts((current) => current.filter((_, itemIndex) => itemIndex !== index));
    setResult(null);
  }

  const status = result?.overall_status || 'READY';
  const statusClass = status.toLowerCase().replaceAll('_', '-');
  const suiteMeta = SUITE_META[suiteId] || { icon: '◇', eyebrow: 'POLICY SUITE' };
  const presetNames = Object.keys(suite?.cases || {});
  const linkedCases = (suite?.links || []).map((link) => {
    const fileName = link.split('/').pop();
    const concept = okfBundle?.cases?.find((item) => item.path === fileName);
    const suiteCase = Object.entries(suite?.cases || {}).find(([, item]) => item.id === concept?.id);
    return concept && suiteCase ? { ...concept, caseName: suiteCase[0] } : null;
  }).filter(Boolean);
  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#top" aria-label="Grounded Check home">
          <span className="brand-mark"><Icon name="spark" size={20} /></span>
          <span className="brand-copy"><strong>grounded<span>.</span></strong><small>CHECK STUDIO</small></span>
        </a>
        <div className="topbar-right">
          <span className="engine-indicator"><span className="pulse-dot" /> DETERMINISTIC ENGINE</span>
          <a className="github-link" href="https://github.com" target="_blank" rel="noreferrer">Built for careful answers <span>↗</span></a>
        </div>
      </header>

      <main className="workspace" id="top">
        <section className="intro-row">
          <div>
            <div className="eyebrow"><span className="eyebrow-rule" /> POLICY EVIDENCE WORKBENCH</div>
            <h1>Grounded, <em>or not?</em></h1>
            <p className="intro-copy">Trace every answer claim back to the policy. See what holds up, what doesn’t, and exactly where the evidence lives.</p>
          </div>
          <div className="suite-control">
            <label htmlFor="suite-select">ACTIVE POLICY SUITE</label>
            <div className="select-wrap">
              <span className="suite-icon">{suiteMeta.icon}</span>
              <select id="suite-select" value={suiteId} onChange={(event) => changeSuite(event.target.value)} disabled={!Object.keys(suites).length}>
                {Object.values(suites).map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
              </select>
              <span className="select-chevron">⌄</span>
            </div>
            {suite && <div className="suite-trust-row">
              <span className={`trust-badge trust-${suite.trust}`}><span className="trust-symbol">{suite.trust === 'authoritative' ? '✓' : suite.trust === 'internal_guideline' ? '◆' : '!'}</span>{formatCaseName(suite.trust)}</span>
              <span className="okf-version-chip">OKF v0.3</span>
            </div>}
          </div>
        </section>

        <section className="presets-row" aria-label="Example cases">
          <span className="presets-label">TRY A CASE</span>
          <div className="preset-list">
            {presetNames.map((name) => (
              <button className="preset-pill" key={name} onClick={() => loadPreset(name)} disabled={Boolean(busy)}>
                <span className="preset-dot" />{formatCaseName(name)}
              </button>
            ))}
          </div>
          <span className="preset-hint">Loads an example and checks it</span>
        </section>

        <section className="generator-bar">
          <div className="generator-icon"><Icon name="spark" size={18} /></div>
          <div className="generator-copy"><strong>Generate a test case</strong><span>Try a new answer against this policy</span></div>
          <div className="generator-controls">
            <label className="visually-hidden" htmlFor="target-type">Target verdict</label>
            <select id="target-type" value={targetType} onChange={(event) => setTargetType(event.target.value)} disabled={Boolean(busy)}>
              {TARGET_TYPES.map((item) => <option key={item} value={item}>{formatCaseName(item)}</option>)}
            </select>
            <button className="generate-button" onClick={generateCase} disabled={Boolean(busy)}>
              {busy === 'generate' ? <span className="spinner" /> : <Icon name="spark" size={15} />}
              Generate answer
            </button>
          </div>
          {generationSource && <span className={`source-badge ${generationSource}`}>{generationSource === 'llm' ? '✦ LLM generated' : '◈ Offline fallback'}</span>}
        </section>

        {error && <div className="error-banner" role="alert"><span>!</span>{error}<button onClick={() => setError('')} aria-label="Dismiss error"><Icon name="close" size={15} /></button></div>}

        <div className="studio-grid">
          <section className="panel reference-panel">
            <div className="panel-heading">
              <div className="panel-title-group">
                <span className="panel-icon reference-icon"><Icon name="document" size={17} /></span>
                <div><div className="panel-kicker">{suiteMeta.eyebrow}</div><h2>Reference document</h2></div>
              </div>
              <span className="editable-tag"><span /> EDITABLE</span>
            </div>
            <div className="okf-metadata-block">
              <div className="okf-meta-chips">
                <span className="okf-meta-chip"><span>DOMAIN</span>{suite?.domain || '—'}</span>
                <span className="okf-meta-chip"><span>VERIFIED</span>{suite?.verified?.slice(0, 10) || '—'}</span>
                <span className="okf-meta-chip bundle-count-chip"><span>OKF BUNDLE</span>{okfBundle ? `${okfBundle.total_policies} policies · ${okfBundle.total_cases} cases` : 'Loading…'}</span>
              </div>
              <div className="okf-graph-row">
                <span className="okf-graph-label">POLICY GRAPH</span>
                <div className="okf-graph-links">
                  {Object.values(suites).map((item) => <button key={item.id} type="button" className={`okf-graph-link ${item.id === suiteId ? 'active' : ''}`} onClick={() => changeSuite(item.id)} title={`Open ${item.title}`}>
                    <span className="graph-link-dot" />{item.title}
                  </button>)}
                </div>
              </div>
              {linkedCases.length > 0 && <div className="okf-graph-row linked-case-row">
                <span className="okf-graph-label">LINKED CASES</span>
                <div className="okf-graph-links">
                  {linkedCases.map((item) => <button key={item.id} type="button" className="okf-graph-link case-link" onClick={() => loadPreset(item.caseName)} disabled={Boolean(busy)} title={item.title}>
                    <span className="graph-link-dot" />{item.title}
                  </button>)}
                </div>
              </div>}
            </div>
            <div className="document-label-row"><span>POLICY TEXT</span><span>{referenceText.length} characters</span></div>
            <textarea className="reference-editor" value={referenceText} onChange={(event) => { setReferenceText(event.target.value); setResult(null); }} aria-label="Reference policy document" spellCheck="false" />

            <div className="evidence-view">
              <div className="subsection-heading"><div><span className="mini-rule" /> EVIDENCE VIEW</div><span>{selectedClaimResult ? 'CLAIM HIGHLIGHT' : 'SELECT A CLAIM'}</span></div>
              <div className="evidence-document" aria-live="polite">
                <EvidenceText reference={referenceText} evidence={selectedClaimResult?.evidence} verdict={selectedClaimResult?.verdict} />
              </div>
            </div>

            <div className="facts-section">
              <div className="subsection-heading"><div><span className="mini-rule" /> REQUIRED FACTS <span className="fact-count">{requiredFacts.length}</span></div><span>OMISSION CHECK</span></div>
              <div className="fact-list">
                {requiredFacts.map((fact, index) => {
                  const present = presentFacts.has(fact);
                  return <div className={`fact-row ${result ? (present ? 'is-present' : 'is-omitted') : 'not-checked'}`} key={`${fact}-${index}`}>
                    <span className="fact-status">{result ? (present ? '✓' : '×') : '·'}</span>
                    <span className="fact-text">{fact}</span>
                    {result && <span className="fact-badge">{present ? 'PRESENT' : 'OMITTED'}</span>}
                    <button className="icon-button fact-remove" onClick={() => removeFact(index)} aria-label={`Remove required fact ${index + 1}`}><Icon name="close" size={13} /></button>
                  </div>;
                })}
              </div>
              <form className="add-fact-form" onSubmit={addFact}>
                <input value={newFact} onChange={(event) => setNewFact(event.target.value)} placeholder="Add a required fact to track…" aria-label="New required fact" />
                <button type="submit" disabled={!newFact.trim()} aria-label="Add required fact"><Icon name="plus" size={16} /></button>
              </form>
            </div>
          </section>

          <section className="panel answer-panel">
            <div className="panel-heading">
              <div className="panel-title-group">
                <span className="panel-icon answer-icon"><Icon name="spark" size={17} /></span>
                <div><div className="panel-kicker">MODEL RESPONSE</div><h2>AI answer</h2></div>
              </div>
              <span className="editable-tag"><span /> EDITABLE</span>
            </div>
            <div className="answer-editor-wrap">
              <textarea className="answer-editor" value={aiAnswer} onChange={(event) => { setAiAnswer(event.target.value); setResult(null); setGenerationSource(''); }} placeholder="Paste an AI answer here, or load a preset case…" aria-label="AI answer" />
              <div className="answer-editor-footer"><span>{aiAnswer.trim() ? aiAnswer.trim().split(/\s+/).length : 0} words</span><span>Claims are checked individually</span></div>
            </div>
            <button className="verify-button" onClick={() => verifyAnswer()} disabled={Boolean(busy) || !aiAnswer.trim()}>
              {busy === 'verify' ? <span className="spinner light" /> : <Icon name="refresh" size={16} />}
              {busy === 'verify' ? 'Checking claims…' : 'Verify grounding'}
              {busy !== 'verify' && <span className="button-shortcut">↵</span>}
            </button>

            {result?.credibility_note && <div className={`credibility-warning trust-${result.source_trust || 'legacy_draft'}`} role="alert">
              <span className="credibility-warning-icon">!</span>
              <div><strong>Source credibility note</strong><p>{result.credibility_note}</p></div>
            </div>}
            {result ? <>
              <div className={`overall-card ${statusClass}`}>
                <div className="overall-main">
                  <span className="overall-mark">{status === 'GROUNDED' ? '✓' : status === 'PARTIALLY_GROUNDED' ? '◐' : '!'}</span>
                  <div><span className="overall-label">OVERALL ASSESSMENT</span><strong>{status.replaceAll('_', ' ')}</strong></div>
                </div>
                <div className="faithfulness-block">
                  <div className="faithfulness-label"><span>Faithfulness</span><strong>{faithfulness}%</strong></div>
                  <div className="progress-track"><span style={{ width: `${faithfulness}%` }} /></div>
                  <small>{supportedCount} of {totalClaims} claims supported</small>
                </div>
              </div>
              <div className="verdict-counts">
                {['SUPPORTED', 'CONTRADICTED', 'UNSUPPORTED', 'OFF_TOPIC'].filter((key) => counts[key]).map((key) => <div className={`count-chip ${VERDICT_META[key].className}`} key={key}><span className="count-dot" />{VERDICT_META[key].label}<strong>{counts[key]}</strong></div>)}
                {totalClaims === 0 && <span className="no-claims">No claims found in this answer.</span>}
              </div>

              <div className="claims-heading"><div><span className="mini-rule" /> CLAIM-BY-CLAIM REVIEW</div><span>{totalClaims} {totalClaims === 1 ? 'CLAIM' : 'CLAIMS'}</span></div>
              <div className="claim-list">
                {result.claims.map((claim, index) => {
                  const isSelected = index === selectedClaim;
                  return <button type="button" className={`claim-card ${isSelected ? 'selected' : ''}`} key={`${claim.claim}-${index}`} onClick={() => setSelectedClaim(index)} onMouseEnter={() => setSelectedClaim(index)}>
                    <div className="claim-card-top"><span className="claim-index">{String(index + 1).padStart(2, '0')}</span><StatusPill verdict={claim.verdict} /><span className="match-score">{Math.round((claim.score || 0) * 100)}% match</span></div>
                    <p className="claim-text">{claim.claim}</p>
                    <p className="claim-reason">{claim.reason}</p>
                    {claim.evidence?.text && <div className="claim-quote"><span className="quote-mark">“</span><span>{claim.evidence.text}</span></div>}
                  </button>;
                })}
              </div>
            </> : <div className="results-placeholder"><div className="placeholder-orbit"><span><Icon name="spark" size={23} /></span></div><strong>Your evidence review will appear here</strong><p>Run a check to see claim-level verdicts, supporting passages, and missing facts.</p><div className="placeholder-steps"><span>01 <b>Split into claims</b></span><span>02 <b>Find evidence</b></span><span>03 <b>Review verdicts</b></span></div></div>}
          </section>
        </div>

        <footer className="page-footer"><span>GROUNDING IS A TRACEABLE CLAIM, NOT A VIBE.</span><span>{suite ? `WORKING WITH ${suite.id.toUpperCase().replaceAll('_', ' ')}` : 'LOADING POLICY SUITES'}</span></footer>
      </main>
    </div>
  );
}




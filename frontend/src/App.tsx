import { useEffect, useMemo, useState } from "react";
import { ArrowUpRight, Check, CircleAlert, Copy, ExternalLink, Globe2, LoaderCircle, LockKeyhole, RotateCcw, ShieldCheck } from "lucide-react";

type CheckItem = { key: string; title: string; priority: "high" | "medium" | "low"; passed: boolean; description: string; recommendation: string };
type Report = { url: string; host: string; status_code: number; score: number; duration_ms: number; ttfb_ms: number; page_size_kb: number; checks: CheckItem[]; summary: string };
type ApiResponse = { id: string; report: Report; created_at?: string };
const API = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

function Mark({ small = false }: { small?: boolean }) {
  return <svg className={small ? "mark mark-small" : "mark"} viewBox="0 0 42 42" aria-hidden="true">
    <path d="M6 32h30l-3.5-6h-23Z" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinejoin="round"/>
    <path d="M11 24h20l-3.5-6h-13Z" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinejoin="round"/>
    <path d="M17 16h10l-2.5-6h-5Z" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinejoin="round"/>
    <circle cx="32" cy="11.5" r="2" fill="#b75d3e"/>
  </svg>;
}

function Header() {
  return <header className="topbar">
    <a className="brand" href="/" aria-label="Sitecairn home"><Mark /><span>SITECAIRN</span></a>
    <div className="top-meta"><span className="live-dot" /> PUBLIC SITE CHECK <span className="meta-divider">/</span> PASSIVE REVIEW</div>
    <a className="header-link" href="#method">HOW IT WORKS <ArrowUpRight size={14}/></a>
  </header>;
}

function Gauge({ score }: { score: number }) {
  const radius = 70;
  const circumference = 2 * Math.PI * radius;
  return <div className="gauge-wrap">
    <svg viewBox="0 0 180 180" className="gauge">
      <circle cx="90" cy="90" r={radius} className="gauge-track" />
      <circle cx="90" cy="90" r={radius} className="gauge-value" style={{ strokeDasharray: circumference, strokeDashoffset: circumference * (1 - score / 100) }} />
      <circle cx="90" cy="90" r="54" className="gauge-inner" />
    </svg>
    <div className="gauge-label"><strong>{score}</strong><span>OUT OF 100</span></div>
  </div>;
}

function ScanAnimation() {
  const stages = ["Opening the public page", "Reading connection details", "Checking page structure", "Reviewing visible links"];
  const [stage, setStage] = useState(0);
  useEffect(() => {
    const timer = window.setInterval(() => setStage(s => (s + 1) % stages.length), 2100);
    return () => window.clearInterval(timer);
  }, []);
  return <section className="scan-state" aria-live="polite">
    <div className="scan-visual">
      <div className="scan-coordinate">FIELD / 01</div>
      <div className="scan-grid">
        <span className="strata strata-one" /><span className="strata strata-two" /><span className="strata strata-three" />
        <span className="scan-beam" /><span className="scan-point point-a" /><span className="scan-point point-b" /><span className="scan-point point-c" />
      </div>
      <div className="scan-foot"><span>PUBLIC SURFACE</span><span>READ ONLY</span></div>
    </div>
    <div className="scan-copy">
      <div className="eyebrow"><span className="live-dot" /> CHECK IN PROGRESS</div>
      <h2>Taking a closer look.</h2>
      <p>{stages[stage]}<span className="ellipsis">...</span></p>
      <div className="scan-progress"><span style={{ width: `${((stage + 1) / stages.length) * 100}%` }} /></div>
      <small>This can take up to a minute, depending on the website.</small>
    </div>
  </section>;
}

function Finding({ item, index }: { item: CheckItem; index: number }) {
  return <article className={`finding ${item.passed ? "is-pass" : "is-issue"}`}>
    <div className="finding-index">{String(index + 1).padStart(2, "0")}</div>
    <div className="finding-main">
      <div className="finding-heading"><h3>{item.title}</h3>{!item.passed && <span className={`priority priority-${item.priority}`}>{item.priority}</span>}</div>
      <p>{item.description}</p>
      {!item.passed && <div className="recommendation"><span>WHAT TO DO</span>{item.recommendation}</div>}
    </div>
    <div className="finding-status">{item.passed ? <Check size={17}/> : <CircleAlert size={17}/>}</div>
  </article>;
}

function ReportView({ data, onReset }: { data: ApiResponse; onReset: () => void }) {
  const [copied, setCopied] = useState(false);
  const { report } = data;
  const issues = report.checks.filter(c => !c.passed);
  const high = issues.filter(c => c.priority === "high").length;
  const copyLink = async () => {
    await navigator.clipboard.writeText(window.location.href);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  };
  return <main className="report-page">
    <div className="report-topline"><span>FIELD REPORT / {data.id.slice(0, 8).toUpperCase()}</span><button className="text-button" onClick={onReset}><RotateCcw size={14}/> NEW CHECK</button></div>
    <section className="report-hero">
      <div className="report-intro">
        <div className="eyebrow">PUBLIC WEBSITE REVIEW <span className="eyebrow-rule"/></div>
        <h1>A closer look<br/><em>at your website.</em></h1>
        <p className="report-url"><Globe2 size={15}/>{report.host}<a href={report.url} target="_blank" rel="noreferrer"><ExternalLink size={13}/></a></p>
        <p className="report-summary">{report.summary} This is a basic public check, not a penetration test or a full security audit.</p>
      </div>
      <div className="score-panel">
        <Gauge score={report.score}/>
        <div className="score-caption"><span>OVERALL RESULT</span><strong>{report.score >= 85 ? "In good shape" : report.score >= 65 ? "Some work needed" : "Needs attention"}</strong></div>
      </div>
    </section>
    <section className="report-stats">
      <div><span>CHECKS PASSED</span><strong>{report.checks.length - issues.length}<small> / {report.checks.length}</small></strong></div>
      <div><span>NEEDS ATTENTION</span><strong>{issues.length.toString().padStart(2,"0")}</strong></div>
      <div><span>HIGH PRIORITY</span><strong>{high.toString().padStart(2,"0")}</strong></div>
      <div><span>TIME TO FIRST BYTE</span><strong>{report.ttfb_ms}<small> ms</small></strong></div>
    </section>
    <div className="findings-title"><div><span className="eyebrow">THE DETAIL</span><h2>What we found</h2></div><button className="share-button" onClick={copyLink}><Copy size={15}/>{copied ? "COPIED" : "COPY REPORT LINK"}</button></div>
    <div className="findings-list">{report.checks.map((item, index) => <Finding key={item.key} item={item} index={index}/>)}</div>
    <div className="report-note"><ShieldCheck size={18}/><p><strong>Keep the context in mind.</strong> Sitecairn only reads public pages and response headers. A passing result does not guarantee that a website is secure, and a missing header is not proof of an exploitable weakness.</p></div>
    <div className="report-bottom"><span>SITECAIRN / FIELD REPORT</span><span>PAGE SIZE {report.page_size_kb} KB <i/> HTTP {report.status_code}</span></div>
  </main>;
}

function App() {
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [data, setData] = useState<ApiResponse | null>(null);
  const [loadingReport, setLoadingReport] = useState(false);
  const reportId = useMemo(() => window.location.pathname.match(/^\/report\/([0-9a-f-]+)\/?$/i)?.[1], []);
  useEffect(() => {
    if (!reportId) return;
    setLoadingReport(true);
    fetch(`${API}/api/reports/${reportId}/`).then(async r => {
      const body = await r.json();
      if (!r.ok) throw new Error(body.error || "This report could not be found.");
      setData(body);
    }).catch(e => setError(e.message || "This report could not be loaded.")).finally(() => setLoadingReport(false));
  }, [reportId]);
  const reset = () => {
    window.history.pushState({}, "", "/");
    setData(null); setUrl(""); setError("");
  };
  const submit = async (event: React.FormEvent) => {
    event.preventDefault(); setError("");
    if (!url.trim()) { setError("Enter a website address to begin."); return; }
    setBusy(true);
    try {
      const response = await fetch(`${API}/api/scan/`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: url.trim() })
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.error || "The website could not be checked. Try again in a moment.");
      window.history.pushState({}, "", `/report/${body.id}`);
      setData(body);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong. Please try again.");
    } finally { setBusy(false); }
  };
  if (loadingReport) return <div className="shell"><Header/><div className="loading-report"><LoaderCircle className="spin" size={22}/> Loading saved report</div></div>;
  if (data) return <div className="shell"><Header/><ReportView data={data} onReset={reset}/><Footer/></div>;
  return <div className="shell">
    <Header/>
    <main>
      <section className="hero">
        <div className="hero-copy">
          <div className="eyebrow"><span className="eyebrow-line"/> A FIELD GUIDE FOR YOUR WEBSITE</div>
          <h1>Know what’s<br/>beneath the <em>surface.</em></h1>
          <p className="hero-lede">A straightforward check of your website’s basic health and security. No technical knowledge needed.</p>
          <form className="scan-form" onSubmit={submit}>
            <label htmlFor="site-url">WEBSITE ADDRESS</label>
            <div className="input-row"><Globe2 size={18}/><input id="site-url" type="text" inputMode="url" autoComplete="url" placeholder="yourwebsite.com" value={url} onChange={e => setUrl(e.target.value)} disabled={busy}/><button type="submit" disabled={busy}>{busy ? "CHECKING" : "CHECK SITE"} <ArrowUpRight size={16}/></button></div>
            {error && <div className="error-message"><CircleAlert size={15}/>{error}</div>}
            <div className="form-foot"><span><LockKeyhole size={12}/> No account required</span><span>PUBLIC PAGES ONLY</span></div>
          </form>
          <div className="trust-line"><span className="trust-mark"><Check size={12}/></span>Passive checks only. No port scans or active attacks.</div>
        </div>
        <div className="hero-art" aria-label="Abstract geological field layers">
          <div className="art-top"><span>PLATE 01 / SURFACE STUDY</span><span>51° 30' N</span></div>
          <svg className="terrain" viewBox="0 0 520 520" role="img" aria-label="Topographic contour lines and geological layers">
            <defs><clipPath id="terrainClip"><path d="M0 95 82 44 156 78 224 28 296 62 364 20 438 74 520 48V520H0Z"/></clipPath></defs>
            <g clipPath="url(#terrainClip)" fill="none" strokeWidth="1.25">
              {Array.from({length:15},(_,i)=><path key={i} d={`M-30 ${130+i*24} C 80 ${30+i*18}, 150 ${250+i*11}, 250 ${135+i*16} S 430 ${20+i*25}, 550 ${120+i*19}`} stroke={i%3===0?"#a75b3e":"#64765c"} opacity={i%3===0?.85:.58}/>)}
              <path d="M-20 240 80 185 155 216 242 152 310 198 405 128 545 174" stroke="#1f2c25" strokeWidth="2"/>
              <path d="M-20 300 88 250 166 278 245 220 320 266 410 200 545 244" stroke="#1f2c25" strokeWidth="1.7"/>
              <path d="M-20 370 88 322 166 352 245 290 320 335 410 270 545 315" stroke="#1f2c25" strokeWidth="1.4"/>
            </g>
            <path d="M0 95 82 44 156 78 224 28 296 62 364 20 438 74 520 48" fill="none" stroke="#1f2c25" strokeWidth="2"/>
            <g fill="#c15f40"><circle cx="224" cy="28" r="4"/><circle cx="364" cy="20" r="4"/></g>
            <g stroke="#1f2c25" strokeWidth="1"><path d="M224 28v-22h-48" fill="none"/><path d="M364 20v-12h40" fill="none"/></g>
            <g fill="#1f2c25" fontFamily="DM Mono" fontSize="10"><text x="124" y="9">RIDGE / A</text><text x="410" y="11">ELEV. 240</text></g>
          </svg>
          <div className="art-legend"><span><i className="legend-rust"/> STRUCTURE</span><span><i className="legend-green"/> LAYERS</span><span>FIG. 01</span></div>
          <div className="art-stamp"><Mark small/><span>OBSERVE<br/>BEFORE<br/>YOU ACT</span></div>
        </div>
      </section>
      {busy ? <ScanAnimation/> : <section className="method" id="method">
        <div className="method-heading"><span className="eyebrow">A PRACTICAL FIRST LOOK</span><h2>Small signals.<br/><em>Useful context.</em></h2></div>
        <div className="method-list">
          <div><span>01</span><div><strong>Connection</strong><p>HTTPS, certificate and browser security headers.</p></div></div>
          <div><span>02</span><div><strong>Performance</strong><p>Response time and the size of the page we receive.</p></div></div>
          <div><span>03</span><div><strong>Page basics</strong><p>Mobile layout, search details, images and links.</p></div></div>
          <div><span>04</span><div><strong>Reachability</strong><p>Visible ways for a visitor to contact your business.</p></div></div>
        </div>
      </section>}
      <section className="disclosure"><div className="disclosure-icon"><ShieldCheck size={19}/></div><div><strong>Public checks, nothing intrusive.</strong><p>Reviews use ordinary public web requests only. Sitecairn does not scan ports, attempt logins or test for exploitable vulnerabilities.</p></div><span>READ-ONLY<br/>BY DESIGN</span></section>
    </main>
    <Footer/>
  </div>;
}

function Footer() {
  return <footer className="footer"><a className="brand" href="/"><Mark small/><span>SITECAIRN</span></a><span>AN INDEPENDENT PUBLIC WEBSITE CHECK</span><a href="#method">THE METHOD <ArrowUpRight size={12}/></a></footer>;
}
export default App;
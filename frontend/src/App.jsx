import './App.css'

function Navbar() {
  return (
    <nav className="navbar">
      <div className="logo">
        <div className="logo-icon">D</div>
        <span>DocuMind<span className="accent">.ai</span></span>
      </div>
      <div className="nav-links">
        <a href="#">Vault Knowledge</a>
        <a href="#">Pricing & Plans</a>
        <a href="#">Arshika Gupta</a>
      </div>
      <button className="btn-primary">Start Free Trial</button>
    </nav>
  )
}

function Hero() {
  return (
    <section className="hero">
      <div className="hero-left">
        <div className="badge">
          <span className="badge-pill">PRO 3.0</span>
          <span>Zero-Hallucination Multi-RAG Engine</span>
        </div>
        <h1>Instant answers from complex documents.</h1>
        <p>
          Upload contracts, research papers, or financial audits.
          Ask questions in natural language with instant side-by-side citations.
        </p>
        <div className="hero-buttons">
          <button className="btn-primary">⬆ Drop Document Here</button>
          <button className="btn-secondary">▶ Watch 1-Min Demo</button>
        </div>
        <div className="trust-badges">
          <span>🛡 SOC2 Type II Certified</span>
          <span>⚡ Sub-300ms Search</span>
          <span>🔒 Encrypted Vault</span>
        </div>
      </div>

      <div className="hero-right">
        <div className="demo-card">
          <div className="demo-header">
            <span>📄 Q4_Investment_Report.pdf</span>
            <span className="status-pill">100% Synced</span>
          </div>
          <div className="chat-preview">
            <div className="chat-bubble-user">What was our ARR growth rate in Europe?</div>
            <div className="chat-bubble-bot">
              European market ARR increased by <b>+42.8% YoY</b>, generating <b>$18.4M</b> in net new ARR.
              <div className="citation-pill">Verified: Page 8, Section 3.1</div>
            </div>
          </div>
          <div className="quick-actions">
            <button>⚡ Extract Key Risks</button>
            <button>📊 Revenue Summary</button>
          </div>
        </div>
      </div>
    </section>
  )
}
function Features() {
  return (
    <section className="features">
      <div className="feature-card">
        <div className="feature-icon">🛡️</div>
        <h3>Zero hallucination</h3>
        <p>Every answer is grounded in your document, or it says "I don't know."</p>
      </div>
      <div className="feature-card">
        <div className="feature-icon">📁</div>
        <h3>Any file, any format</h3>
        <p>PDF, Word, or plain text — drop it in and start asking.</p>
      </div>
      <div className="feature-card">
        <div className="feature-icon">💬</div>
        <h3>Cited, not guessed</h3>
        <p>Every answer links back to the exact page and section.</p>
      </div>
    </section>
  )
}
function App() {
  return (
    <div className="page">
      <Navbar />
      <Hero />
      <Features />
    </div>
  )
}

export default App
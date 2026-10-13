import './App.css'
import { useState, useEffect } from 'react'
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom'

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
      <Link to="/login">
        <button className="btn-primary">Start Free Trial</button>
      </Link>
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

function LandingPage() {
  return (
    <div className="page">
      <Navbar />
      <Hero />
      <Features />
    </div>
  )
}

function LoginPage() {
  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-logo">
          <div className="logo-icon">D</div>
          <span>DocuMind<span className="accent">.ai</span></span>
        </div>
        <h2>Welcome Back</h2>
        <p className="login-subtitle">Sign in to access your confidential document vault.</p>

        <button className="btn-google">G Single Sign-On with Google</button>

        <div className="divider">
          <span>OR WORK EMAIL</span>
        </div>

        <label>Work Email</label>
        <input type="email" placeholder="arshika@enterprise.com" />

        <label>Password</label>
        <input type="password" placeholder="••••••••••••" />

        <Link to="/dashboard">
          <button className="btn-primary login-submit">Access Secure Workspace</button>
        </Link>
      </div>
    </div>
  )
}
function Dashboard() {
  const [question, setQuestion] = useState("")
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [docName, setDocName] = useState("HR_Policy.pdf")
  const [uploading, setUploading] = useState(false)
  const [documentList, setDocumentList] = useState([])

  async function fetchDocumentList() {
    const response = await fetch("http://127.0.0.1:8000/documents")
    const data = await response.json()
    setDocumentList(data.documents)
  }

  useEffect(() => {
    fetchDocumentList()
  }, [])

  async function handleUpload(event) {
    const file = event.target.files[0]
    if (!file) return

    setUploading(true)
    const formData = new FormData()
    formData.append("file", file)

    try {
      const response = await fetch("http://127.0.0.1:8000/upload", {
        method: "POST",
        body: formData,
      })
      const data = await response.json()
      setDocName(data.filename)
      setMessages([])
      await fetchDocumentList()
    } catch (error) {
      alert("Upload failed. Check the backend server.")
    }

    setUploading(false)
  }

  async function handleSwitchDocument(filename) {
    await fetch("http://127.0.0.1:8000/switch-document", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: filename }),
    })
    setDocName(filename)
    setMessages([])
  }

  async function handleAsk() {
    if (question.trim() === "") return

    const userMessage = { role: "user", text: question }
    setMessages([...messages, userMessage])
    setLoading(true)

    try {
        const response = await fetch("http://127.0.0.1:8000/ask", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question: question }),
        })

        if (!response.ok) {
          throw new Error("Server returned an error")
        }

        const data = await response.json()

        const botMessage = {
          role: "bot",
          text: data.answer,
          sources: data.sources,
          isError: false,
        }
        setMessages((prev) => [...prev, botMessage])
      } catch (error) {
        const errorMessage = {
          role: "bot",
          text: "Something went wrong answering that. The AI service might be busy — please try again in a moment.",
          isError: true,
        }
        setMessages((prev) => [...prev, errorMessage])
      }

    setLoading(false)
    setQuestion("")
  }

  return (
    <div className="dashboard">
      <aside className="sidebar">
        <div className="sidebar-logo">
          <div className="logo-icon">D</div>
          <span>DocuMind</span>
        </div>
        <input
          type="file"
          id="fileUpload"
          accept=".txt,.pdf"
          style={{ display: "none" }}
          onChange={handleUpload}
        />
        <label htmlFor="fileUpload" className="btn-primary sidebar-upload">
          {uploading ? "Uploading..." : "+ Upload document"}
        </label>
        <p className="sidebar-label">Your documents</p>
                {documentList.map((doc, index) => (
          <div
            key={index}
            className={doc === docName ? "doc-item active" : "doc-item"}
            onClick={() => handleSwitchDocument(doc)}
          >
            📄 {doc}
          </div>
        ))}
        <div className="sidebar-user">
          <div className="avatar">AG</div>
          <span>Arshika Gupta</span>
        </div>
      </aside>

      <main className="chat-area">
        <div className="chat-header">
          <div>
            <p className="chat-doc-name">{docName}</p>
            <p className="chat-doc-meta">Ask a question below</p>
          </div>
        </div>

        <div className="chat-messages">
          {messages.map((msg, index) => (
            <div key={index}>
              {msg.role === "user" ? (
                <div className="chat-bubble-user">{msg.text}</div>
              ) : (
                <div className={msg.isError ? "chat-bubble-bot chat-bubble-error" : "chat-bubble-bot"}>
                  {msg.isError && <span className="error-icon">⚠️ </span>}
                  {msg.text}
                  {msg.sources && msg.sources.length > 0 && (
                    <div className="citation-pill">{msg.sources[0].slice(0, 60)}...</div>
                  )}
                </div>
              )}
            </div>
          ))}
          {loading && (
            <div className="chat-bubble-bot typing-indicator">
              <span></span>
              <span></span>
              <span></span>
            </div>
          )}
        </div>

        <div className="chat-input-box">
          <input
            type="text"
            placeholder="Ask anything about this document..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleAsk()}
          />
          <button className="send-btn" onClick={handleAsk}>↑</button>
        </div>
      </main>
    </div>
  )
}
function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/dashboard" element={<Dashboard />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
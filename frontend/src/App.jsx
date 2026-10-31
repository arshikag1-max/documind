import './App.css'
import { useState, useEffect, useRef } from 'react'
import { BrowserRouter, Routes, Route, useNavigate, useParams, Navigate } from 'react-router-dom'
import { GoogleLogin } from '@react-oauth/google'

const API_URL = "http://127.0.0.1:8000"

// Backend (app/file_extract.py) ki SUPPORTED_EXTENSIONS ke saath same rakho
const ACCEPTED_TYPES = ".pdf,.docx,.xlsx,.pptx,.txt,.md,.csv,.json,.png,.jpg,.jpeg,.webp,.bmp,.tif,.tiff"

// Ye formats browser mein render nahi hote; backend inka PDF preview banata hai
const OFFICE_TYPES = [".docx", ".xlsx", ".pptx"]
const IMAGE_TYPES = [".png", ".jpg", ".jpeg", ".webp", ".bmp"]

function saveSession(data) {
  localStorage.setItem("token", data.token)
  localStorage.setItem("name", data.name)
}

function clearSession() {
  localStorage.removeItem("token")
  localStorage.removeItem("name")
}

// Google credential backend ko bhejta hai. Backend ko {success, token, name} return karna hai,
// bilkul normal /login ki tarah.
async function loginWithGoogle(credentialResponse) {
  const response = await fetch(API_URL + "/google-login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ credential: credentialResponse.credential }),
  })
  return await response.json()
}

function Navbar({ onLoginClick }) {
  const navigate = useNavigate()
  const isLoggedIn = localStorage.getItem("token") !== null

  function handleCTAClick() {
    if (isLoggedIn) {
      navigate("/dashboard")
    } else {
      onLoginClick()
    }
  }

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
      <button className="btn-primary" onClick={handleCTAClick}>
        {isLoggedIn ? "Go to Dashboard" : "Start Free Trial"}
      </button>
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

function ProtectedRoute({ children }) {
  const token = localStorage.getItem("token")
  if (!token) {
    return <Navigate to="/" replace />
  }
  return children
}

function LoginModal({ onClose, onSwitchToSignup }) {
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [error, setError] = useState("")
  const navigate = useNavigate()

  async function handleLogin() {
    setError("")

    if (email.trim() === "" || password.trim() === "") {
      setError("Please enter both email and password.")
      return
    }

    try {
      const response = await fetch(API_URL + "/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email, password: password }),
      })
      const data = await response.json()

      if (data.success) {
        saveSession(data)
        navigate("/dashboard")
      } else {
        setError(data.message || "Login failed.")
      }
    } catch (err) {
      setError("Could not reach the server.")
    }
  }

  async function handleGoogleLogin(credentialResponse) {
    setError("")
    try {
      const data = await loginWithGoogle(credentialResponse)

      if (data.success) {
        saveSession(data)
        navigate("/dashboard")
      } else {
        setError(data.message || "Google sign-in failed. Please try again.")
      }
    } catch (err) {
      setError("Could not reach the server.")
    }
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="login-card" onClick={(e) => e.stopPropagation()}>
        <button className="modal-close" onClick={onClose}>✕</button>

        <div className="login-logo">
          <div className="logo-icon">D</div>
          <span>DocuMind<span className="accent">.ai</span></span>
        </div>
        <h2>Welcome Back</h2>
        <p className="login-subtitle">Sign in to access your confidential document vault.</p>

        <div className="google-btn-wrapper">
          <GoogleLogin
            onSuccess={handleGoogleLogin}
            onError={() => setError("Google sign-in was cancelled or failed.")}
          />
        </div>

        <div className="divider">
          <span>OR WORK EMAIL</span>
        </div>

        {error && <p className="login-error">{error}</p>}

        <label>Work Email</label>
        <input
          type="email"
          placeholder="arshika@enterprise.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />

        <label>Password</label>
        <input
          type="password"
          placeholder="••••••••••••"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />

        <button className="btn-primary login-submit" onClick={handleLogin}>
          Access Secure Workspace
        </button>

        <p className="signup-link">
          Don't have an account? <span className="link-text" onClick={onSwitchToSignup}>Sign up</span>
        </p>
      </div>
    </div>
  )
}

function SignupModal({ onClose, onSwitchToLogin }) {
  const [name, setName] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [error, setError] = useState("")
  const navigate = useNavigate()

  async function handleSignup() {
    setError("")

    if (name.trim() === "" || email.trim() === "" || password.trim() === "") {
      setError("Please fill in all fields.")
      return
    }

    if (password.length < 8) {
      setError("Password must be at least 8 characters.")
      return
    }

    try {
      const response = await fetch(API_URL + "/signup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: name, email: email, password: password }),
      })
      const data = await response.json()

      if (data.success) {
        saveSession(data)
        navigate("/dashboard")
      } else {
        setError(data.message || "Signup failed.")
      }
    } catch (err) {
      setError("Could not reach the server.")
    }
  }

  async function handleGoogleLogin(credentialResponse) {
    setError("")
    try {
      const data = await loginWithGoogle(credentialResponse)

      if (data.success) {
        saveSession(data)
        navigate("/dashboard")
      } else {
        setError(data.message || "Google sign-in failed. Please try again.")
      }
    } catch (err) {
      setError("Could not reach the server.")
    }
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="login-card" onClick={(e) => e.stopPropagation()}>
        <button className="modal-close" onClick={onClose}>✕</button>

        <div className="login-logo">
          <div className="logo-icon">D</div>
          <span>DocuMind<span className="accent">.ai</span></span>
        </div>
        <h2>Create your account</h2>
        <p className="login-subtitle">Start chatting with your documents.</p>

        <div className="google-btn-wrapper">
          <GoogleLogin
            onSuccess={handleGoogleLogin}
            onError={() => setError("Google sign-in was cancelled or failed.")}
          />
        </div>

        <div className="divider">
          <span>OR WORK EMAIL</span>
        </div>

        {error && <p className="login-error">{error}</p>}

        <label>Full Name</label>
        <input type="text" placeholder="Arshika Gupta" value={name} onChange={(e) => setName(e.target.value)} />

        <label>Work Email</label>
        <input type="email" placeholder="arshika@enterprise.com" value={email} onChange={(e) => setEmail(e.target.value)} />

        <label>Password</label>
        <input type="password" placeholder="At least 8 characters" value={password} onChange={(e) => setPassword(e.target.value)} />

        <button className="btn-primary login-submit" onClick={handleSignup}>
          Create account
        </button>

        <p className="signup-link">
          Already have an account? <span className="link-text" onClick={onSwitchToLogin}>Sign in</span>
        </p>
      </div>
    </div>
  )
}

function LandingPage() {
  const [activeModal, setActiveModal] = useState(null)  // null, "login", ya "signup"

  return (
    <div className="page">
      <Navbar onLoginClick={() => setActiveModal("login")} />
      <Hero />
      <Features />
      {activeModal === "login" && (
        <LoginModal
          onClose={() => setActiveModal(null)}
          onSwitchToSignup={() => setActiveModal("signup")}
        />
      )}
      {activeModal === "signup" && (
        <SignupModal
          onClose={() => setActiveModal(null)}
          onSwitchToLogin={() => setActiveModal("login")}
        />
      )}
    </div>
  )
}

function Dashboard() {
  const [question, setQuestion] = useState("")
  const [allMessages, setAllMessages] = useState({})
  const [loadingDocs, setLoadingDocs] = useState({})
  const [docName, setDocName] = useState("")
  const [uploading, setUploading] = useState(false)
  const [documentList, setDocumentList] = useState([])
  const [openMenu, setOpenMenu] = useState(null)
  const [toast, setToast] = useState("")
  const [displayNames, setDisplayNames] = useState({})
  const [renaming, setRenaming] = useState(null)
  const [showDoc, setShowDoc] = useState(false)
  const bottomRef = useRef(null)
  const [renameValue, setRenameValue] = useState("")
  const navigate = useNavigate()
  const messages = allMessages[docName] || []
  const loading = loadingDocs[docName] === true

  async function fetchDocumentList() {
    const token = localStorage.getItem("token")
    try {
      const response = await fetch(API_URL + "/documents", {
        headers: { "Authorization": "Bearer " + token },
      })

      // Token expired ya invalid: session clear karke home bhejo
      if (response.status === 401) {
        clearSession()
        navigate("/", { replace: true })
        return
      }
      if (!response.ok) {
        throw new Error("Could not load documents")
      }

      const data = await response.json()
      const docs = data.documents || []
      setDocumentList(docs)
      setDisplayNames(data.names || {})
      // Agar current doc list mein nahi hai to pehla doc select karo
      setDocName((current) => (docs.includes(current) ? current : (docs[0] || "")))
    } catch (err) {
      setDocumentList([])
    }
  }

  useEffect(() => {
    fetchDocumentList()
  }, [])

  // Kahin bhi click karne par options menu band ho jaye
  useEffect(() => {
    function closeMenu() { setOpenMenu(null) }
    window.addEventListener("click", closeMenu)
    return () => window.removeEventListener("click", closeMenu)
  }, [])

  // Naya message ya typing indicator aane par chat ko neeche scroll karo
  useEffect(() => {
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ block: "end" })
    }
  }, [messages.length, loading, docName])

  // Document select hone par uski saved chat history load karo (sirf pehli baar)
  useEffect(() => {
    if (docName !== "") loadHistory(docName)
  }, [docName])

  async function handleUpload(event) {
    const file = event.target.files[0]
    if (!file) return

    setUploading(true)
    const token = localStorage.getItem("token")
    const formData = new FormData()
    formData.append("file", file)

    try {
      const response = await fetch(API_URL + "/upload", {
        method: "POST",
        headers: { "Authorization": "Bearer " + token },
        body: formData,
      })
      if (response.status === 401) {
        clearSession()
        navigate("/", { replace: true })
        return
      }
      if (!response.ok) {
        // Backend ka message dikhao (unsupported type, file too large, corrupted, ...)
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.detail || "Upload failed.")
      }
      const data = await response.json()
      setDocName(data.filename)
      await fetchDocumentList()
    } catch (error) {
      if (error instanceof TypeError) {
        alert("Upload failed. Check the backend server.")
      } else {
        alert(error.message)
      }
    }

    setUploading(false)
    event.target.value = ""
  }

  async function handleSwitchDocument(filename) {
    const token = localStorage.getItem("token")
    try {
      await fetch(API_URL + "/switch-document", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": "Bearer " + token,
        },
        body: JSON.stringify({ filename: filename }),
      })
      setDocName(filename)
    } catch (err) {
      alert("Could not switch document. Check the backend server.")
    }
  }

  // Menu se View: pehle us document par switch karo, phir side pane kholo
  async function handleView(filename) {
    setOpenMenu(null)
    if (filename !== docName) {
      await handleSwitchDocument(filename)
    }
    setShowDoc(true)
  }

  // Rename sirf display name badalta hai; asli filename internal ID rehta hai
  function labelOf(filename) {
    return displayNames[filename] || filename
  }

  function startRename(filename) {
    setOpenMenu(null)
    setRenameValue(labelOf(filename))
    setRenaming(filename)
  }

  async function submitRename(filename) {
    const newName = renameValue.trim()
    setRenaming(null)
    if (newName === "" || newName === labelOf(filename)) return

    const token = localStorage.getItem("token")
    try {
      const response = await fetch(API_URL + "/rename-document", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": "Bearer " + token,
        },
        body: JSON.stringify({ filename: filename, new_name: newName }),
      })
      const data = await response.json()
      if (!data.success) {
        showToast(data.message || "Could not rename the document.")
        return
      }
      setDisplayNames((prev) => ({ ...prev, [filename]: data.name }))
      showToast("Renamed")
    } catch (err) {
      showToast("Could not reach the server.")
    }
  }

  function showToast(message) {
    setToast(message)
    setTimeout(() => setToast(""), 2500)
  }

  async function loadHistory(filename) {
    const token = localStorage.getItem("token")
    try {
      const response = await fetch(API_URL + "/chat-history/" + encodeURIComponent(filename), {
        headers: { "Authorization": "Bearer " + token },
      })
      if (!response.ok) return
      const data = await response.json()
      setAllMessages((prev) => (
        prev[filename] !== undefined ? prev : { ...prev, [filename]: data.messages || [] }
      ))
    } catch (err) {
      // History na mile to empty chat se start karo
    }
  }

  async function resetChat(filename) {
    if (filename === "") return
    const token = localStorage.getItem("token")

    // Pehle database se clear karo, warna refresh ke baad chat wapas aa jaati hai
    try {
      await fetch(API_URL + "/clear-chat/" + encodeURIComponent(filename), {
        method: "POST",
        headers: { "Authorization": "Bearer " + token },
      })
    } catch (err) {
      // Backend na mile to bhi local chat clear kar do
    }

    setAllMessages((prev) => ({
      ...prev,
      [filename]: [],
    }))
  }

  function handleResetFromMenu(filename) {
    setOpenMenu(null)
    if (window.confirm('Reset the chat for "' + labelOf(filename) + '"? This clears all its messages.')) {
      resetChat(filename)
    }
  }

  async function handleDelete(filename) {
    setOpenMenu(null)
    if (!window.confirm('Delete "' + labelOf(filename) + '" and its chat? This cannot be undone.')) return

    const token = localStorage.getItem("token")
    try {
      const response = await fetch(API_URL + "/documents/" + encodeURIComponent(filename), {
        method: "DELETE",
        headers: { "Authorization": "Bearer " + token },
      })
      if (response.status === 401) {
        clearSession()
        navigate("/", { replace: true })
        return
      }
      if (!response.ok) {
        throw new Error("Delete failed")
      }
      setAllMessages((prev) => {
        const next = { ...prev }
        delete next[filename]
        return next
      })
      if (filename === docName) setShowDoc(false)
      await fetchDocumentList()
      showToast("Document deleted")
    } catch (err) {
      alert("Could not delete the document. Check the backend server.")
    }
  }

  async function handleShare(filename) {
    setOpenMenu(null)
    const token = localStorage.getItem("token")
    try {
      const response = await fetch(API_URL + "/share-chat/" + encodeURIComponent(filename), {
        method: "POST",
        headers: { "Authorization": "Bearer " + token },
      })
      const data = await response.json()
      if (!data.success) {
        showToast(data.message || "Could not create share link.")
        return
      }
      const link = window.location.origin + "/shared/" + data.share_id
      try {
        await navigator.clipboard.writeText(link)
        showToast("Share link copied")
      } catch (err) {
        window.prompt("Copy this link:", link)
      }
    } catch (err) {
      showToast("Could not reach the server.")
    }
  }

  async function handleAsk() {
    if (question.trim() === "" || docName === "" || loading) return

    // Is request ka document aur sawal abhi capture karo. User beech mein doosre
    // document pe switch kar sakta hai, lekin jawab isi document ki chat mein jaana chahiye.
    const askedDoc = docName
    const askedQuestion = question

    const userMessage = { role: "user", text: askedQuestion }
    setAllMessages((prev) => ({
      ...prev,
      [askedDoc]: [...(prev[askedDoc] || []), userMessage],
    }))
    setLoadingDocs((prev) => ({ ...prev, [askedDoc]: true }))
    setQuestion("")

    const token = localStorage.getItem("token")

    try {
      const response = await fetch(API_URL + "/ask", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": "Bearer " + token,
        },
        body: JSON.stringify({ question: askedQuestion, filename: askedDoc }),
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
      setAllMessages((prev) => ({
        ...prev,
        [askedDoc]: [...(prev[askedDoc] || []), botMessage],
      }))
    } catch (error) {
      const errorMessage = {
        role: "bot",
        text: "Something went wrong answering that. The AI service might be busy — please try again in a moment.",
        isError: true,
      }
      setAllMessages((prev) => ({
        ...prev,
        [askedDoc]: [...(prev[askedDoc] || []), errorMessage],
      }))
    }

    setLoadingDocs((prev) => ({ ...prev, [askedDoc]: false }))
  }

  async function handleLogout() {
    const token = localStorage.getItem("token")
    try {
      await fetch(API_URL + "/logout", {
        method: "POST",
        headers: { "Authorization": "Bearer " + token },
      })
    } catch (err) {
      // Backend down ho tab bhi local logout hona chahiye
    }
    clearSession()
    navigate("/", { replace: true })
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
          accept={ACCEPTED_TYPES}
          style={{ display: "none" }}
          onChange={handleUpload}
        />
        <label htmlFor="fileUpload" className="btn-primary sidebar-upload">
          {uploading ? "Uploading..." : "+ Upload document"}
        </label>
        <p className="sidebar-label">Your documents</p>
        {documentList.map((doc) => (
          <div
            key={doc}
            className={doc === docName ? "doc-item active" : "doc-item"}
            onClick={() => handleSwitchDocument(doc)}
          >
            {renaming === doc ? (
              <input
                className="doc-rename-input"
                value={renameValue}
                autoFocus
                maxLength={100}
                onFocus={(e) => e.target.select()}
                onClick={(e) => e.stopPropagation()}
                onChange={(e) => setRenameValue(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") submitRename(doc)
                  if (e.key === "Escape") setRenaming(null)
                }}
                onBlur={() => setRenaming(null)}
              />
            ) : (
              <span className="doc-name">📄 {labelOf(doc)}</span>
            )}
            <button
              className={openMenu === doc ? "doc-menu-btn open" : "doc-menu-btn"}
              title="Options"
              onClick={(e) => {
                e.stopPropagation()
                setOpenMenu(openMenu === doc ? null : doc)
              }}
            >
              ⋯
            </button>
            {openMenu === doc && (
              <div className="doc-menu" onClick={(e) => e.stopPropagation()}>
                <button onClick={() => handleView(doc)}>View document</button>
                <button onClick={() => startRename(doc)}>Rename</button>
                <button onClick={() => handleShare(doc)}>Share chat</button>
                <button onClick={() => handleResetFromMenu(doc)}>Reset chat</button>
                <button className="danger" onClick={() => handleDelete(doc)}>Delete</button>
              </div>
            )}
          </div>
        ))}
        <div className="sidebar-user">
          <div className="avatar">AG</div>
          <span>{localStorage.getItem("name") || "User"}</span>
          <button className="logout-btn" onClick={handleLogout} title="Log out">Logout</button>
        </div>
      </aside>

      <main className={showDoc && documentList.length > 0 ? "chat-area split" : "chat-area"}>
        {documentList.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">📄</div>
            <h2>No documents yet</h2>
            <p>Upload a document to start asking questions about it. Supported: PDF, DOCX, XLSX, PPTX, TXT, MD, CSV, JSON.</p>
            <input
              type="file"
              id="emptyUpload"
              accept={ACCEPTED_TYPES}
              style={{ display: "none" }}
              onChange={handleUpload}
            />
            <label htmlFor="emptyUpload" className="btn-primary">
              {uploading ? "Uploading..." : "+ Upload your first document"}
            </label>
          </div>
        ) : (
          <>
            {showDoc && (
              <DocViewer key={docName} filename={docName} label={labelOf(docName)} onClose={() => setShowDoc(false)} />
            )}
            <div className="chat-pane">
            <div className="chat-header">
              <div>
                <p className="chat-doc-name">{labelOf(docName)}</p>
                <p className="chat-doc-meta">Ask a question below</p>
              </div>
              <div className="chat-header-actions">
                <button className="btn-secondary new-chat-btn" onClick={() => setShowDoc(!showDoc)}>
                  {showDoc ? "Hide document" : "View document"}
                </button>
                <button className="btn-secondary new-chat-btn" onClick={() => resetChat(docName)}>
                  + New Chat
                </button>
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
              <div ref={bottomRef} />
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
            </div>
          </>
        )}
      </main>
      {toast && <div className="toast">{toast}</div>}
    </div>
  )
}

// Word / Excel / PowerPoint ko browser mein hi original jaisa render karta hai (server par LibreOffice na ho tab).
// Libraries sirf zarurat par load hoti hain (dynamic import), isliye baaki app ka size nahi badhta.
function OfficeRender({ ext, blob, onFailed }) {
  const holderRef = useRef(null)

  useEffect(() => {
    let cancelled = false
    let viewer = null
    const holder = holderRef.current
    // Har run apna alag container banata hai, taaki dev mode ke double-run mein content duplicate na ho
    const target = document.createElement("div")
    holder.appendChild(target)

    async function render() {
      try {
        const buffer = await blob.arrayBuffer()

        if (ext === ".docx") {
          const { renderAsync } = await import("docx-preview")
          await renderAsync(buffer, target, null, {
            className: "docx",
            inWrapper: true,
            breakPages: true,
            ignoreLastRenderedPageBreak: true,
          })
          // Page ko pane ki width mein fit karo
          const page = target.querySelector("section.docx")
          if (page && page.offsetWidth > 0) {
            target.style.zoom = Math.min(1, (holder.clientWidth - 60) / page.offsetWidth)
          }
        } else if (ext === ".pptx") {
          const { init } = await import("pptx-preview")
          const width = Math.max(holder.clientWidth - 32, 320)
          viewer = init(target, { width: width, height: Math.max(holder.clientHeight - 16, 320) })
          await viewer.preview(buffer)
        } else if (ext === ".xlsx") {
          const jsPreviewExcel = (await import("@js-preview/excel")).default
          await import("@js-preview/excel/lib/index.css")
          target.style.height = holder.clientHeight + "px"
          viewer = jsPreviewExcel.init(target, {})
          await viewer.preview(buffer)
        }
      } catch (err) {
        console.warn("In-browser preview failed:", err)
        if (!cancelled) onFailed()
      }
    }

    render()
    return () => {
      cancelled = true
      if (viewer && typeof viewer.destroy === "function") {
        try { viewer.destroy() } catch (err) { /* ignore */ }
      }
      target.remove()
    }
  }, [blob])

  return <div className="viewer-render" ref={holderRef} />
}

// Document pane: chat ke bagal mein dikhta hai.
// PDF original dikhta hai. Word/Excel/PowerPoint ke liye teen level:
//   1) server par LibreOffice se bana PDF  2) browser mein original file render  3) extracted text
// Download hamesha original file deta hai.
function DocViewer({ filename, label, onClose }) {
  const lowerName = filename.toLowerCase()
  const isPdf = lowerName.endsWith(".pdf")
  const isOffice = OFFICE_TYPES.some((ext) => lowerName.endsWith(ext))
  const isImage = IMAGE_TYPES.some((ext) => lowerName.endsWith(ext))
  const ext = lowerName.slice(lowerName.lastIndexOf("."))
  const [mode, setMode] = useState("")          // "pdf" | "render" | "image" | "text"
  const [pdfUrl, setPdfUrl] = useState("")
  const [renderBlob, setRenderBlob] = useState(null)
  const [preview, setPreview] = useState(null)
  const [notice, setNotice] = useState("")
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(true)

  const base = API_URL + "/documents/" + encodeURIComponent(filename)

  function authHeaders() {
    return { "Authorization": "Bearer " + localStorage.getItem("token") }
  }

  async function readError(response) {
    const errorData = await response.json().catch(() => ({}))
    return errorData.detail || "Could not load the document."
  }

  async function fetchBlob(path) {
    const response = await fetch(base + path, { headers: authHeaders() })
    if (!response.ok) throw new Error(await readError(response))
    return await response.blob()
  }

  async function loadText() {
    const response = await fetch(base + "/text", { headers: authHeaders() })
    if (!response.ok) throw new Error(await readError(response))
    setPreview(await response.json())
    setMode("text")
  }

  useEffect(() => {
    let objectUrl = ""
    let cancelled = false

    function showPdf(blob) {
      objectUrl = URL.createObjectURL(blob)
      setPdfUrl(objectUrl)
      setMode("pdf")
    }

    async function load() {
      try {
        if (isPdf) {
          const blob = await fetchBlob("/file")
          if (!cancelled) showPdf(blob)
        } else if (isImage) {
          const blob = await fetchBlob("/file")
          if (!cancelled) {
            objectUrl = URL.createObjectURL(blob)
            setPdfUrl(objectUrl)
            setMode("image")
          }
        } else if (isOffice) {
          try {
            const blob = await fetchBlob("/preview")
            if (!cancelled) showPdf(blob)
          } catch (err) {
            if (err instanceof TypeError) throw err
            // Server preview nahi bana (LibreOffice nahi hai ya conversion fail): wajah console mein, phir browser render
            console.info("Server preview unavailable:", err.message)
            setNotice(err.message)
            const blob = await fetchBlob("/file")
            if (!cancelled) {
              setRenderBlob(blob)
              setMode("render")
            }
          }
        } else {
          await loadText()
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof TypeError ? "Could not reach the server." : err.message)
        }
      }
      if (!cancelled) setLoading(false)
    }

    load()
    return () => {
      cancelled = true
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [filename])

  // Browser render fail ho to last option: extracted text
  async function handleRenderFailed() {
    try {
      await loadText()
    } catch (err) {
      setError(err.message)
    }
  }

  // Download hamesha original file deta hai (preview PDF nahi)
  async function handleDownload() {
    try {
      const blob = await fetchBlob("/file?download=true")
      const url = URL.createObjectURL(blob)
      const link = document.createElement("a")
      link.href = url
      link.download = filename
      link.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      alert("Could not download the file.")
    }
  }

  return (
    <section className="doc-pane">
      <div className="viewer-header">
        <span className="viewer-title">{label}</span>
        <div className="viewer-actions">
          <button className="btn-secondary" onClick={handleDownload}>Download</button>
          <button className="viewer-close" onClick={onClose} title="Hide document">✕</button>
        </div>
      </div>

      {loading && (
        <p className="viewer-status">
          {isOffice ? "Preparing preview... this can take a few seconds the first time." : "Loading..."}
        </p>
      )}
      {error && <p className="viewer-status">{error}</p>}

      {mode === "pdf" && <iframe className="viewer-frame" src={pdfUrl} title={label} />}

      {mode === "image" && <div className="viewer-image-wrap"><img className="viewer-image" src={pdfUrl} alt={label} /></div>}

      {mode === "render" && !error && (
        <OfficeRender ext={ext} blob={renderBlob} onFailed={handleRenderFailed} />
      )}

      {mode === "text" && preview && (
        <>
          {preview.kind === "extracted" && (
            <p className="viewer-note">
              Could not show the original layout{notice ? " (" + notice + ")" : ""}, so this is the text extracted from the file. Use Download to open the original.
            </p>
          )}
          <pre className="viewer-text">{preview.text}</pre>
          {preview.truncated && (
            <p className="viewer-note">Preview is truncated. Use Download to see the full file.</p>
          )}
        </>
      )}
    </section>
  )
}

function SharedChat() {
  const { shareId } = useParams()
  const [chat, setChat] = useState(null)
  const [error, setError] = useState("")

  useEffect(() => {
    async function load() {
      try {
        const response = await fetch(API_URL + "/shared/" + encodeURIComponent(shareId))
        const data = await response.json()
        if (data.success) {
          setChat(data)
        } else {
          setError(data.message || "This shared chat is not available.")
        }
      } catch (err) {
        setError("Could not reach the server.")
      }
    }
    load()
  }, [shareId])

  return (
    <div className="shared-page">
      <div className="shared-header">
        <div className="logo">
          <div className="logo-icon">D</div>
          <span>DocuMind<span className="accent">.ai</span></span>
        </div>
        <a href="/" className="btn-primary">Try DocuMind</a>
      </div>

      <div className="shared-body">
        {error && <p className="login-error">{error}</p>}
        {!chat && !error && <p className="chat-doc-meta">Loading...</p>}
        {chat && (
          <>
            <p className="chat-doc-name">{chat.filename}</p>
            <p className="chat-doc-meta">Shared chat (read-only)</p>
            <div className="shared-messages">
              {chat.messages.map((msg, index) => (
                <div key={index}>
                  {msg.role === "user" ? (
                    <div className="chat-bubble-user">{msg.text}</div>
                  ) : (
                    <div className={msg.isError ? "chat-bubble-bot chat-bubble-error" : "chat-bubble-bot"}>
                      {msg.text}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<Navigate to="/" replace />} />
        <Route path="/signup" element={<Navigate to="/" replace />} />
        <Route path="/dashboard" element={
          <ProtectedRoute>
            <Dashboard />
          </ProtectedRoute>
        } />
        <Route path="/shared/:shareId" element={<SharedChat />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
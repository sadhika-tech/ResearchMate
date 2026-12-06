import { useState, useRef, useEffect } from "react";
import logo from "./assets/researchmate_logo.png";
import "./App.css";

const API_BASE = (import.meta.env.VITE_API_BASE || "http://localhost:8000").replace(/\/$/, "");
const DOC_NAMES_KEY = "researchmate_doc_names";

async function apiRequest(path, options = {}, fallbackError = "Request failed.") {
  const res = await fetch(`${API_BASE}${path}`, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || fallbackError);
  }
  return data;
}

const STARTER_PROMPTS = [
  "Summarize the key findings",
  "What methodology is used?",
  "List limitations and future work",
];

function loadDocNames() {
  try {
    const raw = localStorage.getItem(DOC_NAMES_KEY);
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

function App() {
  const [documents, setDocuments] = useState([]);
  const [docNames, setDocNames] = useState(loadDocNames);
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [uploadStatus, setUploadStatus] = useState(null);
  const [confirmClear, setConfirmClear] = useState(false);

  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [copiedIndex, setCopiedIndex] = useState(null);

  const fileInputRef = useRef(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    fetchDocuments();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, asking]);

  const persistDocNames = (updater) => {
    setDocNames((prev) => {
      const next = typeof updater === "function" ? updater(prev) : updater;
      try {
        localStorage.setItem(DOC_NAMES_KEY, JSON.stringify(next));
      } catch {
        // ignore storage quota errors
      }
      return next;
    });
  };

  const uploadPdfFile = async (file) => {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setUploadStatus({
        type: "error",
        message: "Only PDF files are supported.",
      });
      return;
    }

    setUploading(true);
    setUploadStatus(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const data = await apiRequest(
        "/upload",
        { method: "POST", body: formData },
        "Upload failed. Is the backend running?"
      );
      if (data.doc_id && data.filename) {
        persistDocNames((prev) => ({
          ...prev,
          [data.doc_id]: data.filename,
        }));
      }
      setUploadStatus({
        type: "success",
        message: data.note
          ? `"${data.filename}" is already indexed.`
          : `"${data.filename}" indexed — ${data.chunks_created} chunks from ${data.pages_processed} pages.`,
      });
      fetchDocuments();
    } catch (err) {
      setUploadStatus({
        type: "error",
        message: err.message || "Upload failed. Is the backend running?",
      });
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleFileUpload = (e) => {
    uploadPdfFile(e.target.files?.[0]);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    if (uploading) return;
    const file = e.dataTransfer.files?.[0];
    uploadPdfFile(file);
  };

  const fetchDocuments = async () => {
    try {
      const data = await apiRequest("/documents");
      setDocuments(data.documents || []);
    } catch {
      // silently ignore — not critical for demo
    }
  };

  const handleDelete = async (docId) => {
    try {
      await apiRequest(`/documents/${docId}`, { method: "DELETE" }, "Failed to delete document.");
      persistDocNames((prev) => {
        const next = { ...prev };
        delete next[docId];
        return next;
      });
      fetchDocuments();
    } catch {
      setUploadStatus({ type: "error", message: "Failed to delete document." });
    }
  };

  const handleClearAll = async () => {
    try {
      await apiRequest("/documents", { method: "DELETE" }, "Failed to clear documents.");
      setDocuments([]);
      persistDocNames({});
      setMessages([]);
      setUploadStatus(null);
      setConfirmClear(false);
    } catch {
      setUploadStatus({ type: "error", message: "Failed to clear documents." });
    }
  };

  const submitQuestion = async (rawText) => {
    const trimmed = rawText.trim();
    if (!trimmed || asking) return;

    const userMessage = { role: "user", text: trimmed };
    setMessages((prev) => [...prev, userMessage]);
    setQuestion("");
    setAsking(true);

    try {
      const data = await apiRequest(
        "/query",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            question: userMessage.text,
            top_k: 8,
          }),
        },
        "Something went wrong reaching the API."
      );
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: data.answer, sources: data.sources },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: err.message || "Something went wrong reaching the API.",
          error: true,
        },
      ]);
    } finally {
      setAsking(false);
    }
  };

  const handleAsk = (e) => {
    e.preventDefault();
    submitQuestion(question);
  };

  const handleCopy = async (text, idx) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedIndex(idx);
      setTimeout(() => setCopiedIndex((cur) => (cur === idx ? null : cur)), 1600);
    } catch {
      // clipboard unavailable
    }
  };

  return (
    <div className="app">
      <header className="header">
        <div className="brand">
          <div className="brand-mark">
            <img src={logo} alt="ResearchMate logo" className="brand-logo" />
          </div>
          <div>
            <h1>ResearchMate</h1>
            <p>Upload research PDFs and query them with grounded page citations.</p>
          </div>
        </div>

        <div className="header-badge" title="Indexed documents in workspace">
          <span className="header-badge-dot" />
          <span>{documents.length} {documents.length === 1 ? "Document" : "Documents"} Indexed</span>
        </div>
      </header>

      <div className="layout">
        <aside className="sidebar">
          <div className="sidebar-header">
            <h2>Library</h2>
            <span className="doc-count">{documents.length}</span>
          </div>

          <label
            className={`upload-btn ${dragOver ? "drag-over" : ""} ${uploading ? "is-uploading" : ""}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={handleDrop}
          >
            <span className="upload-icon" aria-hidden="true">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="17 8 12 3 7 8" />
                <line x1="12" y1="3" x2="12" y2="15" />
              </svg>
            </span>
            <span className="upload-title">{uploading ? "Indexing PDF..." : "Upload PDF"}</span>
            <span className="upload-hint">Click or drag &amp; drop</span>
            <input
              type="file"
              accept="application/pdf"
              ref={fileInputRef}
              onChange={handleFileUpload}
              disabled={uploading}
              hidden
            />
          </label>

          {uploadStatus && (
            <div className={`status ${uploadStatus.type}`}>{uploadStatus.message}</div>
          )}

          <ul className="doc-list">
            {documents.length === 0 ? (
              <li className="empty">No documents uploaded yet</li>
            ) : (
              documents.map((docId) => {
                const displayName = docNames[docId] || `${docId.slice(0, 10)}...`;
                return (
                  <li key={docId} className="doc-item" title={docNames[docId] ? `${docNames[docId]} (${docId})` : docId}>
                    <div className="doc-info">
                      <span className="doc-tag">PDF</span>
                      <span className="doc-name">{displayName}</span>
                    </div>
                    <button
                      className="del-btn"
                      onClick={() => handleDelete(docId)}
                      aria-label={`Delete ${displayName}`}
                      title="Remove document"
                    >
                      ✕
                    </button>
                  </li>
                );
              })
            )}
          </ul>

          {documents.length > 0 && (
            <div className="clear-section">
              {confirmClear ? (
                <div className="clear-confirm">
                  <button className="clear-confirm-yes" onClick={handleClearAll}>
                    Confirm Clear
                  </button>
                  <button className="clear-confirm-no" onClick={() => setConfirmClear(false)}>
                    Cancel
                  </button>
                </div>
              ) : (
                <button className="clear-btn" onClick={() => setConfirmClear(true)}>
                  Clear all documents
                </button>
              )}
            </div>
          )}
        </aside>

        <main className="chat">
          <div className="messages">
            {messages.length === 0 && (
              <div className="empty-state">
                <div className="empty-emblem" aria-hidden="true">
                  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                    <circle cx="11" cy="11" r="8" />
                    <path d="m21 21-4.3-4.3" />
                  </svg>
                </div>
                <h3>Explore Your Research</h3>
                <p>
                  {documents.length > 0
                    ? "Your library is ready. Ask a question below or start with one of these prompts."
                    : "Upload a PDF in the Library panel, then ask questions to receive grounded answers with citations."}
                </p>
                <div className="prompt-chips">
                  {STARTER_PROMPTS.map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      className="prompt-chip"
                      onClick={() => {
                        if (documents.length > 0) {
                          submitQuestion(prompt);
                        } else {
                          setQuestion(prompt);
                        }
                      }}
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((msg, i) => (
              <div key={i} className={`message ${msg.role} ${msg.error ? "error" : ""}`}>
                <div className="message-meta">
                  <span>{msg.role === "user" ? "You" : msg.error ? "Error" : "ResearchMate"}</span>
                  {msg.role === "assistant" && !msg.error && (
                    <button
                      type="button"
                      className="copy-btn"
                      onClick={() => handleCopy(msg.text, i)}
                    >
                      {copiedIndex === i ? "Copied" : "Copy"}
                    </button>
                  )}
                </div>
                <div className="bubble">{msg.text}</div>
                {msg.sources && msg.sources.length > 0 && (
                  <div className="sources">
                    {msg.sources.map((s, j) => (
                      <span key={j} className="source-tag">
                        <span>{s.source}</span>
                        <span className="source-page">p.{s.page}</span>
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}

            {asking && (
              <div className="message assistant">
                <div className="message-meta">
                  <span>ResearchMate</span>
                </div>
                <div className="bubble thinking-bubble" aria-label="Generating answer">
                  <span className="thinking-dot" />
                  <span className="thinking-dot" />
                  <span className="thinking-dot" />
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          <form className="input-bar" onSubmit={handleAsk}>
            <input
              type="text"
              placeholder="Ask a question about your documents..."
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              disabled={asking}
            />
            <button type="submit" disabled={asking || !question.trim()}>
              {asking ? "Thinking..." : "Ask"}
            </button>
          </form>
        </main>
      </div>
    </div>
  );
}

export default App;

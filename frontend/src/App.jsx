
import {
  useState,
  useEffect,
  useRef
} from "react";

import {
  Plus,
  Search,
  Send,
  Square,
  Menu,
  PanelRight,
  UploadCloud,
  FileText,
  Trash2,
  Pencil,
  Copy,
  Check,
  RefreshCw,
  Sun,
  Moon,
  X,
  Database,
  Code2,
  BookOpen,
  Calculator,
  LoaderCircle
} from "lucide-react";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import rehypeHighlight from "rehype-highlight";

import "katex/dist/katex.min.css";
import "highlight.js/styles/github-dark.css";

import "./App.css";
import CodePlayground from "./CodePlayground";
import {useVoice, VoiceControls, SpeakButton} from "./VoiceControls";


const API = "http://127.0.0.1:8000";

const MODELS = {
  "qwen2.5-coder:3b": "Qwen Coder 3B",
  "qwen2.5-coder:7b-instruct": "Qwen Coder 7B",
  "qwen3.5:4b": "Qwen 3.5 4B"
};

const ACCEPTED_FILES =
  ".pdf,.docx,.txt,.md,.csv,.json,.xml,.html,.css," +
  ".py,.c,.cpp,.h,.java,.js,.jsx,.ts,.tsx,.sql," +
  ".cs,.php,.go,.rs";


async function apiRequest(path, options = {}) {

  const response = await fetch(
    `${API}${path}`,
    options
  );

  if (!response.ok) {

    let message = `Request failed (${response.status})`;

    try {

      const data = await response.json();

      message =
        typeof data.detail === "string"
          ? data.detail
          : message;

    } catch {}

    throw new Error(message);
  }

  return response.json();
}


function formatSize(bytes) {

  if (bytes < 1024) {
    return `${bytes} B`;
  }

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}


function CopyButton({ text }) {

  const [copied, setCopied] = useState(false);

  async function copy() {

    try {

      await navigator.clipboard.writeText(text);

      setCopied(true);

      setTimeout(
        () => setCopied(false),
        1500
      );

    } catch {

      setCopied(false);
    }
  }

  return (
    <button
      className="icon-button"
      onClick={copy}
      title="Copy"
    >
      {copied
        ? <Check size={15} />
        : <Copy size={15} />}
    </button>
  );
}


function extractText(node) {

  if (typeof node === "string") {
    return node;
  }

  if (typeof node === "number") {
    return String(node);
  }

  if (Array.isArray(node)) {
    return node.map(extractText).join("");
  }

  if (node?.props?.children) {
    return extractText(node.props.children);
  }

  return "";
}


function MarkdownAnswer({ content }) {

  return (
    <div className="markdown-answer">
      <ReactMarkdown
        remarkPlugins={[
          remarkGfm,
          remarkMath
        ]}
        rehypePlugins={[
          rehypeKatex,
          rehypeHighlight
        ]}
        components={{
          img: ({ alt }) => (
            <span>
              [Image omitted: {alt || "image"}]
            </span>
          ),

          a: ({ children }) => (
            <span className="reference-link">
              {children}
            </span>
          ),

          pre: ({ children }) => (
            <div className="code-wrapper">
              <div className="code-header">
                <span>Code</span>
                <CopyButton
                  text={extractText(children)}
                />
              </div>
              <pre>{children}</pre>
            </div>
          )
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}


export default function App() {
  const [studioOpen, setStudioOpen] = useState(false);

  const [theme, setTheme] = useState(
    localStorage.getItem("nexus-theme") || "dark"
  );

  const [health, setHealth] = useState(null);

  const [conversations, setConversations] =
    useState([]);

  const [activeId, setActiveId] =
    useState(
      localStorage.getItem("nexus-active") || null
    );

  const [messages, setMessages] = useState([]);

  const [search, setSearch] = useState("");

  const [input, setInput] = useState("");

  const [mode, setMode] = useState("auto");

  const [generating, setGenerating] =
    useState(false);

  const [uploading, setUploading] =
    useState(false);

  const [uploadStatus, setUploadStatus] =
    useState("");

  const [error, setError] = useState("");

  const [sidebarOpen, setSidebarOpen] =
    useState(true);

  const [documentsOpen, setDocumentsOpen] =
    useState(true);

  const [documents, setDocuments] =
    useState([]);

  const [statistics, setStatistics] =
    useState(null);

  const [useDocuments, setUseDocuments] =
    useState(false);

  const [selectedIds, setSelectedIds] =
    useState([]);

  const [dragging, setDragging] =
    useState(false);

  const [documentScope, setDocumentScope] =
    useState("all");

  const abortRef = useRef(null);

  const fileInputRef = useRef(null);

  const bottomRef = useRef(null);

  const chatLoadRef = useRef(0);

  const busyRef = useRef(false);

  const scrollRef = useRef(null);

  const voice = useVoice(text => setInput(old => [old.trim(), text].filter(Boolean).join(" ")), `${activeId}:${studioOpen}`);
  const busy = generating || uploading || voice.recording || voice.processing;


  useEffect(() => {

    localStorage.setItem(
      "nexus-theme",
      theme
    );

  }, [theme]);


  useEffect(() => {

    if (activeId) {

      localStorage.setItem(
        "nexus-active",
        activeId
      );

    } else {

      localStorage.removeItem(
        "nexus-active"
      );
    }

  }, [activeId]);


  useEffect(() => {

    let cancelled = false;

    async function checkHealth() {

      try {

        const result = await apiRequest("/health");

        if (!cancelled) {
          setHealth(result);
        }

      } catch {

        if (!cancelled) {
          setHealth(null);
        }
      }
    }

    checkHealth();

    const interval = setInterval(
      checkHealth,
      10000
    );

    return () => {

      cancelled = true;
      clearInterval(interval);
    };

  }, []);


  async function refreshConversations(query = search) {

    const result = await apiRequest(
      `/conversations?search=${encodeURIComponent(query)}`
    );

    setConversations(result);

    return result;
  }


  async function refreshDocuments() {

    const [files, stats] = await Promise.all([
      apiRequest("/documents"),
      apiRequest("/documents/stats")
    ]);

    setDocuments(files);
    setStatistics(stats);

    setSelectedIds(previous =>
      previous.filter(id =>
        files.some(file => file.id === id)
      )
    );
  }


  async function loadConversation(id) {

    const requestNumber = ++chatLoadRef.current;

    const result = await apiRequest(
      `/conversations/${id}`
    );

    if (requestNumber !== chatLoadRef.current) {
      return;
    }

    setActiveId(id);

    setMessages(result.messages || []);
  }


  useEffect(() => {

    async function initialize() {

      try {

        const chats = await refreshConversations("");

        const savedId =
          localStorage.getItem("nexus-active");

        if (
          savedId &&
          chats.some(chat => chat.id === savedId)
        ) {

          await loadConversation(savedId);

        } else if (chats.length) {

          await loadConversation(chats[0].id);

        } else {

          setActiveId(null);
          setMessages([]);
        }

        await refreshDocuments();

      } catch (err) {

        setError(err.message);
      }
    }

    initialize();

  }, []);


  useEffect(() => {

    const timer = setTimeout(() => {

      refreshConversations(search).catch(
        err => setError(err.message)
      );

    }, 300);

    return () => clearTimeout(timer);

  }, [search]);


  useEffect(() => {

    const element = scrollRef.current;

    if (!element) {
      return;
    }

    const distance =
      element.scrollHeight -
      element.scrollTop -
      element.clientHeight;

    if (distance < 350 || !generating) {

      bottomRef.current?.scrollIntoView({
        behavior: generating ? "instant" : "smooth"
      });
    }

  }, [messages, generating]);


  async function createChat() {

    if (busyRef.current) {
      return;
    }

    busyRef.current = true;

    try {

      setError("");

      const chat = await apiRequest(
        "/conversations",
        { method: "POST" }
      );

      chatLoadRef.current++;

      setActiveId(chat.id);
      setMessages([]);
      setInput("");

      await refreshConversations();

    } catch (err) {

      setError(err.message);

    } finally {

      busyRef.current = false;
    }
  }


  async function openChat(id) {

    if (busyRef.current) {
      return;
    }

    busyRef.current = true;

    try {

      setError("");
      await loadConversation(id);

    } catch (err) {

      setError(err.message);

    } finally {

      busyRef.current = false;
    }
  }


  async function renameChat(chat) {

    if (busyRef.current) {
      return;
    }

    const title = window.prompt(
      "Rename conversation",
      chat.title
    );

    if (!title?.trim()) {
      return;
    }

    try {

      await apiRequest(
        `/conversations/${chat.id}`,
        {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            title: title.trim()
          })
        }
      );

      await refreshConversations();

    } catch (err) {

      setError(err.message);
    }
  }


  async function deleteChat(chat) {

    if (busyRef.current) {
      return;
    }

    if (!window.confirm("Delete this conversation?")) {
      return;
    }

    busyRef.current = true;

    try {

      await apiRequest(
        `/conversations/${chat.id}`,
        { method: "DELETE" }
      );

      if (activeId === chat.id) {

        chatLoadRef.current++;

        setActiveId(null);
        setMessages([]);
      }

      await refreshConversations();

    } catch (err) {

      setError(err.message);

    } finally {

      busyRef.current = false;
    }
  }


  async function uploadFiles(files) {

    if (busyRef.current) {
      return;
    }

    const fileList = Array.from(files || []);

    if (!fileList.length) {
      return;
    }

    busyRef.current = true;

    setUploading(true);
    setError("");

    const uploadedIds = [];
    const failures = [];

    try {

      for (let index = 0; index < fileList.length; index++) {

        const file = fileList[index];

        setUploadStatus(
          `Indexing ${index + 1}/${fileList.length}: ${file.name}`
        );

        if (file.size > 20 * 1024 * 1024) {

          failures.push(
            `${file.name}: exceeds 20 MB`
          );

          continue;
        }

        const formData = new FormData();

        formData.append("file", file);

        try {

          const result = await apiRequest(
            "/documents/upload",
            {
              method: "POST",
              body: formData
            }
          );

          uploadedIds.push(
            result.document.id
          );

        } catch (err) {

          failures.push(
            `${file.name}: ${err.message}`
          );
        }
      }

      await refreshDocuments();

      if (uploadedIds.length) {

        setSelectedIds(previous =>
          [...new Set([
            ...previous,
            ...uploadedIds
          ])]
        );

        setDocumentScope("selected");
        setUseDocuments(true);
        setDocumentsOpen(true);
      }

      if (failures.length) {

        setError(failures.join("\n"));
      }

    } catch (err) {

      setError(err.message);

    } finally {

      setUploading(false);
      setUploadStatus("");

      busyRef.current = false;

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  }


  async function deleteDocument(document) {

    if (busyRef.current) {
      return;
    }

    if (
      !window.confirm(
        `Delete ${document.filename} from the document library?`
      )
    ) {
      return;
    }

    busyRef.current = true;

    try {

      const result = await apiRequest(
        `/documents/${document.id}`,
        { method: "DELETE" }
      );

      setSelectedIds(previous =>
        previous.filter(
          id => id !== document.id
        )
      );

      await refreshDocuments();

      if (result.file_removed === false) {

        setError(result.message);
      }

    } catch (err) {

      setError(err.message);

    } finally {

      busyRef.current = false;
    }
  }


  function toggleDocument(id) {

    setDocumentScope("selected");

    setSelectedIds(previous =>

      previous.includes(id)

        ? previous.filter(item => item !== id)

        : [...previous, id]
    );
  }


  async function generate(
    text = input,
    regenerate = false
  ) {

    const question = text.trim();
    if (voice.recording || voice.processing) return;
    voice.stop();

    if (busyRef.current) {
      return;
    }

    if (!regenerate && !question) {
      return;
    }

    if (
      useDocuments &&
      documentScope === "selected" &&
      selectedIds.length === 0 &&
      !/^test\s*:/i.test(question)
    ) {

      setError("Select at least one document.");

      return;
    }

    busyRef.current = true;

    setGenerating(true);
    setError("");

    let chatId = activeId;

    const controller = new AbortController();

    abortRef.current = controller;

    try {

      if (!chatId) {

        const chat = await apiRequest(
          "/conversations",
          { method: "POST" }
        );

        chatId = chat.id;

        setActiveId(chatId);
      }

      const userMessage = {
        id: `user-${Date.now()}`,
        role: "user",
        content: question
      };

      const assistantMessage = {
        id: `assistant-${Date.now()}`,
        role: "assistant",
        content: "",
        model: ""
      };

      setMessages(previous => {

        if (regenerate) {

          return [
            ...previous.slice(0, -1),
            assistantMessage
          ];
        }

        return [
          ...previous,
          userMessage,
          assistantMessage
        ];
      });

      if (!regenerate) {
        setInput("");
      }

      const response = await fetch(
        `${API}/chat`,
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json"
          },

          signal: controller.signal,

          body: JSON.stringify({
            conversation_id: chatId,
            message: question,
            mode,
            regenerate,
            use_documents: useDocuments,
            document_ids:
              documentScope === "all"
                ? null
                : selectedIds
          })
        }
      );

      if (!response.ok) {

        let detail = "Chat request failed.";

        try {

          const data = await response.json();

          if (typeof data.detail === "string") {
            detail = data.detail;
          }

        } catch {}

        throw new Error(detail);
      }

      const model =
        response.headers.get("X-Model") || "";

      if (!response.body) {
        throw new Error("No response stream received.");
      }

      const reader = response.body.getReader();

      const decoder = new TextDecoder();

      let answer = "";

      function updateAnswer() {

        setMessages(previous =>
          previous.map(message =>

            message.id === assistantMessage.id

              ? {
                  ...message,
                  content: answer,
                  model
                }

              : message
          )
        );
      }

      while (true) {

        const { done, value } = await reader.read();

        if (done) {
          break;
        }

        answer += decoder.decode(
          value,
          { stream: true }
        );

        updateAnswer();
      }

      answer += decoder.decode();

      updateAnswer();

      await loadConversation(chatId);

      await refreshConversations();
      if (!controller.signal.aborted) voice.autoSpeak(answer);

    } catch (err) {

      if (err.name === "AbortError") {

        setError(
          "Generation stopped. Backend cleanup may still be running."
        );

      } else {

        setError(err.message);

        if (chatId) {

          await loadConversation(chatId).catch(
            () => {}
          );
        }
      }

    } finally {

      abortRef.current = null;

      setGenerating(false);

      busyRef.current = false;
    }
  }


  function stopGeneration() {

    abortRef.current?.abort();
  }


  function regenerateAnswer() {

    const lastUser = [...messages]
      .reverse()
      .find(message => message.role === "user");

    if (lastUser) {

      generate(
        lastUser.content,
        true
      );
    }
  }


  const online =
    health?.backend === "online" &&
    health?.ollama === "online";

  const suggestions = [
    {
      icon: Code2,
      title: "Programming",
      text: "Write a Python program for binary search and explain its complexity."
    },
    {
      icon: Calculator,
      title: "Mathematics",
      text: "solve: 2*x**2 - 7*x + 3"
    },
    {
      icon: BookOpen,
      title: "Document intelligence",
      text: "Explain the main concepts from my selected documents."
    },
    {
      icon: Database,
      title: "Database systems",
      text: "Explain SQL joins with simple examples."
    }
  ];


  if (studioOpen) return <CodePlayground theme={theme} onBack={() => setStudioOpen(false)} />;

  return (

    <div className={`nexus-app ${theme}`}>

      {sidebarOpen && (

        <aside className="sidebar">

          <div className="brand">

            <div className="brand-icon">
              <img className="personal-logo" src="/logo.webp" alt="Shashwat's AI" />
            </div>

            <div>
              <h2>Shashwat's AI</h2>
              <span>Personal Intelligence</span>
            </div>

          </div>

          <button
            className="primary-button new-chat"
            onClick={createChat}
            disabled={busy}
          >
            <Plus size={18} />
            New conversation
          </button>

          <button className="studio-nav" disabled={busy} onClick={() => { if (!busyRef.current) setStudioOpen(true); }}><Code2 size={18} /> Code Studio</button>

          <div className="search-box">

            <Search size={16} />

            <input
              placeholder="Search conversations"
              value={search}
              onChange={event =>
                setSearch(event.target.value)
              }
            />

          </div>

          <div className="section-label">
            CHAT HISTORY
          </div>

          <div className="conversation-list">

            {conversations.map(chat => (

              <div
                key={chat.id}
                className={
                  `conversation-item ${
                    activeId === chat.id
                      ? "active"
                      : ""
                  }`
                }
              >

                <button
                  className="conversation-title"
                  onClick={() => openChat(chat.id)}
                  disabled={busy}
                >
                  {chat.title}
                </button>

                <button
                  className="icon-button small"
                  title="Rename"
                  disabled={busy}
                  onClick={() => renameChat(chat)}
                >
                  <Pencil size={13} />
                </button>

                <button
                  className="icon-button small danger"
                  title="Delete"
                  disabled={busy}
                  onClick={() => deleteChat(chat)}
                >
                  <Trash2 size={13} />
                </button>

              </div>
            ))}

          </div>

          <div className="sidebar-footer">

            <div className="local-status">
              <span className="status-dot" />
              Local-first AI
            </div>

            <span>Developed by</span>
            <strong>Shashwat Gandhi</strong>
            <small>Version 1.7.0</small>

          </div>

        </aside>
      )}


      <main className="main-panel">

        <header className="topbar">

          <div className="topbar-left">

            <button
              className="icon-button"
              title="Toggle sidebar"
              onClick={() =>
                setSidebarOpen(!sidebarOpen)
              }
            >
              <Menu size={21} />
            </button>

            <div className="topbar-title">
              Shashwat's AI
              <span>v1.7</span>
            </div>

          </div>

          <div className="topbar-right">
            <button className="icon-button" title="Open Code Studio" aria-label="Open Code Studio" disabled={busy} onClick={() => { if (!busyRef.current) setStudioOpen(true); }}><Code2 size={20} /></button>

            <div className="connection-status">

              <span
                className={
                  `status-dot ${online ? "" : "offline"}`
                }
              />

              {online ? "Online" : "Offline"}

            </div>

            <button
              className="icon-button"
              title="Switch theme"
              onClick={() =>
                setTheme(
                  theme === "dark"
                    ? "light"
                    : "dark"
                )
              }
            >
              {theme === "dark"
                ? <Sun size={19} />
                : <Moon size={19} />}
            </button>

            <button
              className="icon-button"
              title="Toggle document library"
              onClick={() =>
                setDocumentsOpen(!documentsOpen)
              }
            >
              <PanelRight size={20} />
            </button>

          </div>

        </header>


        {error && (

          <div className="error-banner">

            <span>{error}</span>

            <button
              className="icon-button"
              onClick={() => setError("")}
            >
              <X size={16} />
            </button>

          </div>
        )}


        <div
          className="chat-scroll"
          ref={scrollRef}
        >

          {messages.length === 0 && (

            <div className="welcome">

              <div className="welcome-logo">
                <img className="personal-logo" src="/logo.webp" alt="Shashwat's AI" />
              </div>

              <div className="welcome-eyebrow">
                YOUR PERSONAL OFFLINE AI
              </div>

              <h1>Intelligence, without limits.</h1>

              <p>
                Code, learn, solve problems and explore
                your own knowledge base.
              </p>

              <div className="suggestion-grid">

                {suggestions.map(item => (

                  <button
                    key={item.title}
                    className="suggestion-card"
                    disabled={busy}
                    onClick={() => {

                      if (
                        item.title ===
                        "Document intelligence"
                      ) {

                        setUseDocuments(true);
                        setDocumentsOpen(true);
                      }

                      setInput(item.text);
                    }}
                  >

                    <item.icon size={21} />

                    <strong>{item.title}</strong>

                    <span>{item.text}</span>

                  </button>
                ))}

              </div>

            </div>
          )}


          <div className="messages">

            {messages.map((message, index) => (

              <div
                key={message.id || index}
                className={`message ${message.role}`}
              >

                {message.role === "assistant" && (

                  <div className="assistant-avatar">
                    <img className="personal-logo" src="/logo.webp" alt="Shashwat's AI" />
                  </div>
                )}

                <div className="message-body">

                  {message.role === "assistant" && (

                    <div className="message-heading">

                      <strong>Shashwat's AI</strong>

                      {message.model && (

                        <span className="model-label">
                          {MODELS[message.model] ||
                            message.model}
                        </span>
                      )}

                    </div>
                  )}

                  {message.role === "user" ? (

                    <div className="user-text">
                      {message.content}
                    </div>

                  ) : message.content ? (

                    <MarkdownAnswer
                      content={message.content}
                    />

                  ) : (

                    <div className="thinking">
                      <LoaderCircle size={17} />
                      Processing your request...
                    </div>
                  )}

                  {message.role === "assistant" &&
                    message.content && (

                    <div className="message-actions">

                      <CopyButton
                        text={message.content}
                      />
                      <SpeakButton voice={voice} text={message.content} disabled={busy} />

                      {index === messages.length - 1 &&
                        !generating && (

                        <button
                          className="icon-button"
                          title="Regenerate response"
                          disabled={busy}
                          onClick={regenerateAnswer}
                        >
                          <RefreshCw size={15} />
                        </button>
                      )}

                    </div>
                  )}

                </div>

              </div>
            ))}

          </div>

          <div ref={bottomRef} />

        </div>


        <div className="composer-area">

          {useDocuments && (

            <div className="document-mode-banner">

              <BookOpen size={15} />

              <span>
                {documentScope === "all"
                  ? `Searching all ${documents.length} documents`
                  : `${selectedIds.length} selected documents`}
              </span>

              <button
                className="icon-button small"
                disabled={busy}
                onClick={() => setUseDocuments(false)}
                title="Disable document mode"
              >
                <X size={15} />
              </button>

            </div>
          )}

          <div className="composer">

            <textarea
              placeholder="Ask Shashwat's AI anything..."
              value={input}
              disabled={generating}
              onChange={event =>
                setInput(event.target.value)
              }
              onKeyDown={event => {

                if (
                  event.key === "Enter" &&
                  !event.shiftKey &&
                  !event.nativeEvent.isComposing
                ) {

                  event.preventDefault();

                  generate();
                }
              }}
            />

            <VoiceControls voice={voice} disabled={generating || uploading} />
            <div className="composer-controls">

              <div className="composer-options">

                <select
                  value={mode}
                  disabled={busy}
                  onChange={event =>
                    setMode(event.target.value)
                  }
                >
                  <option value="auto">Auto mode</option>
                  <option value="fast">Fast coding</option>
                  <option value="advanced">Advanced coding</option>
                  <option value="general">General AI</option>
                </select>

                <button
                  className={
                    `document-toggle ${
                      useDocuments ? "enabled" : ""
                    }`
                  }
                  disabled={busy}
                  onClick={() => {

                    setUseDocuments(!useDocuments);

                    if (!useDocuments) {
                      setDocumentsOpen(true);
                    }
                  }}
                >
                  <BookOpen size={15} />
                  Documents
                </button>

              </div>

              {generating ? (

                <button
                  className="send-button stop"
                  title="Stop generation"
                  onClick={stopGeneration}
                >
                  <Square size={17} />
                </button>

              ) : (

                <button
                  className="send-button"
                  title="Send message"
                  disabled={
                    !input.trim() ||
                    busy
                  }
                  onClick={() => generate()}
                >
                  <Send size={18} />
                </button>
              )}

            </div>

          </div>

          <div className="composer-footer">
            Shashwat's AI runs locally. Verify important information.
          </div>

        </div>

      </main>


      {documentsOpen && (

        <aside className="documents-panel">

          <div className="documents-header">

            <div>
              <h3>Knowledge base</h3>
              <p>Your local document library</p>
            </div>

            <button
              className="icon-button"
              onClick={() => setDocumentsOpen(false)}
              title="Close document panel"
            >
              <X size={18} />
            </button>

          </div>


          <div
            className={
              `drop-zone ${dragging ? "dragging" : ""}`
            }
            onDragOver={event => {

              event.preventDefault();

              if (!busy) {
                setDragging(true);
              }
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={event => {

              event.preventDefault();

              setDragging(false);

              uploadFiles(event.dataTransfer.files);
            }}
          >

            {uploading
              ? <LoaderCircle
                  className="spin"
                  size={29}
                />
              : <UploadCloud size={29} />}

            <strong>
              {uploading
                ? "Processing documents"
                : "Drag and drop files"}
            </strong>

            <span>
              {uploading
                ? uploadStatus
                : "PDF, DOCX, TXT, code and more"}
            </span>

            <small>Maximum 20 MB per file</small>

          </div>


          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept={ACCEPTED_FILES}
            hidden
            onChange={event =>
              uploadFiles(event.target.files)
            }
          />

          <button
            className="primary-button upload-button"
            disabled={busy}
            onClick={() =>
              fileInputRef.current?.click()
            }
          >
            <Plus size={17} />
            Upload documents
          </button>


          <div className="document-stats">

            <div>
              <strong>
                {statistics?.documents || 0}
              </strong>
              <span>Documents</span>
            </div>

            <div>
              <strong>
                {statistics?.chunks || 0}
              </strong>
              <span>Chunks</span>
            </div>

          </div>


          <div className="scope-options">

            <label>

              <input
                type="radio"
                name="document-scope"
                checked={documentScope === "all"}
                disabled={busy}
                onChange={() =>
                  setDocumentScope("all")
                }
              />

              All documents

            </label>

            <label>

              <input
                type="radio"
                name="document-scope"
                checked={documentScope === "selected"}
                disabled={busy}
                onChange={() =>
                  setDocumentScope("selected")
                }
              />

              Selected documents

            </label>

          </div>


          <div className="section-label">
            INDEXED DOCUMENTS
          </div>

          <div className="document-list">

            {documents.length === 0 && (

              <div className="empty-documents">
                <FileText size={30} />
                <p>No documents uploaded yet.</p>
              </div>
            )}

            {documents.map(document => (

              <div
                key={document.id}
                className={
                  `document-card ${
                    documentScope === "all" ||
                    selectedIds.includes(document.id)
                      ? "selected"
                      : ""
                  }`
                }
              >

                <input
                  type="checkbox"
                  checked={
                    documentScope === "all" ||
                    selectedIds.includes(document.id)
                  }
                  disabled={
                    busy ||
                    documentScope === "all"
                  }
                  onChange={() =>
                    toggleDocument(document.id)
                  }
                  aria-label={`Select ${document.filename}`}
                />

                <FileText
                  className="file-icon"
                  size={21}
                />

                <div className="document-info">

                  <strong title={document.filename}>
                    {document.filename}
                  </strong>

                  <span>
                    {formatSize(document.file_size)}
                    {" · "}
                    {document.chunk_count} chunks
                  </span>

                  <small>Indexed locally</small>

                </div>

                <button
                  className="icon-button danger"
                  title="Delete document"
                  disabled={busy}
                  onClick={() =>
                    deleteDocument(document)
                  }
                >
                  <Trash2 size={15} />
                </button>

              </div>
            ))}

          </div>

          <div className="document-footer">

            <Database size={16} />

            <div>
              <strong>Local vector storage</strong>
              <span>Nomic Embed Text · 768 dimensions</span>
            </div>

          </div>

        </aside>
      )}

    </div>
  );
}

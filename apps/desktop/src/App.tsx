import { useEffect, useMemo, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import { ChevronLeft, ChevronRight, FilePlus2, PanelLeftClose, PanelRightClose, Play, Settings, ZoomIn, ZoomOut } from "lucide-react";
import { api, type ApiProviders, type Paper, type QaMessage, type QaSession, type SelectionPayload, type TranslationJob } from "./api";
import { AiPane } from "./components/AiPane";
import { PdfReader } from "./components/PdfReader";
import { SettingsPane } from "./components/SettingsPane";
import { finalJobStates } from "./constants";

function isTauriRuntime(): boolean {
  return "__TAURI_INTERNALS__" in window;
}

export function App() {
  const [health, setHealth] = useState<string>("starting");
  const [papers, setPapers] = useState<Paper[]>([]);
  const [activePaper, setActivePaper] = useState<Paper | null>(null);
  const [jobs, setJobs] = useState<TranslationJob[]>([]);
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [jobLog, setJobLog] = useState("");
  const [qaSessions, setQaSessions] = useState<QaSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<QaMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [selection, setSelection] = useState<SelectionPayload | null>(null);
  const [page, setPage] = useState(1);
  const [zoom, setZoom] = useState(1);
  const [leftOpen, setLeftOpen] = useState(true);
  const [rightOpen, setRightOpen] = useState(true);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [providers, setProviders] = useState<ApiProviders | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function refreshPapers() {
    const list = await api.listPapers();
    setPapers(list);
    if (!activePaper && list.length > 0) {
      setActivePaper(list[0]);
      setPage(list[0].last_page || 1);
    }
  }

  async function refreshPaperRelated(paper: Paper | null) {
    if (!paper) {
      setJobs([]);
      setQaSessions([]);
      setMessages([]);
      return;
    }
    const [paperJobs, sessions] = await Promise.all([api.listTranslations(paper.id), api.listQaSessions(paper.id)]);
    setJobs(paperJobs);
    setActiveJobId((current) => current ?? paperJobs[0]?.id ?? null);
    setQaSessions(sessions);
    const nextSessionId = activeSessionId ?? sessions[0]?.id ?? null;
    setActiveSessionId(nextSessionId);
    if (nextSessionId) {
      setMessages(await api.listQaMessages(nextSessionId));
    } else {
      setMessages([]);
    }
  }

  useEffect(() => {
    let cancelled = false;
    async function boot() {
      try {
        const status = await api.health();
        if (cancelled) return;
        setHealth(`${status.status} ${status.version}`);
        await refreshPapers();
        setProviders(await api.getApiProviders());
      } catch (err) {
        if (!cancelled) {
          setHealth("offline");
          setError(err instanceof Error ? err.message : String(err));
        }
      }
    }
    boot();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    refreshPaperRelated(activePaper).catch((err) => setError(err instanceof Error ? err.message : String(err)));
  }, [activePaper?.id]);

  useEffect(() => {
    if (!activeJobId) return;
    const jobId = activeJobId;
    let stopped = false;
    async function tick() {
      const job = await api.getTranslation(jobId);
      if (stopped) return;
      setJobs((current) => current.map((item) => (item.id === job.id ? job : item)));
      setJobLog(await api.translationLog(job.id));
    }
    tick().catch((err) => setError(err instanceof Error ? err.message : String(err)));
    const handle = window.setInterval(() => {
      const job = jobs.find((item) => item.id === activeJobId);
      if (!job || !finalJobStates.has(job.status)) {
        tick().catch((err) => setError(err instanceof Error ? err.message : String(err)));
      }
    }, 900);
    return () => {
      stopped = true;
      window.clearInterval(handle);
    };
  }, [activeJobId, jobs]);

  async function chooseAndImport() {
    try {
      setError(null);
      let path: string | null = null;
      if (isTauriRuntime()) {
        path = await invoke<string | null>("pick_pdf_file");
      } else {
        path = window.prompt("PDF path")?.trim() || null;
      }
      if (!path) return;
      const imported = await api.importPaper(path);
      await refreshPapers();
      setActivePaper(imported);
      setPage(imported.last_page || 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  async function startTranslation(mockOutcome: "success" | "fail" = "success") {
    if (!activePaper) return;
    try {
      const job = await api.createTranslation(activePaper.id, mockOutcome);
      setJobs((current) => [job, ...current]);
      setActiveJobId(job.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  async function cancelJob(jobId: string) {
    const job = await api.cancelTranslation(jobId);
    setJobs((current) => current.map((item) => (item.id === job.id ? job : item)));
  }

  async function sendQuestion() {
    if (!activePaper || !question.trim()) return;
    try {
      const result = await api.ask(activePaper.id, question.trim(), activeSessionId, selection);
      setActiveSessionId(result.session.id);
      setMessages(result.messages);
      setQuestion("");
      setSelection(null);
      setQaSessions(await api.listQaSessions(activePaper.id));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  async function saveProviders() {
    if (!providers) return;
    try {
      setProviders(await api.saveApiProviders(providers));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  const activeJob = useMemo(() => jobs.find((item) => item.id === activeJobId) ?? null, [jobs, activeJobId]);

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">DeepPaperReader</div>
        <button className="tool-button" onClick={() => setLeftOpen((value) => !value)} title="左栏">
          <PanelLeftClose size={18} />
        </button>
        <button className="tool-button primary" onClick={chooseAndImport} title="导入 PDF">
          <FilePlus2 size={18} />
          <span>导入</span>
        </button>
        <button className="tool-button" onClick={() => setPage((value) => Math.max(1, value - 1))} title="上一页">
          <ChevronLeft size={18} />
        </button>
        <div className="page-chip">{page}</div>
        <button className="tool-button" onClick={() => setPage((value) => value + 1)} title="下一页">
          <ChevronRight size={18} />
        </button>
        <button className="tool-button" onClick={() => setZoom((value) => Math.max(0.5, Number((value - 0.1).toFixed(2))))} title="缩小">
          <ZoomOut size={18} />
        </button>
        <div className="page-chip">{Math.round(zoom * 100)}%</div>
        <button className="tool-button" onClick={() => setZoom((value) => Math.min(2, Number((value + 0.1).toFixed(2))))} title="放大">
          <ZoomIn size={18} />
        </button>
        <button className="tool-button" onClick={() => startTranslation("success")} disabled={!activePaper} title="mock 翻译">
          <Play size={18} />
          <span>翻译</span>
        </button>
        <button className="tool-button" onClick={() => setRightOpen((value) => !value)} title="AI 面板">
          <PanelRightClose size={18} />
        </button>
        <button className="tool-button" onClick={() => setSettingsOpen((value) => !value)} title="设置">
          <Settings size={18} />
        </button>
        <div className="status-pill">{health}</div>
      </header>

      {error ? <div className="error-bar">{error}</div> : null}

      <main className={`workspace ${leftOpen ? "" : "left-collapsed"} ${rightOpen ? "" : "right-collapsed"}`}>
        {leftOpen ? (
          <aside className="left-pane">
            <section className="pane-section">
              <div className="section-title">论文库</div>
              <div className="paper-list">
                {papers.map((paper) => (
                  <button
                    key={paper.id}
                    className={`paper-item ${activePaper?.id === paper.id ? "active" : ""}`}
                    onClick={() => {
                      setActivePaper(paper);
                      setPage(paper.last_page || 1);
                    }}
                  >
                    <span className="paper-title">{paper.title || paper.original_filename}</span>
                    <span className="paper-meta">{paper.page_count ?? "-"} 页</span>
                  </button>
                ))}
              </div>
            </section>
            <section className="pane-section">
              <div className="section-title">翻译任务</div>
              <div className="job-list">
                {jobs.map((job) => (
                  <button key={job.id} className={`job-item ${activeJobId === job.id ? "active" : ""}`} onClick={() => setActiveJobId(job.id)}>
                    <span>{job.status}</span>
                    <span>{job.progress}%</span>
                  </button>
                ))}
              </div>
            </section>
          </aside>
        ) : null}

        <section className="reader-pane">
          {activePaper ? (
            <>
              {activePaper.unsupported_reason ? <div className="warning-strip">{activePaper.unsupported_reason}</div> : null}
              <PdfReader
                paper={activePaper}
                page={page}
                zoom={zoom}
                onPageChange={async (nextPage) => {
                  setPage(nextPage);
                  setActivePaper(await api.updatePaper(activePaper.id, { last_page: nextPage }));
                }}
                onSelection={(text) => setSelection({ page, text, rects: [] })}
              />
            </>
          ) : (
            <div className="empty-reader">
              <FilePlus2 size={32} />
              <button className="tool-button primary" onClick={chooseAndImport}>
                导入 PDF
              </button>
            </div>
          )}
        </section>

        {rightOpen ? (
          <aside className="right-pane">
            {settingsOpen ? (
              <SettingsPane providers={providers} onChange={setProviders} onSave={saveProviders} />
            ) : (
              <AiPane
                activeJob={activeJob}
                jobLog={jobLog}
                messages={messages}
                sessions={qaSessions}
                activeSessionId={activeSessionId}
                question={question}
                selection={selection}
                onCancelJob={cancelJob}
                onQuestionChange={setQuestion}
                onSendQuestion={sendQuestion}
                onSessionSelect={async (sessionId) => {
                  setActiveSessionId(sessionId);
                  setMessages(await api.listQaMessages(sessionId));
                }}
                onCitationClick={(nextPage) => setPage(nextPage)}
              />
            )}
          </aside>
        ) : null}
      </main>
    </div>
  );
}

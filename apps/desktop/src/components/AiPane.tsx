import { Bot, Square } from "lucide-react";
import { type QaMessage, type QaSession, type SelectionPayload, type TranslationJob } from "../api";
import { finalJobStates } from "../constants";

function parseCitations(message: QaMessage): Array<{ page: number; quote: string }> {
  if (!message.citations_json) return [];
  try {
    return JSON.parse(message.citations_json);
  } catch {
    return [];
  }
}

export function AiPane({
  activeJob,
  jobLog,
  messages,
  sessions,
  activeSessionId,
  question,
  selection,
  onCancelJob,
  onQuestionChange,
  onSendQuestion,
  onSessionSelect,
  onCitationClick,
}: {
  activeJob: TranslationJob | null;
  jobLog: string;
  messages: QaMessage[];
  sessions: QaSession[];
  activeSessionId: string | null;
  question: string;
  selection: SelectionPayload | null;
  onCancelJob: (jobId: string) => void;
  onQuestionChange: (value: string) => void;
  onSendQuestion: () => void;
  onSessionSelect: (sessionId: string) => void;
  onCitationClick: (page: number) => void;
}) {
  return (
    <div className="ai-pane">
      <section className="pane-section">
        <div className="section-title">任务</div>
        {activeJob ? (
          <div className="task-box">
            <div className="task-row">
              <span>{activeJob.status}</span>
              <span>{activeJob.progress}%</span>
            </div>
            <div className="progress-track">
              <div className="progress-fill" style={{ width: `${activeJob.progress}%` }} />
            </div>
            {!finalJobStates.has(activeJob.status) ? (
              <button className="tool-button danger" onClick={() => onCancelJob(activeJob.id)}>
                <Square size={16} />
                <span>取消</span>
              </button>
            ) : null}
            <pre className="log-box">{jobLog}</pre>
          </div>
        ) : (
          <div className="muted-line">无任务</div>
        )}
      </section>

      <section className="pane-section sessions">
        <div className="section-title">问答</div>
        <div className="session-row">
          {sessions.slice(0, 3).map((session) => (
            <button key={session.id} className={`session-tab ${activeSessionId === session.id ? "active" : ""}`} onClick={() => onSessionSelect(session.id)}>
              {session.title || "会话"}
            </button>
          ))}
        </div>
      </section>

      <section className="message-list">
        {messages.map((message) => (
          <div key={message.id} className={`message ${message.role}`}>
            <div>{message.content}</div>
            {parseCitations(message).map((citation, index) => (
              <button key={`${message.id}-${index}`} className="citation" onClick={() => onCitationClick(citation.page)}>
                p.{citation.page} {citation.quote}
              </button>
            ))}
          </div>
        ))}
      </section>

      <div className="composer">
        {selection ? <div className="selection-chip">p.{selection.page} {selection.text.slice(0, 80)}</div> : null}
        <textarea value={question} onChange={(event) => onQuestionChange(event.target.value)} placeholder="Ask" />
        <button className="tool-button primary" onClick={onSendQuestion}>
          <Bot size={18} />
          <span>发送</span>
        </button>
      </div>
    </div>
  );
}

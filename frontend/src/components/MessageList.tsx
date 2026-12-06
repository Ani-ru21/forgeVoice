import { ChatMessage } from "../types/workspace";

interface MessageListProps {
  messages: ChatMessage[];
  selectedCitationId: string | null;
  onSelectCitation: (citationId: string) => void;
}

const ROLE_LABELS: Record<ChatMessage["role"], string> = {
  user: "Engineer",
  assistant: "ForgeVoice",
  system: "System Notice",
};

export function MessageList({
  messages,
  selectedCitationId,
  onSelectCitation,
}: MessageListProps) {
  return (
    <div className="message-list" role="log" aria-label="Conversation history">
      {messages.map((msg) => (
        <article
          key={msg.messageId}
          className={`message-card message-card--${msg.role}`}
        >
          <div className="message-card__meta">
            <span className="message-card__role">{ROLE_LABELS[msg.role]}</span>
            <div className="message-card__tags">
              {msg.languageHint && (
                <span className="badge badge--lang">
                  {msg.languageHint.toUpperCase()}
                </span>
              )}
              {msg.wasInterrupted && (
                <span className="badge badge--warn">Interrupted (Barge-In)</span>
              )}
              <time className="message-card__time">{msg.timestamp}</time>
            </div>
          </div>

          <div className="message-card__body">{msg.content.split(/(```[\s\S]*?```)/g).map((part, index) => part.startsWith("```") ? <pre key={index}><code>{part.replace(/^```\w*\n?/, "").replace(/```$/, "")}</code></pre> : <p key={index}>{part}</p>)}</div>

          {msg.conflicts.length > 0 && (
            <div className="message-card__conflicts">
              {msg.conflicts.map((conflict) => (
                <div key={conflict.conflictId} className="conflict-inline">
                  <strong>Conflict Detected ({conflict.topic}):</strong>{" "}
                  {conflict.summary}
                </div>
              ))}
            </div>
          )}

          {msg.citations.length > 0 && (
            <div className="message-card__citations">
              {msg.citations.map((citation) => (
                <button
                  key={citation.citationId}
                  type="button"
                  className={`citation-chip ${
                    selectedCitationId === citation.citationId
                      ? "citation-chip--selected"
                      : ""
                  } ${citation.isOutdated ? "citation-chip--outdated" : ""}`}
                  onClick={() => onSelectCitation(citation.citationId)}
                >
                  <span>{citation.sourceId}</span>
                  <span>{citation.version}</span>
                  {citation.isOutdated && <span>(Outdated)</span>}
                </button>
              ))}
            </div>
          )}
        </article>
      ))}
    </div>
  );
}

import { Citation, ConflictNotice } from "../types/workspace";

interface CitationsPanelProps {
  citations: Citation[];
  conflicts: ConflictNotice[];
  selectedCitationId: string | null;
  onSelectCitation: (citationId: string) => void;
}

export function CitationsPanel({
  citations,
  conflicts,
  selectedCitationId,
  onSelectCitation,
}: CitationsPanelProps) {
  return (
    <section className="panel" aria-label="Source Citations and Conflicts">
      <div className="panel__header">
        <div>
          <h2 className="panel__title">Source Citations &amp; Conflicts</h2>
          <p className="panel__caption">
            Version-aware synthetic sources (pgvector RAG deferred)
          </p>
        </div>
        <span className="badge badge--subtle">{citations.length} cited</span>
      </div>

      {conflicts.length > 0 && (
        <div className="conflict-list">
          {conflicts.map((conflict) => (
            <div key={conflict.conflictId} className="conflict-banner">
              <div className="conflict-banner__header">
                <strong>Version Conflict: {conflict.topic}</strong>
                <span className="badge badge--warn">
                  {conflict.severity.toUpperCase()}
                </span>
              </div>
              <p>{conflict.summary}</p>
              {conflict.recommendedSourceId && (
                <p className="conflict-banner__rec">
                  Recommended canonical source:{" "}
                  <code>{conflict.recommendedSourceId}</code>
                </p>
              )}
            </div>
          ))}
        </div>
      )}

      <div className="citation-list">
        {citations.map((citation) => {
          const isSelected = citation.citationId === selectedCitationId;
          return (
            <article
              key={citation.citationId}
              className={`citation-card ${
                isSelected ? "citation-card--selected" : ""
              } ${citation.isOutdated ? "citation-card--outdated" : ""}`}
              onClick={() => onSelectCitation(citation.citationId)}
            >
              <div className="citation-card__top">
                <span className="citation-card__id">
                  {citation.sourceId} · {citation.version}
                </span>
                <div className="citation-card__badges">
                  <span className="badge badge--subtle">
                    {citation.sourceType.replace("_", " ")}
                  </span>
                  {citation.isOutdated ? (
                    <span className="badge badge--warn">Superseded</span>
                  ) : (
                    <span className="badge badge--ok">Active</span>
                  )}
                </div>
              </div>

              <h3 className="citation-card__title">{citation.title}</h3>
              <p className="citation-card__section">{citation.section}</p>
              <blockquote className="citation-card__excerpt">
                “{citation.excerpt}”
              </blockquote>

              <div className="citation-card__footer">
                <span>
                  Relevance: {(citation.relevanceScore * 100).toFixed(0)}%
                </span>
                <span>Updated: {citation.updatedAt.slice(0, 10)}</span>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}

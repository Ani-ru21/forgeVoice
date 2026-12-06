import { useState } from "react";
import { ActionStatus, ProposedAction } from "../types/workspace";

interface ProposedActionsPanelProps {
  actions: ProposedAction[];
  onReviewAction: (
    actionId: string,
    decision: "approved" | "rejected",
    note?: string
  ) => void;
}

const STATUS_BADGE: Record<ActionStatus, { label: string; className: string }> = {
  pending_approval: { label: "Pending Approval", className: "badge--warn" },
  approved: { label: "Approved", className: "badge--ok" },
  rejected: { label: "Rejected", className: "badge--danger" },
  executed: { label: "Executed", className: "badge--ok" },
};

export function ProposedActionsPanel({
  actions,
  onReviewAction,
}: ProposedActionsPanelProps) {
  const [notesByAction, setNotesByAction] = useState<Record<string, string>>({});

  return (
    <section className="panel" aria-label="Proposed Actions Approval Queue">
      <div className="panel__header">
        <div>
          <h2 className="panel__title">Proposed Actions</h2>
          <p className="panel__caption">
            Human approval is required before any external ticket is created
          </p>
        </div>
        <span className="badge badge--subtle">
          {actions.filter((a) => a.status === "pending_approval").length} pending
        </span>
      </div>

      <div className="guardrail-notice">
        <strong>Safety guardrail:</strong> This queue only drafts actions. The
        backend performs the GitHub call after an explicit approval.
      </div>

      <div className="action-list">
        {actions.map((action) => {
          const badge = STATUS_BADGE[action.status];
          const isPending = action.status === "pending_approval";
          return (
            <article key={action.actionId} className="action-card">
              <div className="action-card__top">
                <span className="action-card__id">
                  {action.actionId} · {action.targetRepository}
                </span>
                <span className={`badge ${badge.className}`}>{badge.label}</span>
              </div>

              <h3 className="action-card__title">{action.title}</h3>
              <p className="action-card__desc">{action.description}</p>
              {action.evidence.length > 0 && <div className="action-card__evidence"><strong>Evidence</strong>{action.evidence.map((item) => <span key={item}>{item}</span>)}</div>}

              <div className="action-card__meta">
                <span>Sources: {action.sourceCitations.join(", ")}</span>
                <div className="action-card__labels">
                  {action.labels.map((label) => (
                    <span key={label} className="label-chip">
                      {label}
                    </span>
                  ))}
                </div>
              </div>

              {isPending ? (
                <div className="action-card__controls">
                  <input
                    type="text"
                    className="action-note-input"
                    placeholder="Optional reviewer note..."
                    value={notesByAction[action.actionId] ?? ""}
                    onChange={(e) =>
                      setNotesByAction((prev) => ({
                        ...prev,
                        [action.actionId]: e.target.value,
                      }))
                    }
                  />
                  <div className="action-card__buttons">
                    <button
                      type="button"
                      className="btn btn--primary btn--sm"
                      onClick={() => {
                        if (window.confirm("Approve this action? The backend may create a GitHub issue in the configured repository.")) onReviewAction(
                          action.actionId,
                          "approved",
                          notesByAction[action.actionId]
                        );
                      }}
                    >
                      Approve Draft
                    </button>
                    <button
                      type="button"
                      className="btn btn--danger btn--sm"
                      onClick={() =>
                        onReviewAction(
                          action.actionId,
                          "rejected",
                          notesByAction[action.actionId]
                        )
                      }
                    >
                      Reject
                    </button>
                  </div>
                </div>
              ) : (
                <p className="action-card__audit">
                  Reviewed by <strong>{action.reviewedBy}</strong>:{" "}
                  {action.reviewNote}
                </p>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}

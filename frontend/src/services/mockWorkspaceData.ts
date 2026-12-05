import {
  ChatMessage,
  Citation,
  ConflictNotice,
  ProposedAction,
} from "../types/workspace";

export const MOCK_CITATIONS: Citation[] = [
  {
    citationId: "CIT-001",
    sourceId: "SRC-RB-204",
    title: "HIL Test Rig Thermal Shutdown Runbook",
    sourceType: "runbook",
    version: "v2.4",
    section: "Section 3.2 — Rev-C Thermal Cutoff",
    excerpt:
      "Set thermal warning at 72°C and hard cutoff at 78°C for Rev-C FPGA assemblies; enforce a 150 ms 24V rail sequencing delay.",
    relevanceScore: 0.94,
    updatedAt: "2026-11-12T09:30:00Z",
    isOutdated: false,
  },
  {
    citationId: "CIT-002",
    sourceId: "SRC-WK-109",
    title: "Lab Bench Power & Thermal Limits (Legacy Wiki)",
    sourceType: "wiki",
    version: "v1.1",
    section: "Thermal Thresholds",
    excerpt:
      "Hard thermal shutdown configured at 85°C; immediate 24V power-on allowed for legacy Rev-A/B fixtures.",
    relevanceScore: 0.71,
    updatedAt: "2025-04-18T14:15:00Z",
    isOutdated: true,
  },
  {
    citationId: "CIT-003",
    sourceId: "SRC-GH-412",
    title: "GitHub Issue #412: Intermittent CAN bus CRC errors under load",
    sourceType: "github_issue",
    version: "open",
    section: "Bench Reproduction Notes",
    excerpt:
      "Verify jumper J4 120-ohm termination on Rack B harness when observing CRC drops above 80% bus load.",
    relevanceScore: 0.85,
    updatedAt: "2026-11-28T16:45:00Z",
    isOutdated: false,
  },
];

export const MOCK_CONFLICTS: ConflictNotice[] = [
  {
    conflictId: "CONF-001",
    topic: "Rev-C Thermal Cutoff & 24V Sequencing",
    summary:
      "Legacy Wiki v1.1 (SRC-WK-109) lists 85°C and 0 ms delay, contradicting active Runbook v2.4 (SRC-RB-204) which enforces 78°C and a 150 ms 24V delay.",
    conflictingSourceIds: ["SRC-RB-204", "SRC-WK-109"],
    recommendedSourceId: "SRC-RB-204",
    severity: "warning",
  },
];

export const INITIAL_MOCK_MESSAGES: ChatMessage[] = [
  {
    messageId: "msg-001",
    role: "system",
    content:
      "Mock Workspace Active: Voice streaming (Gemini Live), pgvector RAG, and GitHub Issues API are not connected in this foundation build. All messages below use synthetic engineering lab data.",
    timestamp: "19:30:00",
    citations: [],
    conflicts: [],
  },
  {
    messageId: "msg-002",
    role: "user",
    languageHint: "en-hi",
    content:
      "Bench 3 pe Rev-C FPGA board test kar rahe hain — thermal cutoff aur 24V rail sequence kya hona chahiye?",
    timestamp: "19:31:12",
    citations: [],
    conflicts: [],
  },
  {
    messageId: "msg-003",
    role: "assistant",
    languageHint: "en",
    content:
      "For Rev-C FPGA assemblies, follow active Runbook SRC-RB-204 (v2.4): set warning at 72°C, hard thermal shutdown at 78°C, and enforce a 150 ms 24V rail sequencing delay. Note: Legacy Wiki SRC-WK-109 (v1.1) still states 85°C with no delay — that guidance is superseded for Rev-C hardware. I drafted a GitHub issue proposal (ACT-101) to align the legacy wiki, awaiting your approval.",
    timestamp: "19:31:15",
    citations: [MOCK_CITATIONS[0], MOCK_CITATIONS[1]],
    conflicts: [MOCK_CONFLICTS[0]],
  },
  {
    messageId: "msg-004",
    role: "user",
    languageHint: "en-kn",
    content:
      "Rack B CAN bus alli CRC errors bartha ide at 1 Mbps — yaav open issue ide?",
    timestamp: "19:32:04",
    citations: [],
    conflicts: [],
  },
  {
    messageId: "msg-005",
    role: "assistant",
    languageHint: "en",
    content:
      "Open GitHub Issue #412 (SRC-GH-412) documents intermittent CAN bus CRC errors above 80% bus load when jumper J4 (120-ohm termination) is open on Rack B. Check J4 continuity before replacing the transceiver. Proposal ACT-102 is queued if you want to add this check to the diagnostics SOP.",
    timestamp: "19:32:08",
    citations: [MOCK_CITATIONS[2]],
    conflicts: [],
  },
];

export const INITIAL_MOCK_ACTIONS: ProposedAction[] = [
  {
    actionId: "ACT-101",
    actionType: "create_github_issue",
    title: "Update Legacy Bench Wiki v1.1 to match Rev-C 78°C thermal limit",
    description:
      "SRC-WK-109 lists 85°C / 0 ms delay, conflicting with active Runbook SRC-RB-204 v2.4 (78°C / 150 ms). Draft issue to deprecate legacy threshold.",
    targetRepository: "forgevoice-org/lab-runbooks",
    labels: ["documentation", "safety-limit", "conflict-detected"],
    sourceCitations: ["SRC-RB-204", "SRC-WK-109"],
    status: "pending_approval",
    requiresHumanApproval: true,
    createdAt: "2026-12-03T14:01:15Z",
  },
  {
    actionId: "ACT-102",
    actionType: "create_github_issue",
    title: "Add Rack B J4 termination check to CAN diagnostics SOP",
    description:
      "Reference Issue #412 findings in the Rack B bring-up checklist so lab engineers verify 120-ohm J4 termination first.",
    targetRepository: "forgevoice-org/hil-diagnostics",
    labels: ["can-bus", "sop-update"],
    sourceCitations: ["SRC-GH-412"],
    status: "pending_approval",
    requiresHumanApproval: true,
    createdAt: "2026-12-03T14:02:08Z",
  },
];

export const SAMPLE_PROMPTS: Array<{
  label: string;
  languageHint: "en" | "en-hi" | "en-kn";
  text: string;
}> = [
  {
    label: "EN: Thermal Limit Check",
    languageHint: "en",
    text: "What is the current thermal shutdown threshold for Rev-C FPGA rigs?",
  },
  {
    label: "EN-HI: Bench Power Query",
    languageHint: "en-hi",
    text: "24V rail sequence kitna delay chahiye Rev-C board start karte waqt?",
  },
  {
    label: "EN-KN: CAN Bus Debug",
    languageHint: "en-kn",
    text: "Rack B CAN bus alli CRC drop aadre J4 jumper check madbeka?",
  },
];

// These are query suggestions only. Conversation responses always come from the backend.
export const SAMPLE_PROMPTS: Array<{ label: string; languageHint: "en" | "en-hi" | "en-kn"; text: string }> = [
  { label: "Thermal limit", languageHint: "en", text: "What is the current thermal shutdown threshold for Rev-C FPGA rigs?" },
  { label: "24V sequence", languageHint: "en-hi", text: "24V rail sequence kitna delay chahiye Rev-C board start karte waqt?" },
  { label: "CAN bus debug", languageHint: "en-kn", text: "Rack B CAN bus alli CRC drop aadre J4 jumper check madbeka?" },
];

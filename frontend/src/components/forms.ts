import type { Field } from "./ui";

export const MISTAKE_TYPES = ["edge_case", "off_by_one", "wrong_pattern", "complexity", "implementation", "misread", "concept_gap", "other"];

export const mistakeFields: Field[] = [
  { name: "mistake_type", label: "Type of mistake", type: "select", options: MISTAKE_TYPES },
  { name: "mistake", label: "Mistake made", type: "textarea", required: true },
  { name: "attempted", label: "What I attempted", type: "textarea" },
  { name: "stuck_at", label: "Where I got stuck", type: "textarea" },
  { name: "correct_approach", label: "Correct approach", type: "textarea" },
  { name: "pattern", label: "Important pattern" },
  { name: "complexity", label: "Time complexity" },
  { name: "personal_notes", label: "Personal notes", type: "textarea" },
  { name: "confidence", label: "Confidence now (0-5)", type: "number", min: 0, max: 5 },
  { name: "revisit_date", label: "Revisit on", type: "date" },
];

export const noteFields: Field[] = [
  { name: "title", label: "Title", required: true },
  { name: "kind", label: "Kind", type: "select", options: [["note", "Note"], ["explanation", "Peer explanation"]] },
  { name: "body", label: "Content", type: "textarea" },
  { name: "shared", label: "Share with my group", type: "checkbox" },
];

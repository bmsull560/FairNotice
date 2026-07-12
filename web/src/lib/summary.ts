import type { Language } from "@/lib/i18n";
import type { Receipt } from "@/types";

export function generatePlainTextSummary(receipt: Receipt, lang: Language): string {
  const lines = [
    "FAIR NOTICE RECEIPT",
    `Receipt ID: ${receipt.receipt_id}`,
    `Generated: ${new Date(receipt.generated_at).toLocaleString(lang)}`,
    `Valid Through: ${new Date(receipt.elements.expiration).toLocaleDateString(lang)}`,
    "",
    "THE ANSWER",
    receipt.elements.answer,
    "",
    `Authority Status: ${receipt.elements.authority_status}`,
    `Reliance: ${receipt.elements.reliance_status.protected ? "PROTECTED" : "PARTIAL"}`,
    "",
    "WHAT YOU MUST DO",
    ...receipt.elements.next_actions.map((a) => {
      const deadline = a.deadline ? ` (by ${new Date(a.deadline).toLocaleDateString(lang)})` : "";
      return `- ${a.description}${deadline}`;
    }),
    "",
    "IF YOU MISS THIS DEADLINE",
    ...receipt.elements.consequences.map((c) => `- ${c.description}`),
    "",
    "SOURCES",
    ...receipt.elements.sources.map((s) => `- ${s.citation}`),
    "",
    "RELIANCE PROTECTION",
    receipt.elements.reliance_status.explanation || "",
  ];
  return lines.join("\n");
}

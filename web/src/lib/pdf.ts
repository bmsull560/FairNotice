import { jsPDF } from "jspdf";

import type { Language } from "@/lib/i18n";
import type { Receipt } from "@/types";

export function generateReceiptPDF(receipt: Receipt, lang: Language): jsPDF {
  const doc = new jsPDF({ unit: "pt", format: "letter" });
  const margin = 48;
  let y = margin;

  const setHeader = () => {
    doc.setFontSize(10);
    doc.setTextColor(100);
    doc.text("FAIR NOTICE RECEIPT", margin, y);
    doc.text("[Official Government]", doc.internal.pageSize.getWidth() - margin, y, {
      align: "right",
    });
    y += 14;
  };

  const drawLine = () => {
    y += 6;
    doc.setDrawColor(180);
    doc.line(margin, y, doc.internal.pageSize.getWidth() - margin, y);
    y += 12;
  };

  setHeader();

  doc.setFontSize(20);
  doc.setTextColor(26, 32, 44);
  doc.text("Fair Notice Receipt", margin, y);
  y += 24;

  doc.setFontSize(10);
  doc.setTextColor(80);
  doc.text(`Receipt ID: ${receipt.receipt_id}`, margin, y);
  y += 14;
  doc.text(
    `Generated: ${new Date(receipt.generated_at).toLocaleString(lang)}`,
    margin,
    y
  );
  y += 14;
  doc.text(
    `Valid Through: ${new Date(receipt.elements.expiration).toLocaleDateString(lang)}`,
    margin,
    y
  );
  y += 20;

  drawLine();

  doc.setFontSize(14);
  doc.setTextColor(26, 32, 44);
  doc.text("THE ANSWER", margin, y);
  y += 18;

  doc.setFontSize(11);
  doc.setTextColor(50);
  const answerLines = doc.splitTextToSize(receipt.elements.answer, doc.internal.pageSize.getWidth() - margin * 2);
  doc.text(answerLines, margin, y);
  y += answerLines.length * 13 + 10;

  doc.setFontSize(9);
  doc.setTextColor(100);
  doc.text(`Authority Status: ${receipt.elements.authority_status.toUpperCase()}`, margin, y);
  doc.text(
    `Reliance: ${receipt.elements.reliance_status.protected ? "PROTECTED" : "PARTIAL"}`,
    margin + 220,
    y
  );
  y += 20;

  drawLine();

  doc.setFontSize(14);
  doc.setTextColor(26, 32, 44);
  doc.text("FACTS WE ASSUMED", margin, y);
  y += 18;

  doc.setFontSize(10);
  doc.setTextColor(60);
  const facts = receipt.facts_assumed;
  const factLines = [
    `Employment ended: ${facts.separation_date}`,
    `Employer has ${facts.employer_size} employees`,
    `Separation was ${facts.separation_type}`,
    `Household size: ${facts.household_size}`,
    `Monthly income: $${facts.monthly_income.toLocaleString()}`,
    `Health coverage: ${facts.current_health_coverage ? "Yes" : "No"}`,
  ];
  factLines.forEach((line) => {
    doc.text(`• ${line}`, margin, y);
    y += 13;
  });
  y += 10;

  drawLine();

  doc.setFontSize(14);
  doc.setTextColor(26, 32, 44);
  doc.text("WHAT YOU MUST DO", margin, y);
  y += 18;

  doc.setFontSize(10);
  doc.setTextColor(50);
  receipt.elements.next_actions.forEach((action) => {
    const deadline = action.deadline
      ? ` (by ${new Date(action.deadline).toLocaleDateString(lang)})`
      : "";
    const lines = doc.splitTextToSize(`• ${action.description}${deadline}`, doc.internal.pageSize.getWidth() - margin * 2);
    doc.text(lines, margin, y);
    y += lines.length * 13 + 4;
  });
  y += 10;

  drawLine();

  doc.setFontSize(14);
  doc.setTextColor(26, 32, 44);
  doc.text("IF YOU MISS THIS DEADLINE", margin, y);
  y += 18;

  doc.setFontSize(10);
  doc.setTextColor(50);
  receipt.elements.consequences.forEach((c) => {
    const lines = doc.splitTextToSize(`• ${c.description}`, doc.internal.pageSize.getWidth() - margin * 2);
    doc.text(lines, margin, y);
    y += lines.length * 13 + 4;
  });
  y += 10;

  drawLine();

  doc.setFontSize(14);
  doc.setTextColor(26, 32, 44);
  doc.text("SOURCES", margin, y);
  y += 18;

  doc.setFontSize(9);
  doc.setTextColor(80);
  receipt.elements.sources.forEach((source) => {
    doc.text(source.citation, margin, y);
    y += 12;
  });
  y += 10;

  drawLine();

  doc.setFontSize(14);
  doc.setTextColor(26, 32, 44);
  doc.text("RELIANCE PROTECTION", margin, y);
  y += 18;

  doc.setFontSize(10);
  doc.setTextColor(50);
  const relianceLines = doc.splitTextToSize(
    receipt.elements.reliance_status.explanation || "",
    doc.internal.pageSize.getWidth() - margin * 2
  );
  doc.text(relianceLines, margin, y);

  return doc;
}

export function downloadReceiptPDF(receipt: Receipt, lang: Language): void {
  const doc = generateReceiptPDF(receipt, lang);
  doc.save(`${receipt.receipt_id}.pdf`);
}

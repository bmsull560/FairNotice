export interface DependencyNode {
  id: string;
  type: "rule" | "source" | "dependency";
  label: string;
  jurisdiction?: string;
  life_event?: string;
  version?: string;
  authority_status?: string;
  confidence?: number;
  maintainer?: string;
  url?: string | null;
  description?: string | null;
}

export interface DependencyEdge {
  source: string;
  target: string;
  type: "depends_on" | "cites";
}

export interface DependencyGraph {
  nodes: DependencyNode[];
  edges: DependencyEdge[];
}

export interface AuthorityChain {
  receipt_id: string;
  jurisdiction: string;
  life_event: string;
  legal_version: {
    statutes: string;
    regulations: string;
    guidance: string;
    decisions: string;
  };
  applied_rules: Array<{
    rule_id: string;
    category: string;
    version: string;
    authority_status: string;
    confidence: number;
    sources: Array<{
      citation: string;
      url?: string;
      description?: string;
    }>;
    dependencies: string[];
  }>;
  all_sources: Array<{
    citation: string;
    url?: string;
    description?: string;
  }>;
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const API_KEY = import.meta.env.VITE_API_KEY || "dev-key-1";

async function apiFetch(path: string, options?: RequestInit): Promise<unknown> {
  const sessionToken = typeof window !== "undefined" ? localStorage.getItem("fairnotice_session_token") : null;
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": API_KEY,
      ...(sessionToken ? { "X-Session-Token": sessionToken } : {}),
      ...(options?.headers || {}),
    },
  });

  if (!response.ok) {
    const text = await response.text().catch(() => "Unknown error");
    throw new Error(`API error ${response.status}: ${text}`);
  }

  return response.json();
}

export async function getDependencyGraph(): Promise<DependencyGraph> {
  return apiFetch("/dependencies") as Promise<DependencyGraph>;
}

export async function getReceiptAuthorityChain(receiptId: string): Promise<AuthorityChain> {
  return apiFetch(`/receipts/${receiptId}/authority-chain`) as Promise<AuthorityChain>;
}

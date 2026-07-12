export interface FactPattern {
  jurisdiction: string;
  life_event: string;
  separation_date: string;
  employer_size: number;
  separation_type: "involuntary" | "voluntary" | "reduction_hours";
  household_size: number;
  monthly_income: number;
  current_health_coverage: boolean;
  has_401k: boolean;
  language_preference: "en" | "es";
  domestic_violence_flag?: boolean;
  disability_flag?: boolean;
}

export interface Receipt {
  receipt_id: string;
  version: string;
  generated_at: string;
  legal_version: {
    statutes: string;
    regulations: string;
    guidance: string;
    decisions: string;
  };
  life_event: string;
  jurisdiction: string;
  facts_assumed: FactPattern;
  elements: {
    answer: string;
    next_actions: Array<{
      description: string;
      deadline: string | null;
      where: string | null;
      resource_url: string | null;
    }>;
    consequences: Array<{
      description: string;
      severity: string;
    }>;
    sources: Array<{
      citation: string;
      url?: string;
      description?: string;
    }>;
    authority_status: string;
    reliance_status: {
      protected: boolean;
      remedies: string[];
      conditions: string[];
      explanation?: string;
    };
    human_escalation: {
      available: boolean;
      route: string;
    };
    challenge_route: {
      method: string;
      deadline: string;
    };
    expiration: string;
    change_notification: boolean;
  };
  owner_id?: string | null;
  share_tokens?: string[];
}


export interface EditableRule {
  rule_id: string;
  version: string;
  status: "draft" | "pending" | "published" | "archived";
  effective_date: string;
  category: string;
  description: string;
  conditions: {
    boolean: "and" | "or";
    conditions: Array<{
      field: string;
      operator: string;
      value: unknown;
    }>;
  };
  actions: {
    answer: string;
    next_actions?: Array<{
      description: string;
      deadline?: string | null;
      where?: string | null;
      resource_url?: string | null;
    }>;
    consequences?: Array<{
      description: string;
      severity?: string;
    }>;
  };
  sources: Array<{
    citation: string;
    url?: string;
    description?: string;
  }>;
  authority_status: string;
  confidence: number;
  maintainer: string;
  exceptions: string[];
  created_at?: string;
  updated_at?: string;
  approved_by?: string | null;
  approval_notes?: string | null;
}

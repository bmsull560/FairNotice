export type Availability = "pilot" | "coming_soon" | "phase3";

export interface LifeEventOption {
  id: string;
  labelKey: string;
  availability: Availability;
}

export interface LifeEventCategory {
  id: string;
  titleKey: string;
  events: LifeEventOption[];
}

export const LIFE_EVENT_CATEGORIES: LifeEventCategory[] = [
  {
    id: "employment",
    titleKey: "lifeEventCategories.employment",
    events: [
      { id: "involuntary_job_loss", labelKey: "options.job_loss", availability: "pilot" },
      { id: "hiring_first_employee", labelKey: "options.first_hire", availability: "pilot" },
      { id: "starting_a_business", labelKey: "options.starting_business", availability: "phase3" },
    ],
  },
  {
    id: "family",
    titleKey: "lifeEventCategories.family",
    events: [
      { id: "family_medical_leave", labelKey: "options.family_leave", availability: "phase3" },
      { id: "adoption", labelKey: "options.adoption", availability: "phase3" },
      { id: "domestic_separation", labelKey: "options.domestic_separation", availability: "phase3" },
    ],
  },
  {
    id: "health",
    titleKey: "lifeEventCategories.health",
    events: [
      { id: "disability_diagnosis", labelKey: "options.disability_diagnosis", availability: "phase3" },
      { id: "medicaid_enrollment", labelKey: "options.medicaid_enrollment", availability: "phase3" },
      { id: "medicare_enrollment", labelKey: "options.medicare_enrollment", availability: "phase3" },
    ],
  },
  {
    id: "housing",
    titleKey: "lifeEventCategories.housing",
    events: [
      { id: "eviction_notice", labelKey: "options.eviction_notice", availability: "phase3" },
      { id: "foreclosure", labelKey: "options.foreclosure", availability: "phase3" },
      { id: "rental_assistance", labelKey: "options.rental_assistance", availability: "phase3" },
    ],
  },
  {
    id: "benefits",
    titleKey: "lifeEventCategories.benefits",
    events: [
      { id: "snap_enrollment", labelKey: "options.snap_enrollment", availability: "phase3" },
      { id: "unemployment_claim", labelKey: "options.unemployment_claim", availability: "pilot" },
      { id: "veterans_benefits", labelKey: "options.veterans_benefits", availability: "phase3" },
    ],
  },
];

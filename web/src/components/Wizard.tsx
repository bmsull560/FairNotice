import { useMemo, useState, type ChangeEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Slider } from "@/components/ui/slider";
import { submitAnswers } from "@/lib/api";
import { t, type Language } from "@/lib/i18n";
import { saveReceipt } from "@/lib/storage";
import type { FactPattern, Receipt } from "@/types";
import { ReceiptView } from "./ReceiptView";

type LifeEvent = "involuntary_job_loss" | "hiring_first_employee";
type Step =
  | "language"
  | "lifeEvent"
  | "state"
  | "separation"
  | "hire"
  | "household"
  | "review";

const STEP_ORDER: Record<LifeEvent, Step[]> = {
  involuntary_job_loss: [
    "language",
    "lifeEvent",
    "state",
    "separation",
    "household",
    "review",
  ],
  hiring_first_employee: ["language", "lifeEvent", "state", "hire", "review"],
};

const SUPPORTED_STATES = ["OH", "TX", "FL"];

const EMPTY_FACTS: FactPattern = {
  jurisdiction: "OH",
  life_event: "involuntary_job_loss",
  separation_date: "",
  employer_size: 0,
  separation_type: "involuntary",
  household_size: 1,
  monthly_income: 0,
  current_health_coverage: false,
  has_401k: false,
  language_preference: "en",
};

export function Wizard({ onViewDashboard }: { onViewDashboard: () => void }) {
  const [lang, setLang] = useState<Language>("en");
  const [facts, setFacts] = useState<FactPattern>(EMPTY_FACTS);
  const [step, setStep] = useState<Step>("language");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [loading, setLoading] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const steps = useMemo(
    () => STEP_ORDER[facts.life_event as LifeEvent] ?? STEP_ORDER.involuntary_job_loss,
    [facts.life_event]
  );

  const stepIndex = useMemo(() => steps.indexOf(step), [step, steps]);
  const progress = useMemo(
    () => Math.round(((stepIndex + 1) / steps.length) * 100),
    [stepIndex, steps.length]
  );

  function updateFact<K extends keyof FactPattern>(key: K, value: FactPattern[K]) {
    setFacts((prev) => ({ ...prev, [key]: value }));
    setErrors((prev) => {
      const next = { ...prev };
      delete next[key];
      return next;
    });
  }

  function updateLifeEvent(event: LifeEvent) {
    setFacts((prev) => ({
      ...EMPTY_FACTS,
      life_event: event,
      language_preference: prev.language_preference,
    }));
    setErrors({});
  }

  function validateCurrentStep(): boolean {
    const nextErrors: Record<string, string> = {};

    if (step === "state") {
      if (!facts.jurisdiction.trim()) {
        nextErrors.jurisdiction = t(lang, "errors.required");
      } else if (!SUPPORTED_STATES.includes(facts.jurisdiction.toUpperCase())) {
        nextErrors.jurisdiction = t(lang, "errors.stateNotSupported");
      }
    }

    if (step === "separation") {
      if (!facts.separation_date) {
        nextErrors.separation_date = t(lang, "errors.required");
      } else if (new Date(facts.separation_date) > new Date()) {
        nextErrors.separation_date = t(lang, "errors.futureDate");
      }
      if (!facts.employer_size || facts.employer_size < 1) {
        nextErrors.employer_size = t(lang, "errors.minEmployerSize");
      }
      if (!facts.separation_type) {
        nextErrors.separation_type = t(lang, "errors.required");
      }
    }

    if (step === "hire") {
      if (!facts.separation_date) {
        nextErrors.separation_date = t(lang, "errors.required");
      } else if (new Date(facts.separation_date) > new Date()) {
        nextErrors.separation_date = t(lang, "errors.futureDate");
      }
      if (facts.employer_size < 0) {
        nextErrors.employer_size = t(lang, "errors.minEmployerSize");
      }
    }

    if (step === "household") {
      if (!facts.household_size || facts.household_size < 1) {
        nextErrors.household_size = t(lang, "errors.minHousehold");
      }
      if (facts.monthly_income < 0) {
        nextErrors.monthly_income = t(lang, "errors.minIncome");
      }
    }

    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  }

  function goNext() {
    if (!validateCurrentStep()) return;

    const nextIndex = stepIndex + 1;
    if (nextIndex < steps.length) {
      setStep(steps[nextIndex]);
    }
  }

  function goBack() {
    const prevIndex = stepIndex - 1;
    if (prevIndex >= 0) {
      setStep(steps[prevIndex]);
    }
  }

  async function handleSubmit() {
    setLoading(true);
    setSubmitError(null);
    try {
      const result = await submitAnswers({
        ...facts,
        language_preference: lang,
        jurisdiction: facts.jurisdiction.toUpperCase(),
      });
      saveReceipt(result);
      setReceipt(result);
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : t(lang, "errorGeneric"));
    } finally {
      setLoading(false);
    }
  }

  function reset() {
    setStep("language");
    setFacts(EMPTY_FACTS);
    setReceipt(null);
    setErrors({});
    setSubmitError(null);
  }

  if (receipt) {
    return (
      <div className="max-w-3xl mx-auto p-4 md:p-8">
        <ReceiptView receipt={receipt} lang={lang} />
        <div className="mt-6 flex justify-center gap-3">
          <Button onClick={reset} variant="outline">
            {t(lang, "startOver")}
          </Button>
          <Button onClick={onViewDashboard} className="bg-trust-blue hover:bg-trust-blue/90">
            {t(lang, "dashboardTitle")}
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto p-4 md:p-8">
      <header className="mb-6 text-center">
        <h1 className="text-3xl md:text-4xl font-serif text-slate-900">
          {t(lang, "appTitle")}
        </h1>
        <p className="text-slate-600 mt-2">{t(lang, "tagline")}</p>
      </header>

      <Card className="shadow-sm">
        <CardHeader>
          <div className="flex items-center justify-between mb-2">
            <h2 className="text-lg font-semibold">{t(lang, `steps.${step}`)}</h2>
            <span className="text-sm text-slate-500">
              {stepIndex + 1} / {steps.length}
            </span>
          </div>
          <Progress value={progress} className="h-2" aria-label="Form progress" />
        </CardHeader>

        <CardContent className="space-y-6">
          {step === "language" && (
            <LanguageStep lang={lang} onChange={setLang} />
          )}

          {step === "lifeEvent" && (
            <LifeEventStep
              lang={lang}
              value={facts.life_event as LifeEvent}
              onChange={updateLifeEvent}
            />
          )}

          {step === "state" && (
            <StateStep
              lang={lang}
              value={facts.jurisdiction}
              error={errors.jurisdiction}
              labelKey={
                facts.life_event === "hiring_first_employee"
                  ? "fields.jurisdiction_hire"
                  : "fields.jurisdiction"
              }
              onChange={(v) => updateFact("jurisdiction", v.toUpperCase())}
            />
          )}

          {step === "separation" && (
            <SeparationStep
              lang={lang}
              facts={facts}
              errors={errors}
              onChange={updateFact}
            />
          )}

          {step === "hire" && (
            <HireStep
              lang={lang}
              facts={facts}
              errors={errors}
              onChange={updateFact}
            />
          )}

          {step === "household" && (
            <HouseholdStep
              lang={lang}
              facts={facts}
              errors={errors}
              onChange={updateFact}
            />
          )}

          {step === "review" && <ReviewStep lang={lang} facts={facts} />}

          {submitError && (
            <div
              role="alert"
              aria-live="assertive"
              className="rounded-md bg-urgency-red/10 text-urgency-red p-3 text-sm"
            >
              {submitError}
            </div>
          )}

          <div className="flex justify-between pt-4">
            <Button
              variant="outline"
              onClick={goBack}
              disabled={stepIndex === 0 || loading}
              type="button"
            >
              {t(lang, "back")}
            </Button>

            {step === "review" ? (
              <Button
                onClick={handleSubmit}
                disabled={loading}
                className="bg-trust-blue hover:bg-trust-blue/90"
              >
                {loading ? t(lang, "loading") : t(lang, "submit")}
              </Button>
            ) : (
              <Button
                onClick={goNext}
                className="bg-trust-blue hover:bg-trust-blue/90"
              >
                {t(lang, "next")}
              </Button>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

function LanguageStep({
  lang,
  onChange,
}: {
  lang: Language;
  onChange: (lang: Language) => void;
}) {
  return (
    <fieldset className="space-y-3">
      <legend className="text-slate-800 font-medium mb-2">
        {t(lang, "languageLabel")}
      </legend>
      <RadioGroup
        value={lang}
        onValueChange={(v: string) => onChange(v as Language)}
        className="flex gap-4"
      >
        <div className="flex items-center space-x-2">
          <RadioGroupItem value="en" id="lang-en" />
          <Label htmlFor="lang-en">English</Label>
        </div>
        <div className="flex items-center space-x-2">
          <RadioGroupItem value="es" id="lang-es" />
          <Label htmlFor="lang-es">Español</Label>
        </div>
      </RadioGroup>
    </fieldset>
  );
}

function LifeEventStep({
  lang,
  value,
  onChange,
}: {
  lang: Language;
  value: LifeEvent;
  onChange: (event: LifeEvent) => void;
}) {
  return (
    <fieldset className="space-y-3">
      <legend className="text-slate-800 font-medium mb-2">
        {t(lang, "lifeEventLabel")}
      </legend>
      <RadioGroup
        value={value}
        onValueChange={(v: string) => onChange(v as LifeEvent)}
        className="space-y-3"
      >
        {(["involuntary_job_loss", "hiring_first_employee"] as const).map((opt) => (
          <div key={opt} className="flex items-center space-x-2">
            <RadioGroupItem value={opt} id={`life-event-${opt}`} />
            <Label htmlFor={`life-event-${opt}`}>{t(lang, `options.${opt === "involuntary_job_loss" ? "job_loss" : "first_hire"}`)}</Label>
          </div>
        ))}
      </RadioGroup>
    </fieldset>
  );
}

function StateStep({
  lang,
  value,
  error,
  labelKey,
  onChange,
}: {
  lang: Language;
  value: string;
  error?: string;
  labelKey: string;
  onChange: (v: string) => void;
}) {
  return (
    <div className="space-y-2">
      <Label htmlFor="jurisdiction">{t(lang, labelKey)}</Label>
      <Input
        id="jurisdiction"
        value={value}
        onChange={(e: ChangeEvent<HTMLInputElement>) => onChange(e.target.value)}
        placeholder="OH"
        aria-invalid={error ? "true" : "false"}
        aria-describedby={error ? "jurisdiction-error" : undefined}
        className="max-w-xs"
      />
      {error && (
        <p id="jurisdiction-error" className="text-sm text-urgency-red" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

function SeparationStep({
  lang,
  facts,
  errors,
  onChange,
}: {
  lang: Language;
  facts: FactPattern;
  errors: Record<string, string>;
  onChange: <K extends keyof FactPattern>(key: K, value: FactPattern[K]) => void;
}) {
  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <Label htmlFor="separation_date">{t(lang, "fields.separation_date")}</Label>
        <Input
          id="separation_date"
          type="date"
          value={facts.separation_date}
          onChange={(e: ChangeEvent<HTMLInputElement>) =>
            onChange("separation_date", e.target.value)
          }
          aria-invalid={errors.separation_date ? "true" : "false"}
          aria-describedby={errors.separation_date ? "separation_date-error" : undefined}
          className="max-w-xs"
        />
        {errors.separation_date && (
          <p id="separation_date-error" className="text-sm text-urgency-red" role="alert">
            {errors.separation_date}
          </p>
        )}
      </div>

      <div className="space-y-2">
        <Label htmlFor="employer_size">{t(lang, "fields.employer_size")}</Label>
        <Input
          id="employer_size"
          type="number"
          min={1}
          value={facts.employer_size || ""}
          onChange={(e: ChangeEvent<HTMLInputElement>) =>
            onChange("employer_size", parseInt(e.target.value || "0", 10))
          }
          aria-invalid={errors.employer_size ? "true" : "false"}
          aria-describedby={errors.employer_size ? "employer_size-error" : undefined}
          className="max-w-xs"
        />
        {errors.employer_size && (
          <p id="employer_size-error" className="text-sm text-urgency-red" role="alert">
            {errors.employer_size}
          </p>
        )}
      </div>

      <fieldset className="space-y-3">
        <legend className="text-slate-800 font-medium">
          {t(lang, "fields.separation_type")}
        </legend>
        <RadioGroup
          value={facts.separation_type}
          onValueChange={(v: string) =>
            onChange("separation_type", v as FactPattern["separation_type"])
          }
          aria-invalid={errors.separation_type ? "true" : "false"}
        >
          {(["involuntary", "voluntary", "reduction_hours"] as const).map((opt) => (
            <div key={opt} className="flex items-center space-x-2">
              <RadioGroupItem value={opt} id={`separation-${opt}`} />
              <Label htmlFor={`separation-${opt}`}>{t(lang, `options.${opt}`)}</Label>
            </div>
          ))}
        </RadioGroup>
        {errors.separation_type && (
          <p className="text-sm text-urgency-red" role="alert">
            {errors.separation_type}
          </p>
        )}
      </fieldset>

      <fieldset className="space-y-3">
        <legend className="text-slate-800 font-medium">
          {t(lang, "fields.current_health_coverage")}
        </legend>
        <RadioGroup
          value={facts.current_health_coverage ? "yes" : "no"}
          onValueChange={(v: string) => onChange("current_health_coverage", v === "yes")}
        >
          <div className="flex items-center space-x-2">
            <RadioGroupItem value="yes" id="coverage-yes" />
            <Label htmlFor="coverage-yes">{t(lang, "options.yes")}</Label>
          </div>
          <div className="flex items-center space-x-2">
            <RadioGroupItem value="no" id="coverage-no" />
            <Label htmlFor="coverage-no">{t(lang, "options.no")}</Label>
          </div>
        </RadioGroup>
      </fieldset>
    </div>
  );
}

function HireStep({
  lang,
  facts,
  errors,
  onChange,
}: {
  lang: Language;
  facts: FactPattern;
  errors: Record<string, string>;
  onChange: <K extends keyof FactPattern>(key: K, value: FactPattern[K]) => void;
}) {
  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <Label htmlFor="hire_date">{t(lang, "fields.hire_date")}</Label>
        <Input
          id="hire_date"
          type="date"
          value={facts.separation_date}
          onChange={(e: ChangeEvent<HTMLInputElement>) =>
            onChange("separation_date", e.target.value)
          }
          aria-invalid={errors.separation_date ? "true" : "false"}
          aria-describedby={errors.separation_date ? "separation_date-error" : undefined}
          className="max-w-xs"
        />
        {errors.separation_date && (
          <p id="separation_date-error" className="text-sm text-urgency-red" role="alert">
            {errors.separation_date}
          </p>
        )}
      </div>

      <div className="space-y-2">
        <Label htmlFor="employer_size">{t(lang, "fields.employer_size_hire")}</Label>
        <Input
          id="employer_size"
          type="number"
          min={0}
          value={facts.employer_size || ""}
          onChange={(e: ChangeEvent<HTMLInputElement>) =>
            onChange("employer_size", parseInt(e.target.value || "0", 10))
          }
          aria-invalid={errors.employer_size ? "true" : "false"}
          aria-describedby={errors.employer_size ? "employer_size-error" : undefined}
          className="max-w-xs"
        />
        {errors.employer_size && (
          <p id="employer_size-error" className="text-sm text-urgency-red" role="alert">
            {errors.employer_size}
          </p>
        )}
      </div>
    </div>
  );
}

function HouseholdStep({
  lang,
  facts,
  errors,
  onChange,
}: {
  lang: Language;
  facts: FactPattern;
  errors: Record<string, string>;
  onChange: <K extends keyof FactPattern>(key: K, value: FactPattern[K]) => void;
}) {
  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <Label htmlFor="household_size">{t(lang, "fields.household_size")}</Label>
        <Input
          id="household_size"
          type="number"
          min={1}
          max={20}
          value={facts.household_size || ""}
          onChange={(e: ChangeEvent<HTMLInputElement>) =>
            onChange("household_size", parseInt(e.target.value || "0", 10))
          }
          aria-invalid={errors.household_size ? "true" : "false"}
          aria-describedby={errors.household_size ? "household_size-error" : undefined}
          className="max-w-xs"
        />
        {errors.household_size && (
          <p id="household_size-error" className="text-sm text-urgency-red" role="alert">
            {errors.household_size}
          </p>
        )}
      </div>

      <div className="space-y-4">
        <div className="flex justify-between">
          <Label htmlFor="monthly_income">{t(lang, "fields.monthly_income")}</Label>
          <span className="text-sm text-slate-600">
            ${facts.monthly_income.toLocaleString()}
          </span>
        </div>
        <Slider
          id="monthly_income"
          min={0}
          max={10000}
          step={100}
          value={[facts.monthly_income]}
          onValueChange={(value) => {
            const v = Array.isArray(value) ? value[0] : value;
            onChange("monthly_income", v ?? 0);
          }}
          aria-describedby={errors.monthly_income ? "monthly_income-error" : undefined}
        />
        {errors.monthly_income && (
          <p id="monthly_income-error" className="text-sm text-urgency-red" role="alert">
            {errors.monthly_income}
          </p>
        )}
      </div>

      <fieldset className="space-y-3">
        <legend className="text-slate-800 font-medium">{t(lang, "fields.has_401k")}</legend>
        <RadioGroup
          value={facts.has_401k ? "yes" : "no"}
          onValueChange={(v: string) => onChange("has_401k", v === "yes")}
        >
          <div className="flex items-center space-x-2">
            <RadioGroupItem value="yes" id="401k-yes" />
            <Label htmlFor="401k-yes">{t(lang, "options.yes")}</Label>
          </div>
          <div className="flex items-center space-x-2">
            <RadioGroupItem value="no" id="401k-no" />
            <Label htmlFor="401k-no">{t(lang, "options.no")}</Label>
          </div>
        </RadioGroup>
      </fieldset>
    </div>
  );
}

function ReviewStep({ lang, facts }: { lang: Language; facts: FactPattern }) {
  const isHire = facts.life_event === "hiring_first_employee";
  const items = [
    { label: t(lang, "fields.life_event"), value: t(lang, isHire ? "options.first_hire" : "options.job_loss") },
    { label: t(lang, isHire ? "fields.jurisdiction_hire" : "fields.jurisdiction"), value: facts.jurisdiction },
    {
      label: t(lang, isHire ? "fields.hire_date" : "fields.separation_date"),
      value: facts.separation_date,
    },
    {
      label: t(lang, isHire ? "fields.employer_size_hire" : "fields.employer_size"),
      value: facts.employer_size.toString(),
    },
  ];

  if (!isHire) {
    items.push(
      { label: t(lang, "fields.separation_type"), value: t(lang, `options.${facts.separation_type}`) },
      { label: t(lang, "fields.current_health_coverage"), value: t(lang, facts.current_health_coverage ? "options.yes" : "options.no") },
      { label: t(lang, "fields.household_size"), value: facts.household_size.toString() },
      { label: t(lang, "fields.monthly_income"), value: `$${facts.monthly_income.toLocaleString()}` },
      { label: t(lang, "fields.has_401k"), value: t(lang, facts.has_401k ? "options.yes" : "options.no") }
    );
  }

  return (
    <div className="space-y-3">
      <p className="text-slate-600">Please review your answers before generating your receipt.</p>
      <dl className="divide-y divide-slate-200">
        {items.map(({ label, value }) => (
          <div key={label} className="py-2 flex justify-between">
            <dt className="font-medium text-slate-700">{label}</dt>
            <dd className="text-slate-900">{value}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

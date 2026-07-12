import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { enrollInPilot, getPilotConfig, type PilotConfig } from "@/lib/pilot-api";
import { t, type Language } from "@/lib/i18n";

interface PilotEnrollmentProps {
  stateCode: string;
  userId: string;
  lang: Language;
  onEnrolled?: () => void;
}

export function PilotEnrollment({ stateCode, userId, lang, onEnrolled }: PilotEnrollmentProps) {
  const [config, setConfig] = useState<PilotConfig | null>(null);
  const [loading, setLoading] = useState(true);
  const [consentChecked, setConsentChecked] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const data = await getPilotConfig(stateCode);
        if (!cancelled) {
          setConfig(data);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : t(lang, "errorGeneric"));
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [stateCode, lang]);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!consentChecked) {
      setError(t(lang, "consentRequired"));
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await enrollInPilot({
        user_id: userId,
        consent_given: true,
        consent_version: config?.consent_text ? `${config.state_code}-v1` : "default-v1",
      });
      setSuccess(true);
      onEnrolled?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : t(lang, "errorGeneric"));
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return <p className="text-slate-600">{t(lang, "loading")}</p>;
  }

  if (error && !config) {
    return <p role="alert" className="text-urgency-red">{error}</p>;
  }

  if (success) {
    return (
      <div className="rounded-md bg-reliance-green/10 text-reliance-green p-4 text-sm" role="status">
        {t(lang, "enrollmentSuccess")}
      </div>
    );
  }

  return (
    <Card className="border border-slate-200 shadow-sm">
      <CardHeader>
        <CardTitle className="text-lg font-serif">{t(lang, "enrollmentTitle")}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-slate-800">
          {t(lang, "enrollmentIntro").replace("{state}", config?.state_name ?? stateCode)}
        </p>

        {config?.consent_text && (
          <div className="bg-slate-50 p-4 rounded-md text-sm text-slate-700 max-h-60 overflow-y-auto border border-slate-200">
            {config.consent_text}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="flex items-start gap-2">
            <input
              id="pilot-consent"
              type="checkbox"
              checked={consentChecked}
              onChange={(e) => setConsentChecked(e.target.checked)}
              className="mt-1"
            />
            <Label htmlFor="pilot-consent" className="font-normal text-sm">
              {t(lang, "consentLabel")}
            </Label>
          </div>

          {error && <p role="alert" className="text-sm text-urgency-red">{error}</p>}

          <Button
            type="submit"
            disabled={submitting}
            className="bg-trust-blue hover:bg-trust-blue/90"
          >
            {submitting ? t(lang, "loading") : t(lang, "enrollmentSubmit")}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}

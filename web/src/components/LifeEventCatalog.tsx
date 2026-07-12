import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { LIFE_EVENT_CATEGORIES, type Availability } from "@/lib/life-events";
import { t, type Language } from "@/lib/i18n";

function availabilityBadge(availability: Availability, lang: Language): string {
  if (availability === "pilot") return t(lang, "availability.pilot");
  if (availability === "coming_soon") return t(lang, "availability.comingSoon");
  return t(lang, "availability.phase3");
}

interface LifeEventCatalogProps {
  lang: Language;
  onSelect: (eventId: string) => void;
}

export function LifeEventCatalog({ lang, onSelect }: LifeEventCatalogProps) {
  return (
    <div className="space-y-6" data-testid="life-event-catalog">
      <div className="space-y-2">
        <h2 className="text-2xl font-semibold tracking-tight">
          {t(lang, "lifeEventCatalogTitle")}
        </h2>
        <p className="text-muted-foreground">{t(lang, "lifeEventCatalogHint")}</p>
      </div>
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {LIFE_EVENT_CATEGORIES.map((category) => (
          <Card key={category.id} className="flex flex-col">
            <CardHeader>
              <CardTitle>{t(lang, category.titleKey)}</CardTitle>
              <CardDescription>
                {t(lang, `${category.titleKey}Hint`)}
              </CardDescription>
            </CardHeader>
            <CardContent className="flex-1 space-y-3">
              {category.events.map((event) => (
                <div
                  key={event.id}
                  className="flex items-center justify-between gap-2 rounded-lg border p-3"
                >
                  <div className="min-w-0">
                    <p className="font-medium">{t(lang, event.labelKey)}</p>
                    <p className="text-xs text-muted-foreground">
                      {availabilityBadge(event.availability, lang)}
                    </p>
                  </div>
                  <Button
                    size="sm"
                    variant={event.availability === "pilot" ? "default" : "outline"}
                    disabled={event.availability !== "pilot"}
                    onClick={() => onSelect(event.id)}
                    aria-label={`${t(lang, event.labelKey)} — ${availabilityBadge(
                      event.availability,
                      lang
                    )}`}
                  >
                    {event.availability === "pilot"
                      ? t(lang, "select")
                      : t(lang, "notifyMe")}
                  </Button>
                </div>
              ))}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}

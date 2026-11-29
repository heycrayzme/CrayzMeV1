import { Award, CheckCircle2, Stamp } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";

const ILLUSTRATIVE_STAMPS = [
  {
    code: "BLR-BOT-01",
    title: "Dawn Glasshouse Loop",
    mode: "DIY · Nature",
    status: "Illustrative Stamp",
  },
  {
    code: "BLR-HER-04",
    title: "Stone Mandapa Walk",
    mode: "DIY · Heritage",
    status: "Illustrative Stamp",
  },
  {
    code: "BLR-CRE-02",
    title: "Wheel-Thrown Studio Hour",
    mode: "Hosted · Creative",
    status: "Illustrative Stamp",
  },
];

const ILLUSTRATIVE_LEVELS = [
  { level: "Level 1 · Curious Local", range: "0 – 249 XP" },
  { level: "Level 2 · Trail Seeker", range: "250 – 749 XP" },
  { level: "Level 3 · City Chronicler", range: "750+ XP" },
];

export function PassportPreview() {
  return (
    <div className="grid items-center gap-8 lg:grid-cols-12">
      <div className="lg:col-span-5">
        <Badge variant="lime">Illustrative Preview · Not Active Account Data</Badge>
        <h2 className="mt-4 text-2xl font-bold tracking-tight text-[var(--crayz-forest)] sm:text-3xl">
          Your lifetime CRAYZ Passport
        </h2>
        <p className="mt-3 text-base leading-relaxed text-[var(--crayz-ink-muted)]">
          Every verified real-world experience earns one lifetime Passport stamp, while repeat
          visits build your personal memory log. Stamps are never awarded just for tapping a
          button — completion verification protects the meaning of every badge.
        </p>

        <div className="mt-6 space-y-3">
          {ILLUSTRATIVE_LEVELS.map((item) => (
            <div
              key={item.level}
              className="flex items-center justify-between rounded-xl border border-[var(--crayz-border)] bg-white px-4 py-3"
            >
              <span className="flex items-center gap-2 text-sm font-semibold text-[var(--crayz-forest)]">
                <Award className="h-4 w-4 text-[var(--crayz-forest)]" aria-hidden="true" />
                {item.level}
              </span>
              <span className="text-xs font-medium text-[var(--crayz-ink-muted)]">{item.range}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="lg:col-span-7">
        <Card className="bg-[var(--crayz-forest)] p-6 text-[var(--crayz-cream)] sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/15 pb-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-widest text-[var(--crayz-sage)]">
                CRAYZ PASSPORT · SAMPLE SPECIMEN
              </p>
              <p className="mt-1 text-lg font-bold">Bengaluru Edition (Illustrative)</p>
            </div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[var(--crayz-lime)] px-3 py-1 text-xs font-bold text-[var(--crayz-forest)]">
              <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
              Verification Required
            </span>
          </div>

          <div className="mt-6 grid gap-4 sm:grid-cols-3">
            {ILLUSTRATIVE_STAMPS.map((stamp) => (
              <div
                key={stamp.code}
                className="flex flex-col justify-between rounded-2xl border border-dashed border-[var(--crayz-sage)]/50 bg-[var(--crayz-forest-soft)] p-4"
              >
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-bold tracking-wider text-[var(--crayz-lime)]">
                    {stamp.code}
                  </span>
                  <Stamp className="h-4 w-4 text-[var(--crayz-sage)]" aria-hidden="true" />
                </div>
                <div className="my-4">
                  <p className="text-sm font-bold text-[var(--crayz-cream)]">{stamp.title}</p>
                  <p className="mt-1 text-xs text-[var(--crayz-sage)]">{stamp.mode}</p>
                </div>
                <span className="text-[11px] font-medium text-[var(--crayz-cream)]/75">
                  {stamp.status}
                </span>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}

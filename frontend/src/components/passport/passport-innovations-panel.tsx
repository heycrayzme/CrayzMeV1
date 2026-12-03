"use client";

import { useCallback, useEffect, useState } from "react";
import { Compass, QrCode, Sparkles, Users } from "lucide-react";

import { useAuth } from "@/hooks/use-auth";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { apiRequest } from "@/lib/api-client";

interface MicroQuest {
  quest_slug: string;
  title: string;
  description: string;
  neighborhood_or_theme: string;
  progress_count: number;
  required_count: number;
  window_days: number;
  is_completed: boolean;
  secret_reward_title: string;
  secret_reward_description: string;
}

interface SquadRoom {
  room_id: string;
  experience_title: string;
  session_date: string;
  cosign_count: number;
  expires_at: string;
  messages: Array<{
    id: string;
    author_name: string;
    message_text: string;
    photo_url?: string | null;
    created_at: string;
  }>;
}

export function PassportInnovationsPanel() {
  const { status, getFreshIdToken } = useAuth();
  const [quests, setQuests] = useState<MicroQuest[]>([]);
  const [squads, setSquads] = useState<SquadRoom[]>([]);
  const [homeBadges, setHomeBadges] = useState<Array<{ completion_id: string; experience_title: string; badge_type: string; is_private: boolean; parental_attestation: boolean }>>([]);
  const [qrInput, setQrInput] = useState("");
  const [expIdInput, setExpIdInput] = useState("");
  const [mintStatus, setMintStatus] = useState<string | null>(null);
  const [msgDrafts, setMsgDrafts] = useState<Record<string, string>>({});

  const loadInnovations = useCallback(async () => {
    if (status !== "authenticated") return;
    const token = await getFreshIdToken();
    if (!token) return;
    try {
      const [q, s, h] = await Promise.all([
        apiRequest<MicroQuest[]>("/me/passport/quests", { token }),
        apiRequest<SquadRoom[]>("/me/passport/squads", { token }),
        apiRequest<Array<{ completion_id: string; experience_title: string; badge_type: string; is_private: boolean; parental_attestation: boolean }>>("/me/passport/home-completions", { token }),
      ]);
      setQuests(q);
      setSquads(s);
      setHomeBadges(h);
    } catch {
      // Non-fatal if user has no seals yet
    }
  }, [status, getFreshIdToken]);

  useEffect(() => {
    void loadInnovations();
  }, [loadInnovations]);

  async function handleMintQr(e: React.FormEvent) {
    e.preventDefault();
    setMintStatus(null);
    const token = await getFreshIdToken();
    if (!token || !expIdInput || !qrInput) return;
    try {
      const res = await apiRequest<{ experience_title: string; squad_unlocked: boolean }>(
        "/me/passport/seals/mint",
        {
          method: "POST",
          token,
          body: {
            experience_id: expIdInput.trim(),
            verification_method: "QR_NFC",
            qr_token: qrInput.trim(),
          },
        },
      );
      setMintStatus(
        `Verified seal minted for ${res.experience_title}!` +
          (res.squad_unlocked ? " 🎉 48h Squad Co-Sign Room unlocked!" : ""),
      );
      setQrInput("");
      await loadInnovations();
    } catch (err) {
      setMintStatus(err instanceof Error ? err.message : "Seal minting failed.");
    }
  }

  async function handleSendSquadMsg(roomId: string) {
    const text = (msgDrafts[roomId] || "").trim();
    if (!text) return;
    const token = await getFreshIdToken();
    if (!token) return;
    await apiRequest(`/me/passport/squads/${roomId}/messages`, {
      method: "POST",
      token,
      body: { message_text: text },
    });
    setMsgDrafts((prev) => ({ ...prev, [roomId]: "" }));
    await loadInnovations();
  }

  if (status !== "authenticated") return null;

  return (
    <div className="space-y-6">
      {/* Neighborhood & Theme Micro-Passports */}
      <Card className="space-y-4 p-5">
        <div className="flex items-center justify-between">
          <h2 className="flex items-center gap-2 text-lg font-extrabold text-[var(--crayz-forest)]">
            <Compass className="h-5 w-5" aria-hidden="true" />
            Seasonal Bengaluru Micro-Passports
          </h2>
          <span className="text-xs font-semibold text-[var(--crayz-ink-muted)]">
            Complete a trail to unlock secret invite-only experiences
          </span>
        </div>
        <div className="grid gap-3 md:grid-cols-3">
          {quests.map((q) => (
            <div key={q.quest_slug} className="space-y-2 rounded-2xl border border-[var(--crayz-forest)]/15 bg-[var(--crayz-cream)]/60 p-4">
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
                  {q.neighborhood_or_theme}
                </span>
                <span className="rounded-full bg-white px-2 py-0.5 text-[11px] font-extrabold text-[var(--crayz-forest)]">
                  {q.progress_count}/{q.required_count}
                </span>
              </div>
              <p className="text-sm font-extrabold text-[var(--crayz-ink)]">{q.title}</p>
              <p className="text-xs text-[var(--crayz-ink-muted)]">{q.description}</p>
              <div className="rounded-xl bg-white p-2.5 text-[11px]">
                <p className="flex items-center gap-1 font-bold text-amber-700">
                  <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                  {q.is_completed ? "Unlocked: " : "Secret Reward: "}
                  {q.secret_reward_title}
                </p>
                <p className="mt-0.5 text-[var(--crayz-ink-muted)]">{q.secret_reward_description}</p>
              </div>
            </div>
          ))}
        </div>
      </Card>

      {/* Cryptographic QR / NFC Seal Minting + 48h Squad Co-Sign */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card className="space-y-3 p-5">
          <h3 className="flex items-center gap-2 text-base font-extrabold text-[var(--crayz-forest)]">
            <QrCode className="h-4 w-4" aria-hidden="true" />
            Cryptographic QR / NFC Seal Minting
          </h3>
          <p className="text-xs text-[var(--crayz-ink-muted)]">
            Scan or paste a host&apos;s time-bounded dynamic QR/NFC token at the venue to mint an unspoofable Passport seal.
          </p>
          <form onSubmit={handleMintQr} className="space-y-2 text-xs">
            <input
              placeholder="Experience UUID"
              value={expIdInput}
              onChange={(e) => setExpIdInput(e.target.value)}
              className="w-full rounded-xl border p-2"
            />
            <input
              placeholder="Dynamic QR / NFC Token"
              value={qrInput}
              onChange={(e) => setQrInput(e.target.value)}
              className="w-full rounded-xl border p-2"
            />
            <Button type="submit" size="sm">Mint Verified Seal</Button>
          </form>
          {mintStatus ? <p className="text-xs font-semibold text-[var(--crayz-forest)]">{mintStatus}</p> : null}
        </Card>

        <Card className="space-y-3 p-5">
          <h3 className="flex items-center gap-2 text-base font-extrabold text-[var(--crayz-forest)]">
            <Users className="h-4 w-4" aria-hidden="true" />
            48-Hour Post-Event Squad Drops ({squads.length})
          </h3>
          {squads.length === 0 ? (
            <p className="text-xs text-[var(--crayz-ink-muted)]">
              When 2+ CRAYZME members mint a verified seal at the same session, a private 48-hour co-sign chat &amp; photo drop unlocks here automatically.
            </p>
          ) : (
            <div className="space-y-3 text-xs">
              {squads.map((room) => (
                <div key={room.room_id} className="space-y-2 rounded-xl border p-3">
                  <div className="flex items-center justify-between">
                    <span className="font-bold">{room.experience_title}</span>
                    <span className="text-[11px] text-[var(--crayz-ink-muted)]">
                      {room.cosign_count} co-signed · {room.session_date}
                    </span>
                  </div>
                  <div className="max-h-28 space-y-1 overflow-y-auto rounded-lg bg-slate-50 p-2">
                    {room.messages.map((m) => (
                      <p key={m.id}>
                        <span className="font-bold">{m.author_name}:</span> {m.message_text}
                      </p>
                    ))}
                  </div>
                  <div className="flex gap-2">
                    <input
                      placeholder="Say hi or drop a photo note..."
                      value={msgDrafts[room.room_id] || ""}
                      onChange={(e) => setMsgDrafts((prev) => ({ ...prev, [room.room_id]: e.target.value }))}
                      className="flex-1 rounded-lg border px-2 py-1"
                    />
                    <Button size="sm" onClick={() => void handleSendSquadMsg(room.room_id)}>Send</Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {/* Home DIY / STEM Project Badges (distinct from location-verified seals, private by default) */}
      <Card className="space-y-3 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-base font-extrabold text-[var(--crayz-forest)]">
            Home DIY &amp; STEM Project Badges ({homeBadges.length})
          </h3>
          <span className="text-[11px] font-semibold text-[var(--crayz-ink-muted)]">
            Private by default · Distinct from location-verified Passport seals
          </span>
        </div>
        {homeBadges.length === 0 ? (
          <p className="text-xs text-[var(--crayz-ink-muted)]">
            Complete an at-home DIY or science project with checklist &amp; parental attestation to earn a private Home Project Badge.
          </p>
        ) : (
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3 text-xs">
            {homeBadges.map((hb) => (
              <div key={hb.completion_id} className="rounded-xl border bg-[var(--crayz-cream)]/50 p-3">
                <p className="font-bold text-[var(--crayz-forest)]">{hb.experience_title}</p>
                <p className="mt-0.5 text-[11px] text-[var(--crayz-ink-muted)]">
                  {hb.badge_type} · {hb.is_private ? "Private" : "Shared"}
                  {hb.parental_attestation ? " · Parental attestation ✓" : ""}
                </p>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}

"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";

import { useAuth } from "@/hooks/use-auth";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { apiRequest } from "@/lib/api-client";

interface PartnerProfile {
  partner_id: string;
  business_name: string;
  contact_name: string;
  contact_email: string;
  locality: string;
  category_focus: string;
  website_url?: string | null;
  description: string;
  status: string;
  review_notes?: string | null;
}

interface PartnerEventItem {
  submission_id: string;
  partner_name?: string;
  title: string;
  category_slug: string;
  locality: string;
  status: string;
  dedup_risk: string;
  dedup_matches?: Array<{ title: string; locality: string | null; similarity: number }>;
  ai_verification_summary?: string | null;
  ticketing_url?: string | null;
  published_slug?: string | null;
  review_notes?: string | null;
}

export default function PartnerPortalPage() {
  const { status, user, getFreshIdToken } = useAuth();
  const [tab, setTab] = useState<"partner" | "events" | "admin">("partner");
  const [myPartner, setMyPartner] = useState<PartnerProfile | null>(null);
  const [myEvents, setMyEvents] = useState<PartnerEventItem[]>([]);
  const [adminPartners, setAdminPartners] = useState<PartnerProfile[]>([]);
  const [adminEvents, setAdminEvents] = useState<PartnerEventItem[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  // Registration form
  const [bName, setBName] = useState("");
  const [cName, setCName] = useState("");
  const [cEmail, setCEmail] = useState("");
  const [cPhone, setCPhone] = useState("");
  const [locality, setLocality] = useState("Indiranagar");
  const [catFocus, setCatFocus] = useState("creative-experiences");
  const [partnerType, setPartnerType] = useState("EXPERIENCE");
  const [websiteUrl, setWebsiteUrl] = useState("");
  const [desc, setDesc] = useState("");

  // Event form
  const [evTitle, setEvTitle] = useState("");
  const [evShort, setEvShort] = useState("");
  const [evDetailed, setEvDetailed] = useState("");
  const [evCat, setEvCat] = useState("creative-experiences");
  const [evLoc, setEvLoc] = useState("Indiranagar");
  const [evPlace, setEvPlace] = useState("");
  const [evCost, setEvCost] = useState("799");
  const [evDur, setEvDur] = useState("120");
  const [evTicketUrl, setEvTicketUrl] = useState("");
  const [evTags, setEvTags] = useState("workshop, weekend, beginner-friendly");

  const isStaff = user?.role === "ADMIN" || user?.role === "REVIEWER";

  const loadData = useCallback(async () => {
    if (status !== "authenticated") return;
    const token = await getFreshIdToken();
    if (!token) return;
    try {
      const me = await apiRequest<{ partner: PartnerProfile | null; events: PartnerEventItem[] }>(
        "/partner/me",
        { token },
      );
      setMyPartner(me.partner);
      setMyEvents(me.events);
      if (isStaff) {
        const [ap, ae] = await Promise.all([
          apiRequest<PartnerProfile[]>("/partner/admin/partners", { token }),
          apiRequest<PartnerEventItem[]>("/partner/admin/events", { token }),
        ]);
        setAdminPartners(ap);
        setAdminEvents(ae);
      }
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Failed to load partner portal.");
    }
  }, [status, getFreshIdToken, isStaff]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function handleRegister(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    const token = await getFreshIdToken();
    if (!token) return;
    try {
      const res = await apiRequest<{ partner_id: string; status: string }>("/partner/register", {
        method: "POST",
        token,
        body: {
          business_name: bName,
          contact_name: cName,
          contact_email: cEmail,
          contact_phone: cPhone || null,
          locality,
          category_focus: catFocus,
          partner_type: partnerType,
          website_url: websiteUrl || null,
          description: desc,
        },
      });
      setMsg(`Partner application submitted (${res.status}). CRAYZME staff will review and clear your account.`);
      await loadData();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Registration failed.");
    }
  }

  async function handleSubmitEvent(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    const token = await getFreshIdToken();
    if (!token) return;
    try {
      const res = await apiRequest<{
        submission_id: string;
        dedup_risk: string;
        ai_verification_summary: string;
      }>("/partner/events", {
        method: "POST",
        token,
        body: {
          title: evTitle,
          short_description: evShort,
          detailed_description: evDetailed,
          category_slug: evCat,
          locality: evLoc,
          location_name: evPlace,
          estimated_cost_min_minor: evCost ? Number(evCost) * 100 : null,
          estimated_duration_minutes: Number(evDur) || 120,
          ticketing_url: evTicketUrl || null,
          tags: evTags.split(",").map((s) => s.trim()).filter(Boolean),
        },
      });
      setMsg(
        `Event submitted for staff + AI verification (Dedup risk: ${res.dedup_risk}). ${res.ai_verification_summary}`,
      );
      setEvTitle("");
      setEvShort("");
      setEvDetailed("");
      await loadData();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Event submission failed.");
    }
  }

  async function handlePartnerDecision(partnerId: string, decision: "APPROVE" | "REJECT") {
    const token = await getFreshIdToken();
    if (!token) return;
    await apiRequest(`/partner/admin/partners/${partnerId}/decision`, {
      method: "POST",
      token,
      body: { decision, review_notes: `Reviewed via Partner Portal (${decision})` },
    });
    await loadData();
  }

  async function handleEventDecision(submissionId: string, decision: "APPROVE" | "REJECT") {
    const token = await getFreshIdToken();
    if (!token) return;
    const res = await apiRequest<{ status: string; published_slug?: string }>(
      `/partner/admin/events/${submissionId}/decision`,
      {
        method: "POST",
        token,
        body: { decision, review_notes: `Staff + AI check (${decision})` },
      },
    );
    setMsg(
      res.status === "PUBLISHED"
        ? `Event approved & published live! Slug: ${res.published_slug}`
        : "Event submission rejected.",
    );
    await loadData();
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-extrabold uppercase tracking-widest text-[var(--crayz-forest)]">
            partner.crayzme.com
          </p>
          <h1 className="text-2xl font-black text-[var(--crayz-ink)]">
            CRAYZME Partner &amp; Event Studio
          </h1>
          <p className="text-sm text-[var(--crayz-ink-muted)]">
            Self-register as a Bengaluru experience partner, submit events with live AI deduplication, and publish verified listings into the 3-choice discovery engine.
          </p>
        </div>
        <Link href="/discover" className="text-xs font-bold text-[var(--crayz-forest)] underline">
          Back to Discover →
        </Link>
      </div>

      {status !== "authenticated" ? (
        <Card className="p-6 text-sm">
          Please <Link href="/login" className="font-bold text-[var(--crayz-forest)] underline">sign in</Link> to register a partner account or manage events.
        </Card>
      ) : (
        <>
          <div className="flex flex-wrap gap-2">
            <Button variant={tab === "partner" ? "primary" : "secondary"} onClick={() => setTab("partner")}>
              1. Partner Onboarding
            </Button>
            <Button variant={tab === "events" ? "primary" : "secondary"} onClick={() => setTab("events")}>
              2. Create &amp; Track Events
            </Button>
            {isStaff ? (
              <Button variant={tab === "admin" ? "primary" : "secondary"} onClick={() => setTab("admin")}>
                3. Staff Clearance &amp; AI Dedup ({adminPartners.filter((p) => p.status === "PENDING_REVIEW").length + adminEvents.filter((e) => e.status === "PENDING_VERIFICATION").length})
              </Button>
            ) : null}
          </div>

          {msg ? (
            <div className="rounded-xl border border-emerald-300 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-900">
              {msg}
            </div>
          ) : null}
          {err ? (
            <div className="rounded-xl border border-rose-300 bg-rose-50 px-4 py-3 text-xs font-semibold text-rose-900">
              {err}
            </div>
          ) : null}

          {tab === "partner" ? (
            <div className="grid gap-6 md:grid-cols-2">
              <Card className="space-y-3 p-5">
                <h2 className="text-lg font-extrabold text-[var(--crayz-forest)]">
                  Partner Self-Registration
                </h2>
                <form onSubmit={handleRegister} className="space-y-3 text-xs">
                  <input required placeholder="Business / Studio / Host Name" value={bName} onChange={(e) => setBName(e.target.value)} className="w-full rounded-xl border p-2.5" />
                  <div className="grid grid-cols-2 gap-2">
                    <input required placeholder="Contact Name" value={cName} onChange={(e) => setCName(e.target.value)} className="rounded-xl border p-2.5" />
                    <input required type="email" placeholder="Contact Email" value={cEmail} onChange={(e) => setCEmail(e.target.value)} className="rounded-xl border p-2.5" />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <input placeholder="Phone" value={cPhone} onChange={(e) => setCPhone(e.target.value)} className="rounded-xl border p-2.5" />
                    <input required placeholder="Locality (e.g. Indiranagar)" value={locality} onChange={(e) => setLocality(e.target.value)} className="rounded-xl border p-2.5" />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <input required placeholder="Category (e.g. creative-experiences)" value={catFocus} onChange={(e) => setCatFocus(e.target.value)} className="rounded-xl border p-2.5" />
                    <select value={partnerType} onChange={(e) => setPartnerType(e.target.value)} className="rounded-xl border bg-white p-2.5">
                      <option value="EXPERIENCE">Experience Host</option>
                      <option value="PRODUCT_SUPPLIER">Product / Kit Supplier</option>
                      <option value="RENTAL_PROVIDER">Equipment Rental Provider</option>
                      <option value="MOBILITY_PROVIDER">Mobility / Transport Provider</option>
                      <option value="FOOD_HOSPITALITY">Food &amp; Hospitality Partner</option>
                      <option value="LEARNING_PROVIDER">Learning / STEM Provider</option>
                      <option value="GUIDE_INSTRUCTOR">Guide / Instructor</option>
                      <option value="EDUCATIONAL_PARTNER">Educational Partner</option>
                      <option value="SERVICE_PROVIDER">Service Provider</option>
                    </select>
                  </div>
                  <input placeholder="Website / Instagram URL" value={websiteUrl} onChange={(e) => setWebsiteUrl(e.target.value)} className="w-full rounded-xl border p-2.5" />
                  <textarea required rows={3} placeholder="Describe what experiences you host in Bengaluru..." value={desc} onChange={(e) => setDesc(e.target.value)} className="w-full rounded-xl border p-2.5" />
                  <Button type="submit">Submit for Staff Clearance</Button>
                </form>
              </Card>

              <Card className="space-y-3 p-5">
                <h2 className="text-lg font-extrabold text-[var(--crayz-forest)]">
                  Your Partner Status
                </h2>
                {myPartner ? (
                  <div className="space-y-2 text-xs">
                    <p className="text-base font-bold">{myPartner.business_name}</p>
                    <p>
                      Status:{" "}
                      <span className="rounded-full bg-[var(--crayz-cream)] px-2.5 py-0.5 font-extrabold text-[var(--crayz-forest)]">
                        {myPartner.status}
                      </span>
                    </p>
                    <p className="text-[var(--crayz-ink-muted)]">
                      {myPartner.locality} · {myPartner.category_focus}
                    </p>
                    <p>{myPartner.description}</p>
                    {myPartner.review_notes ? (
                      <p className="rounded-lg bg-slate-50 p-2 text-[11px]">Staff note: {myPartner.review_notes}</p>
                    ) : null}
                  </div>
                ) : (
                  <p className="text-xs text-[var(--crayz-ink-muted)]">
                    No partner profile yet. Register on the left to start submitting verified events.
                  </p>
                )}
              </Card>
            </div>
          ) : null}

          {tab === "events" ? (
            <div className="grid gap-6 md:grid-cols-2">
              <Card className="space-y-3 p-5">
                <h2 className="text-lg font-extrabold text-[var(--crayz-forest)]">
                  Create Event / Experience
                </h2>
                {myPartner?.status !== "APPROVED" ? (
                  <p className="rounded-xl bg-amber-50 p-3 text-xs font-semibold text-amber-900">
                    Your partner account must be cleared (APPROVED) by CRAYZME staff before creating events.
                  </p>
                ) : null}
                <form onSubmit={handleSubmitEvent} className="space-y-2.5 text-xs">
                  <input required placeholder="Event Title" value={evTitle} onChange={(e) => setEvTitle(e.target.value)} className="w-full rounded-xl border p-2.5" />
                  <input required placeholder="Short one-line pitch" value={evShort} onChange={(e) => setEvShort(e.target.value)} className="w-full rounded-xl border p-2.5" />
                  <textarea required rows={3} placeholder="Detailed description, inclusions, what guests experience" value={evDetailed} onChange={(e) => setEvDetailed(e.target.value)} className="w-full rounded-xl border p-2.5" />
                  <div className="grid grid-cols-2 gap-2">
                    <input required placeholder="Category slug (e.g. adventure, music-entertainment)" value={evCat} onChange={(e) => setEvCat(e.target.value)} className="rounded-xl border p-2.5" />
                    <input required placeholder="Locality (e.g. Koramangala)" value={evLoc} onChange={(e) => setEvLoc(e.target.value)} className="rounded-xl border p-2.5" />
                  </div>
                  <div className="grid grid-cols-3 gap-2">
                    <input required placeholder="Venue Name" value={evPlace} onChange={(e) => setEvPlace(e.target.value)} className="rounded-xl border p-2.5" />
                    <input placeholder="Price (INR)" value={evCost} onChange={(e) => setEvCost(e.target.value)} className="rounded-xl border p-2.5" />
                    <input placeholder="Duration (mins)" value={evDur} onChange={(e) => setEvDur(e.target.value)} className="rounded-xl border p-2.5" />
                  </div>
                  <input placeholder="Ticketing / Booking URL (optional)" value={evTicketUrl} onChange={(e) => setEvTicketUrl(e.target.value)} className="w-full rounded-xl border p-2.5" />
                  <input placeholder="Comma-separated tags" value={evTags} onChange={(e) => setEvTags(e.target.value)} className="w-full rounded-xl border p-2.5" />
                  <Button type="submit" disabled={myPartner?.status !== "APPROVED"}>
                    Submit for Staff &amp; AI Verification
                  </Button>
                </form>
              </Card>

              <Card className="space-y-3 p-5">
                <h2 className="text-lg font-extrabold text-[var(--crayz-forest)]">
                  Submitted Events ({myEvents.length})
                </h2>
                <div className="space-y-2.5 text-xs">
                  {myEvents.map((ev) => (
                    <div key={ev.submission_id} className="rounded-xl border p-3">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold">{ev.title}</span>
                        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold">
                          {ev.status} · Dedup: {ev.dedup_risk}
                        </span>
                      </div>
                      {ev.ai_verification_summary ? (
                        <p className="mt-1 text-[11px] text-[var(--crayz-ink-muted)]">{ev.ai_verification_summary}</p>
                      ) : null}
                      {ev.published_slug ? (
                        <Link href={`/experiences/${ev.published_slug}`} className="mt-1 inline-block font-bold text-[var(--crayz-forest)] underline">
                          View Live Listing →
                        </Link>
                      ) : null}
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          ) : null}

          {tab === "admin" && isStaff ? (
            <div className="space-y-6">
              <Card className="space-y-3 p-5">
                <h2 className="text-lg font-extrabold text-[var(--crayz-forest)]">
                  Partner Clearance Queue ({adminPartners.length})
                </h2>
                <div className="space-y-2 text-xs">
                  {adminPartners.map((p) => (
                    <div key={p.partner_id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border p-3">
                      <div>
                        <p className="font-bold">{p.business_name} ({p.locality})</p>
                        <p className="text-[var(--crayz-ink-muted)]">{p.contact_name} · {p.contact_email} · Status: {p.status}</p>
                      </div>
                      {p.status === "PENDING_REVIEW" ? (
                        <div className="flex gap-2">
                          <Button size="sm" onClick={() => void handlePartnerDecision(p.partner_id, "APPROVE")}>Approve Partner</Button>
                          <Button size="sm" variant="secondary" onClick={() => void handlePartnerDecision(p.partner_id, "REJECT")}>Reject</Button>
                        </div>
                      ) : null}
                    </div>
                  ))}
                </div>
              </Card>

              <Card className="space-y-3 p-5">
                <h2 className="text-lg font-extrabold text-[var(--crayz-forest)]">
                  Partner Event Verification &amp; Deduplication Queue ({adminEvents.length})
                </h2>
                <div className="space-y-2 text-xs">
                  {adminEvents.map((ev) => (
                    <div key={ev.submission_id} className="space-y-2 rounded-xl border p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <p className="font-bold">{ev.title} — {ev.locality}</p>
                          <p className="text-[var(--crayz-ink-muted)]">By {ev.partner_name} · Status: {ev.status} · Dedup Risk: {ev.dedup_risk}</p>
                        </div>
                        {ev.status === "PENDING_VERIFICATION" ? (
                          <div className="flex gap-2">
                            <Button size="sm" onClick={() => void handleEventDecision(ev.submission_id, "APPROVE")}>Verify &amp; Publish Live</Button>
                            <Button size="sm" variant="secondary" onClick={() => void handleEventDecision(ev.submission_id, "REJECT")}>Reject</Button>
                          </div>
                        ) : null}
                      </div>
                      {ev.ai_verification_summary ? (
                        <p className="rounded-lg bg-slate-50 p-2 text-[11px]">{ev.ai_verification_summary}</p>
                      ) : null}
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          ) : null}
        </>
      )}
    </div>
  );
}

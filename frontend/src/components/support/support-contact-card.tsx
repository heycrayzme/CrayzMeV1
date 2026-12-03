"use client";

import { useState } from "react";
import { Mail, Send } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

export function SupportContactCard() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [subject, setSubject] = useState("General Support / Feedback");
  const [message, setMessage] = useState("");
  const [submitted, setSubmitted] = useState(false);

  function handleContactSubmit(e: React.FormEvent) {
    e.preventDefault();
    const body = `Name: ${name || "Explorer"}\nReply-To: ${email || "Not provided"}\n\n${message}`;
    const mailto = `mailto:hey@crayzme.com?subject=${encodeURIComponent(`[CRAYZME Support] ${subject}`)}&body=${encodeURIComponent(body)}`;
    window.location.href = mailto;
    setSubmitted(true);
  }

  return (
    <Card className="space-y-4 border-2 border-[var(--crayz-forest)]/20 bg-[var(--crayz-cream)]/60 p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-extrabold text-[var(--crayz-forest)]">
            Contact CRAYZME Support
          </h2>
          <p className="mt-1 text-sm text-[var(--crayz-ink-muted)]">
            Questions, venue updates, partnership inquiries, or feedback? Email us directly at{" "}
            <a
              href="mailto:hey@crayzme.com"
              className="font-bold text-[var(--crayz-forest)] underline"
            >
              hey@crayzme.com
            </a>
            .
          </p>
        </div>
        <a
          href="mailto:hey@crayzme.com?subject=CRAYZME%20Support"
          className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white hover:opacity-95"
        >
          <Mail className="h-3.5 w-3.5" aria-hidden="true" />
          Email hey@crayzme.com
        </a>
      </div>

      <form onSubmit={handleContactSubmit} className="grid gap-3 pt-2 text-xs sm:grid-cols-2">
        <input
          placeholder="Your name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="rounded-xl border border-[var(--crayz-border)] bg-white p-2.5"
        />
        <input
          type="email"
          placeholder="Your email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="rounded-xl border border-[var(--crayz-border)] bg-white p-2.5"
        />
        <input
          required
          placeholder="Subject"
          value={subject}
          onChange={(e) => setSubject(e.target.value)}
          className="rounded-xl border border-[var(--crayz-border)] bg-white p-2.5 sm:col-span-2"
        />
        <textarea
          required
          rows={3}
          placeholder="How can we help you?"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          className="rounded-xl border border-[var(--crayz-border)] bg-white p-2.5 sm:col-span-2"
        />
        <div className="flex flex-wrap items-center gap-3 sm:col-span-2">
          <Button type="submit" size="sm">
            <Send className="mr-1.5 h-3.5 w-3.5" aria-hidden="true" />
            Send Message via Email
          </Button>
          {submitted ? (
            <span className="font-semibold text-emerald-800">
              Email draft opened for hey@crayzme.com.
            </span>
          ) : null}
        </div>
      </form>
    </Card>
  );
}

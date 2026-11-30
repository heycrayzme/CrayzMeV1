"use client";

import { useState } from "react";
import { Share2 } from "lucide-react";

import { SharePreviewModal } from "@/components/sharing/share-preview-modal";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/use-auth";

export function ShareExperienceButton({
  experienceId,
  experienceTitle,
}: {
  experienceId: string;
  experienceTitle: string;
}) {
  const { status } = useAuth();
  const [open, setOpen] = useState(false);

  if (status !== "authenticated") return null;

  return (
    <>
      <Button type="button" variant="outline" size="md" onClick={() => setOpen(true)}>
        <Share2 className="mr-1.5 h-4 w-4" aria-hidden="true" />
        Share Experience
      </Button>
      <SharePreviewModal
        open={open}
        onClose={() => setOpen(false)}
        shareType="EXPERIENCE_RECOMMENDATION"
        sourceId={experienceId}
        titleLabel={`Share ${experienceTitle}`}
      />
    </>
  );
}

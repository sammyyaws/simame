import type { Tone } from "@/components/ui/alert";
import type { PartnerStatus } from "@/lib/types";

export const statusTone: Record<PartnerStatus, Tone> = {
  draft: "neutral",
  submitted: "warning",
  approved: "success",
  rejected: "danger",
  suspended: "danger",
};

import type { Metadata } from "next";

import { text } from "@/content";
import { ScheduleForm } from "@/features/partner/schedule-form";

export const metadata: Metadata = { title: text.branches.nav.schedule };

export default function Page() {
  return <ScheduleForm />;
}

import type { Metadata } from "next";

import { text } from "@/content";
import { TripPage } from "@/features/trips/trip-page";

export const metadata: Metadata = { title: text.dispatch.title, referrer: "no-referrer" };

export default function Page() {
  return <TripPage />;
}

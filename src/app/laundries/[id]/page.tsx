import type { Metadata } from "next";
import { Suspense } from "react";

import { Loading } from "@/components/ui/query-state";
import { text } from "@/content";
import { BookingPage } from "@/features/booking/booking-page";

export const metadata: Metadata = { title: text.search.title };

export default function Page() {
  return (
    <Suspense fallback={<Loading />}>
      <BookingPage />
    </Suspense>
  );
}

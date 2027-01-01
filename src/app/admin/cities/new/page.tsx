import type { Metadata } from "next";

import { text } from "@/content";
import { NewCity } from "@/features/admin/city-pages";

export const metadata: Metadata = { title: text.cities.newTitle };

export default function Page() {
  return <NewCity />;
}

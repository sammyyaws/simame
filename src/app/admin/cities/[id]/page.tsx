import type { Metadata } from "next";

import { text } from "@/content";
import { EditCity } from "@/features/admin/city-pages";

export const metadata: Metadata = { title: text.cities.title };

export default function Page() {
  return <EditCity />;
}

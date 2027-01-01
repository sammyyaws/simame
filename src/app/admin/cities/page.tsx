import type { Metadata } from "next";

import { text } from "@/content";
import { CityList } from "@/features/admin/city-list";

export const metadata: Metadata = { title: text.cities.title };

export default function Page() {
  return <CityList />;
}

"use client";

import { text } from "@/content";
import { useCountries } from "@/features/locations/api";
import { fill, formatList } from "@/lib/format";
import type { City } from "@/lib/types";

const names = (cities: City[]) => formatList(cities.map((city) => city.name));

/** What is open where, straight from the city settings administrators control. */
export function CityStatus() {
  const cities = useCountries().data?.flatMap((country) => country.cities) ?? [];
  const open = cities.filter((city) => city.accepts_orders);
  const joining = cities.filter((city) => city.accepts_partners && !city.accepts_orders);

  return (
    <div className="mt-5 min-h-6 space-y-1 text-ink-muted">
      {open.length > 0 && <p>{fill(text.home.open, { cities: names(open) })}</p>}
      {joining.length > 0 && <p>{fill(text.home.opening, { cities: names(joining) })}</p>}
    </div>
  );
}

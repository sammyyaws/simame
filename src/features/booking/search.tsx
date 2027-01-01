"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { LuLocateFixed } from "react-icons/lu";

import { Badge } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Choices } from "@/components/ui/choices";
import { LinkRow } from "@/components/ui/line-row";
import { PageHeader, RowList } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { useCountries } from "@/features/locations/api";
import { fill } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { LaundrySummary } from "@/lib/types";
import { useDeviceLocation } from "@/lib/use-device-location";

import { useLaundries } from "./api";

const copy = text.search;

export const Rating = ({
  rating,
  review_count,
}: Pick<LaundrySummary, "rating" | "review_count">) =>
  rating ? fill(copy.rating, { rating, count: review_count }) : copy.noReviews;

function LaundryRow({ laundry, query }: { laundry: LaundrySummary; query: string }) {
  const money = (amount: number) => formatMoney(amount, laundry.currency);
  return (
    <LinkRow href={`${routes.laundry(laundry.id)}${query && `?${query}`}`}>
      <div className="flex gap-4">
        {laundry.photo && (
          // Served by the API; the image optimiser cannot reach it.
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={laundry.photo}
            alt=""
            loading="lazy"
            className="size-20 shrink-0 rounded-lg object-cover"
          />
        )}
        <div className="min-w-0">
          <p className="flex flex-wrap items-center gap-2 font-semibold">
            {laundry.name}
            <Badge tone={laundry.is_open_now ? "success" : "neutral"}>
              {laundry.is_open_now ? copy.open : copy.closed}
            </Badge>
          </p>
          <p className="text-ink-muted">
            {laundry.address}, {laundry.city}
            {laundry.distance_km !== null && `, ${fill(copy.away, { km: laundry.distance_km })}`}
          </p>
          <p>
            {fill(copy.from, { amount: money(laundry.from_price) })}. <Rating {...laundry} />.
          </p>
          <ul className="flex flex-wrap gap-x-4 text-ink-muted">
            {laundry.delivery.map(({ method, fee }) => (
              <li key={method}>
                {text.methods[method]}
                {method !== "self_service" &&
                  `: ${fee === null ? text.booking.feeByDistance : fill(text.booking.tripFee, { amount: money(fee) })}`}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </LinkRow>
  );
}

export function LaundrySearch() {
  const params = useSearchParams();
  const router = useRouter();
  const cities =
    useCountries()
      .data?.flatMap((country) => country.cities)
      .filter((city) => city.accepts_orders) ?? [];
  const get = (name: string) => params.get(name) ?? "";
  const filters = { city: get("city"), latitude: get("latitude"), longitude: get("longitude") };

  const change = (values: Record<string, string>) => {
    const next = new URLSearchParams(params);
    for (const [name, value] of Object.entries(values))
      if (value) next.set(name, value);
      else next.delete(name);
    router.replace(`${routes.laundries}?${next}`, { scroll: false });
  };
  const device = useDeviceLocation(({ latitude, longitude }) =>
    // Three decimals are about 100 metres: enough for a list, and kinder to keep in an address.
    change({ latitude: latitude.toFixed(3), longitude: longitude.toFixed(3) }),
  );

  return (
    <>
      <PageHeader title={copy.title} intro={copy.intro} />
      <div className="mb-6 flex flex-wrap items-center gap-3">
        {filters.latitude ? (
          <Button variant="outline" onClick={() => change({ latitude: "", longitude: "" })}>
            {copy.clearLocation}
          </Button>
        ) : (
          <Button variant="outline" busy={device.isLocating} onClick={device.locate}>
            <LuLocateFixed aria-hidden />
            {device.isLocating ? text.branches.locating : text.branches.useLocation}
          </Button>
        )}
        {cities.length > 1 && (
          <Choices
            label={copy.city}
            value={filters.city}
            onChange={(city) => change({ city })}
            options={[
              { value: "", label: copy.allCities },
              ...cities.map(({ id, name }) => ({ value: id, label: name })),
            ]}
          />
        )}
      </div>
      {device.isDenied && (
        <p role="alert" className="mb-4 font-semibold text-danger">
          {text.branches.locationDenied}
        </p>
      )}
      <QueryState query={useLaundries(filters)}>
        {(laundries) =>
          laundries.length ? (
            <RowList>
              {laundries.map((laundry) => (
                <LaundryRow
                  key={laundry.id}
                  laundry={laundry}
                  query={get("order") && `order=${get("order")}`}
                />
              ))}
            </RowList>
          ) : (
            <p className="text-ink-muted">{cities.length ? copy.empty : copy.notOpen}</p>
          )
        }
      </QueryState>
    </>
  );
}

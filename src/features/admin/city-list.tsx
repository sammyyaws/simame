"use client";

import Link from "next/link";
import { useState } from "react";
import { LuChevronRight, LuPlus } from "react-icons/lu";

import { Badge } from "@/components/ui/alert";
import { ButtonLink } from "@/components/ui/button";
import { Pager } from "@/components/ui/pager";
import { PageHeader, RowList } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { fill } from "@/lib/format";
import { formatMoney } from "@/lib/money";

import { useAdminCities } from "./api";

const copy = text.cities;

export function CityList() {
  const [page, setPage] = useState(1);
  return (
    <>
      <PageHeader
        title={copy.title}
        aside={
          <ButtonLink href={routes.adminNewCity}>
            <LuPlus aria-hidden />
            {copy.add}
          </ButtonLink>
        }
      />
      <QueryState query={useAdminCities(page)}>
        {(data) => (
          <>
            <RowList>
              {data.results.map((city) => (
                <li key={city.id}>
                  <Link
                    href={routes.adminCity(city.id)}
                    className="flex items-center gap-4 p-4 hover:bg-surface-muted"
                  >
                    <span className="min-w-0 flex-1">
                      <span className="flex flex-wrap items-center gap-2 font-semibold">
                        {city.name}
                        <Badge tone={city.accepts_partners ? "success" : "neutral"}>
                          {city.accepts_partners ? copy.partnersOn : copy.partnersOff}
                        </Badge>
                        <Badge tone={city.accepts_orders ? "success" : "neutral"}>
                          {city.accepts_orders ? copy.ordersOn : copy.ordersOff}
                        </Badge>
                      </span>
                      <span className="mt-1 flex flex-wrap gap-x-5 text-ink-muted">
                        {city.pricing.distance_bands.map((band) => (
                          <span key={band.up_to_km}>
                            {fill(copy.upToKm, { km: Number(band.up_to_km) })}:{" "}
                            {formatMoney(band.fee, city.currency)}
                          </span>
                        ))}
                      </span>
                    </span>
                    <LuChevronRight aria-hidden className="text-xl text-ink-muted" />
                  </Link>
                </li>
              ))}
            </RowList>
            <Pager data={data} page={page} onChange={setPage} />
          </>
        )}
      </QueryState>
    </>
  );
}

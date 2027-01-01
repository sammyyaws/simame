"use client";

import Link from "next/link";
import { useState } from "react";
import { LuChevronRight } from "react-icons/lu";

import { Pager } from "@/components/ui/pager";
import { PageHeader, RowList } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { cx } from "@/lib/cx";
import { fill, formatDate } from "@/lib/format";
import type { PartnerStatus } from "@/lib/types";

import { useAdminPartners } from "./api";

const copy = text.admin;
const STATUSES: PartnerStatus[] = ["submitted", "approved", "rejected", "suspended", "draft"];

export function PartnerList() {
  const [{ status, page }, setView] = useState({ status: STATUSES[0], page: 1 });
  const query = useAdminPartners(status, page);

  return (
    <>
      <PageHeader title={copy.partnersTitle} />
      <div role="group" aria-label={copy.filter} className="mb-6 flex flex-wrap gap-2">
        {STATUSES.map((option) => (
          <button
            key={option}
            type="button"
            aria-pressed={option === status}
            onClick={() => setView({ status: option, page: 1 })}
            className={cx(
              "min-h-11 rounded-lg border px-4 font-semibold",
              option === status
                ? "border-primary bg-primary text-on-primary"
                : "border-line-strong hover:bg-surface-muted",
            )}
          >
            {text.partner.status[option]}
          </button>
        ))}
      </div>
      <QueryState query={query}>
        {(data) =>
          data.results.length === 0 ? (
            <p className="text-ink-muted">{copy.emptyPartners}</p>
          ) : (
            <>
              <RowList>
                {data.results.map((partner) => (
                  <li key={partner.id}>
                    <Link
                      href={routes.adminPartner(partner.id)}
                      className="flex items-center gap-4 p-4 hover:bg-surface-muted"
                    >
                      <span className="min-w-0 flex-1">
                        <span className="block font-semibold">{partner.name}</span>
                        <span className="block text-ink-muted">
                          {partner.phone}, {partner.country_name}
                        </span>
                        <span className="block text-ink-muted">
                          {partner.submitted_at
                            ? fill(copy.sentOn, { date: formatDate(partner.submitted_at) })
                            : copy.notSent}
                        </span>
                      </span>
                      <LuChevronRight aria-hidden className="text-xl text-ink-muted" />
                    </Link>
                  </li>
                ))}
              </RowList>
              <Pager data={data} page={page} onChange={(next) => setView({ status, page: next })} />
            </>
          )
        }
      </QueryState>
    </>
  );
}

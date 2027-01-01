"use client";

import Link from "next/link";
import { useState } from "react";
import { LuChevronRight } from "react-icons/lu";

import { Choices } from "@/components/ui/choices";
import { Pager } from "@/components/ui/pager";
import { PageHeader, RowList } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { routes } from "@/config/routes";
import { text } from "@/content";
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
      <div className="mb-6">
        <Choices
          label={copy.filter}
          value={status}
          onChange={(next) => setView({ status: next, page: 1 })}
          options={STATUSES.map((value) => ({ value, label: text.partner.status[value] }))}
        />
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

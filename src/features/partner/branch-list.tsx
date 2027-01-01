"use client";

import Link from "next/link";
import { LuChevronRight, LuPlus } from "react-icons/lu";

import { Badge } from "@/components/ui/alert";
import { ButtonLink } from "@/components/ui/button";
import { PageHeader, RowList } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { fill } from "@/lib/format";

import { useBranches } from "./api";

const copy = text.branches;

export function BranchList() {
  return (
    <>
      <PageHeader
        title={copy.title}
        aside={
          <ButtonLink href={routes.partnerNewBranch}>
            <LuPlus aria-hidden />
            {copy.add}
          </ButtonLink>
        }
      />
      <QueryState query={useBranches()}>
        {(branches) =>
          branches.length === 0 ? (
            <p className="text-ink-muted">{copy.empty}</p>
          ) : (
            <RowList>
              {branches.map((branch) => (
                <li key={branch.id}>
                  <Link
                    href={routes.partnerBranch(branch.id)}
                    className="flex items-center gap-4 p-4 hover:bg-surface-muted"
                  >
                    <span className="min-w-0 flex-1">
                      <span className="flex flex-wrap items-center gap-2 font-semibold">
                        {branch.name}
                        {!branch.is_active && <Badge>{copy.closed}</Badge>}
                        {!branch.schedule.hours.length && (
                          <Badge tone="warning">{copy.noHours}</Badge>
                        )}
                        {!branch.price_count && <Badge tone="warning">{copy.noPrices}</Badge>}
                      </span>
                      <span className="block text-ink-muted">
                        {branch.address}, {branch.city_name}
                      </span>
                      {branch.price_count > 0 && (
                        <span className="block text-ink-muted">
                          {fill(copy.priceCount, { count: branch.price_count })}
                        </span>
                      )}
                    </span>
                    <LuChevronRight aria-hidden className="text-xl text-ink-muted" />
                  </Link>
                </li>
              ))}
            </RowList>
          )
        }
      </QueryState>
    </>
  );
}

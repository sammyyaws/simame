"use client";

import { useState, type ReactNode } from "react";

import { LinkRow } from "@/components/ui/line-row";
import { Pager } from "@/components/ui/pager";
import { RowList } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { text } from "@/content";
import { fill } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { OrderSummary } from "@/lib/types";

import { useOrders } from "./api";
import { OrderBadge } from "./status";

/** A page of orders. Give it a `key` that changes with the filters, so it starts at page one. */
export function OrderList({
  viewer,
  filters = {},
  empty,
  href,
  line,
}: {
  viewer: "customer" | "partner" | "admin";
  filters?: Record<string, string>;
  empty: ReactNode;
  href: (id: string) => string;
  /** The detail this reader cares about. */
  line: (order: OrderSummary) => string;
}) {
  const [page, setPage] = useState(1);
  return (
    <QueryState query={useOrders(viewer, { ...filters, page: String(page) })}>
      {(data) =>
        data.results.length ? (
          <>
            <RowList>
              {data.results.map((order) => (
                <LinkRow key={order.id} href={href(order.id)}>
                  <p className="flex flex-wrap items-center gap-2 font-semibold">
                    {order.code}
                    <OrderBadge status={order.status} />
                  </p>
                  <p>{line(order)}</p>
                  <p className="text-ink-muted">
                    {fill(text.orders.items, { count: order.item_count })},{" "}
                    {formatMoney(order.total, order.currency)}
                  </p>
                </LinkRow>
              ))}
            </RowList>
            <Pager data={data} page={page} onChange={setPage} />
          </>
        ) : (
          <div className="text-ink-muted">{empty}</div>
        )
      }
    </QueryState>
  );
}

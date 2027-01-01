"use client";

import { useState } from "react";

import { Choices } from "@/components/ui/choices";
import { PageHeader } from "@/components/ui/page";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { OrderList } from "@/features/orders/order-list";
import { fill, formatDay } from "@/lib/format";
import type { OrderStatus } from "@/lib/types";

const copy = text.partnerOrders;

const filters: Record<keyof typeof copy.filters, OrderStatus[]> = {
  incoming: ["confirmed"],
  here: ["awaiting_approval", "recount", "disputed", "at_laundry", "processing"],
  ready: ["ready"],
  finished: ["completed", "cancelled"],
};
type Filter = keyof typeof filters;

export function PartnerOrders() {
  const [filter, setFilter] = useState<Filter>("incoming");
  return (
    <>
      <PageHeader title={copy.title} />
      <div className="mb-6">
        <Choices
          label={copy.filter}
          value={filter}
          onChange={setFilter}
          options={(Object.keys(filters) as Filter[]).map((value) => ({
            value,
            label: copy.filters[value],
          }))}
        />
      </div>
      <OrderList
        key={filter}
        viewer="partner"
        filters={{ status__in: filters[filter].join(",") }}
        empty={copy.empty}
        href={routes.partnerOrder}
        line={(order) =>
          [
            order.customer_name || copy.noName,
            fill(copy.day, { date: formatDay(order.scheduled_date) }),
            order.is_express && copy.express,
          ]
            .filter(Boolean)
            .join(", ")
        }
      />
    </>
  );
}

"use client";

import { ButtonLink } from "@/components/ui/button";
import { PageHeader } from "@/components/ui/page";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { formatDay } from "@/lib/format";

import { OrderList } from "./order-list";

export const CustomerOrders = () => (
  <>
    <PageHeader title={text.orders.title} />
    <OrderList
      viewer="customer"
      href={routes.order}
      line={(order) => `${order.branch_name}, ${formatDay(order.scheduled_date)}`}
      empty={
        <>
          <p className="mb-4">{text.orders.empty}</p>
          <ButtonLink href={routes.laundries}>{text.nav.findLaundry}</ButtonLink>
        </>
      }
    />
  </>
);

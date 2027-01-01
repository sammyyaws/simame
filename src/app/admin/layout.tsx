"use client";

import { RequireUser } from "@/components/layout/require-user";
import { SectionNav } from "@/components/layout/section-nav";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { useWorkload } from "@/features/admin/operations-api";
import { ADMIN_ROLES } from "@/features/auth/api";

const copy = text.admin.nav;

function AdminNav() {
  const work = useWorkload().data;
  const items = [
    {
      href: routes.adminOrders,
      label: copy.orders,
      count: work && work.uncollected + work.disputes,
    },
    { href: routes.adminDispatch, label: copy.dispatch, count: work?.dispatch },
    { href: routes.adminClaims, label: copy.claims, count: work?.claims },
    { href: routes.admin, label: copy.partners, count: work?.partners, exact: true },
    { href: routes.adminRiders, label: copy.riders },
    { href: routes.adminMoney, label: copy.money, count: work && work.payouts + work.refunds },
    { href: routes.adminCities, label: copy.cities },
    { href: routes.adminCatalogue, label: copy.catalogue },
    { href: routes.adminSettings, label: copy.settings },
  ];
  return <SectionNav label={copy.label} items={items} />;
}

export default function AdminLayout({ children }: LayoutProps<"/admin">) {
  return (
    <RequireUser roles={ADMIN_ROLES}>
      <AdminNav />
      {children}
    </RequireUser>
  );
}

"use client";

import { RequireUser } from "@/components/layout/require-user";
import { SectionNav } from "@/components/layout/section-nav";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { ADMIN_ROLES } from "@/features/auth/api";

const copy = text.admin.nav;

const navItems = [
  { href: routes.admin, label: copy.partners, exact: true },
  { href: routes.adminCities, label: copy.cities },
  { href: routes.adminCatalogue, label: copy.catalogue },
];

export default function AdminLayout({ children }: LayoutProps<"/admin">) {
  return (
    <RequireUser roles={ADMIN_ROLES}>
      <SectionNav label={copy.label} items={navItems} />
      {children}
    </RequireUser>
  );
}

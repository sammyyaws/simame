"use client";

import { createContext, useContext, type ReactNode } from "react";

import { SectionNav } from "@/components/layout/section-nav";
import { PageHeader } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { useSaved } from "@/lib/use-saved";
import type { Partner } from "@/lib/types";

import { usePartner, useRegisterPartner } from "./api";
import { PartnerDetailsForm } from "./partner-details-form";

const copy = text.partner;

const PartnerContext = createContext<Partner | null>(null);

/** The signed-in owner's laundry. Only used inside PartnerArea, where it always exists. */
export function useOwnPartner() {
  const partner = useContext(PartnerContext);
  if (!partner) throw new Error("useOwnPartner must be used inside PartnerArea");
  return partner;
}

const navItems = [
  { href: routes.partner, label: copy.nav.overview, exact: true },
  { href: routes.partnerOrders, label: copy.nav.orders },
  { href: routes.partnerBranches, label: copy.nav.branches },
  { href: routes.partnerEarnings, label: copy.nav.earnings },
  { href: routes.partnerDocuments, label: copy.nav.documents },
  { href: routes.partnerDetails, label: copy.nav.details },
];

function Register() {
  const register = useRegisterPartner();
  const saved = useSaved();
  return (
    <div className="max-w-lg">
      <PageHeader title={copy.registerTitle} intro={copy.registerIntro} />
      <PartnerDetailsForm
        submitLabel={copy.register}
        onSubmit={(values) => register.mutateAsync(values).then(() => saved())}
      />
    </div>
  );
}

export function PartnerArea({ children }: { children: ReactNode }) {
  return (
    <QueryState query={usePartner()}>
      {({ partner }) =>
        partner ? (
          <PartnerContext value={partner}>
            <SectionNav label={copy.nav.label} items={navItems} />
            {children}
          </PartnerContext>
        ) : (
          <Register />
        )
      }
    </QueryState>
  );
}

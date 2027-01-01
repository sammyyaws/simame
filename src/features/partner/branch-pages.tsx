"use client";

import { useParams, useRouter } from "next/navigation";
import { createContext, useContext, type ReactNode } from "react";

import { SectionNav } from "@/components/layout/section-nav";
import { PageHeader } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { routes } from "@/config/routes";
import { text } from "@/content";
import type { Branch } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";

import { useBranch, useCreateBranch, useUpdateBranch } from "./api";
import { BranchForm } from "./branch-form";

const copy = text.branches;

const BranchContext = createContext<Branch | null>(null);

export function useCurrentBranch() {
  const branch = useContext(BranchContext);
  if (!branch) throw new Error("useCurrentBranch must be used inside BranchArea");
  return branch;
}

export function BranchArea({ children }: { children: ReactNode }) {
  const { id } = useParams<{ id: string }>();
  return (
    <QueryState query={useBranch(id)}>
      {(branch) => (
        <BranchContext value={branch}>
          <PageHeader title={branch.name} intro={`${branch.address}, ${branch.city_name}`} />
          <SectionNav
            label={copy.nav.label}
            items={[
              { href: routes.partnerBranch(id), label: copy.nav.details, exact: true },
              { href: routes.partnerSchedule(id), label: copy.nav.schedule },
              { href: routes.partnerPrices(id), label: copy.nav.prices },
            ]}
          />
          {children}
        </BranchContext>
      )}
    </QueryState>
  );
}

export function NewBranch() {
  const create = useCreateBranch();
  const router = useRouter();
  const saved = useSaved();
  return (
    <div className="max-w-lg">
      <PageHeader title={copy.newTitle} />
      <BranchForm
        submitLabel={copy.add}
        onSubmit={async (values) => {
          const branch = await create.mutateAsync(values);
          saved(copy.created);
          router.push(routes.partnerSchedule(branch.id));
        }}
      />
    </div>
  );
}

export function EditBranch() {
  const branch = useCurrentBranch();
  const update = useUpdateBranch(branch.id);
  const saved = useSaved();
  return (
    <div className="max-w-lg">
      <BranchForm
        branch={branch}
        submitLabel={text.common.save}
        onSubmit={(values) => update.mutateAsync(values).then(() => saved())}
      />
    </div>
  );
}

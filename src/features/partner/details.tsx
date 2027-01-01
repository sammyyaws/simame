"use client";

import { Alert } from "@/components/ui/alert";
import { PageHeader } from "@/components/ui/page";
import { text } from "@/content";
import { useSaved } from "@/lib/use-saved";

import { useUpdatePartner } from "./api";
import { useOwnPartner } from "./partner-area";
import { PartnerDetailsForm } from "./partner-details-form";

export function Details() {
  const partner = useOwnPartner();
  const update = useUpdatePartner();
  const saved = useSaved();
  return (
    <div className="max-w-lg">
      <PageHeader title={text.partner.nav.details} />
      <div className="space-y-6">
        {!partner.is_editable && <Alert>{text.partner.locked}</Alert>}
        <PartnerDetailsForm
          partner={partner}
          disabled={!partner.is_editable}
          submitLabel={text.common.save}
          onSubmit={(values) => update.mutateAsync(values).then(() => saved())}
        />
      </div>
    </div>
  );
}

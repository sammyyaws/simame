import { RequireUser } from "@/components/layout/require-user";
import { PartnerArea } from "@/features/partner/partner-area";

export default function PartnerLayout({ children }: LayoutProps<"/partner">) {
  return (
    <RequireUser>
      <PartnerArea>{children}</PartnerArea>
    </RequireUser>
  );
}

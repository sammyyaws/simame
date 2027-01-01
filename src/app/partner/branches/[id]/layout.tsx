import { BranchArea } from "@/features/partner/branch-pages";

export default function BranchLayout({ children }: LayoutProps<"/partner/branches/[id]">) {
  return <BranchArea>{children}</BranchArea>;
}

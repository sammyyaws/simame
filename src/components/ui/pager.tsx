import { text } from "@/content";
import { fill } from "@/lib/format";
import type { Page } from "@/lib/types";

import { Button } from "./button";

/** Shown only when there is more than one page. */
export function Pager({
  data,
  page,
  onChange,
}: {
  data: Page<unknown>;
  page: number;
  onChange: (page: number) => void;
}) {
  if (!data.next && !data.previous) return null;
  return (
    <div className="mt-4 flex items-center gap-4">
      <Button variant="outline" disabled={!data.previous} onClick={() => onChange(page - 1)}>
        {text.common.previous}
      </Button>
      <span>{fill(text.admin.page, { page })}</span>
      <Button variant="outline" disabled={!data.next} onClick={() => onChange(page + 1)}>
        {text.common.next}
      </Button>
    </div>
  );
}

import { Badge, type Tone } from "@/components/ui/alert";
import { text } from "@/content";
import type { OrderStatus } from "@/lib/types";

const tones: Partial<Record<OrderStatus, Tone>> = {
  awaiting_payment: "warning",
  choosing_laundry: "danger",
  awaiting_approval: "warning",
  recount: "warning",
  disputed: "danger",
  ready: "success",
  completed: "success",
};

export const OrderBadge = ({ status }: { status: OrderStatus }) => (
  <Badge tone={tones[status]}>{text.orders.statuses[status]}</Badge>
);

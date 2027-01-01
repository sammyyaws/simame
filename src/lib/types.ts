/** Shapes returned by the API. Money is in the currency's smallest unit. */

export type Role = "customer" | "partner" | "rider" | "administrator" | "super_administrator";

export type User = {
  id: string;
  phone: string;
  full_name: string;
  email: string;
  roles: Role[];
};

export type City = {
  id: string;
  slug: string;
  name: string;
  country: string;
  currency: string;
  timezone: string;
  latitude: string;
  longitude: string;
  radius_km: string;
  accepts_partners: boolean;
  accepts_orders: boolean;
};

export type Country = { id: string; code: string; name: string; currency: string; cities: City[] };

export type Region = { id: string; country: string; name: string };
export type AdminCountry = Omit<Country, "cities"> & { regions: Region[] };

export type CityPricing = {
  road_factor: string;
  max_distance_km: string;
  minimum_order: number;
  express_charge: number;
  compensation_cap: number;
  rider_commission_rate: string;
  distance_bands: { up_to_km: string; fee: number }[];
};

export type AdminCity = City & { region: string; pricing: CityPricing };

export type CatalogueItem = {
  id: string;
  slug: string;
  name: string;
  description?: string;
  position: number;
  is_active: boolean;
};

export type Catalogue = { services: CatalogueItem[]; garment_types: CatalogueItem[] };

export type Price = { service: string; garment_type: string; amount: number; currency: string };
export type PriceList = { currency: string; prices: Price[] };

export type PartnerStatus = "draft" | "submitted" | "approved" | "rejected" | "suspended";
export type PartnerStep = "documents" | "branches" | "schedule" | "payment_account" | "prices";

export type PartnerDocument = {
  type: string;
  name: string;
  is_required: boolean;
  uploaded_at: string | null;
  url: string | null;
};

export type Partner = {
  id: string;
  name: string;
  phone: string;
  email: string;
  country: string;
  payout_network: string;
  payout_number: string;
  payout_name: string;
  status: PartnerStatus;
  status_reason: string;
  is_editable: boolean;
  submitted_at: string | null;
  decided_at: string | null;
  documents: PartnerDocument[];
  document_rules: { max_bytes: number; extensions: string[] };
  missing_steps: PartnerStep[];
};

export type Schedule = {
  daily_capacity: number | null;
  hours: { weekday: number; opens_at: string; closes_at: string }[];
  special_days: { date: string; max_orders: number }[];
};

export type Branch = {
  id: string;
  name: string;
  phone: string;
  city: string;
  city_name: string;
  currency: string;
  address: string;
  landmark: string;
  latitude: string;
  longitude: string;
  is_active: boolean;
  turnaround_hours: number;
  express_hours: number | null;
  offers_self_service: boolean;
  offers_partner_rider: boolean;
  offers_simame_rider: boolean;
  partner_delivery_fee: number | null;
  has_photo: boolean;
  schedule: Schedule;
  price_count: number;
};

export type PartnerDecision = "approve" | "reject" | "suspend" | "reinstate";

export type PartnerSummary = Pick<Partner, "id" | "name" | "phone" | "status" | "submitted_at"> & {
  owner_phone: string;
  country_name: string;
};

export type AdminPartner = Partner & {
  owner_name: string;
  owner_phone: string;
  branches: (Branch & { prices: Price[] })[];
  order_count: number;
  questioned_counts: number;
  available_decisions: { decision: PartnerDecision; needs_reason: boolean }[];
};

export type Page<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};

// --- Finding a laundry

export type HandoverMethod = "self_service" | "partner_rider" | "simame_rider";
export type Direction = "inbound" | "return";

export type Place = {
  id: string;
  name: string;
  address: string;
  landmark: string;
  city: string;
  timezone: string;
  phone: string;
  latitude: string;
  longitude: string;
  map_link: string;
  photo: string | null;
  hours: { weekday: number; opens_at: string; closes_at: string }[];
};

export type LaundrySummary = Place & {
  currency: string;
  from_price: number;
  rating: number | null;
  review_count: number;
  is_open_now: boolean;
  distance_km: number | null;
  delivery: { method: HandoverMethod; fee: number | null }[];
  turnaround_hours: number;
  express_hours: number | null;
};

export type Laundry = LaundrySummary & {
  prices: Price[];
  dates: string[];
  express_charge: number;
  minimum_order: number;
  reviews: { rating: number; comment: string; created_at: string }[];
};

export type Address = {
  id: string;
  label: string;
  phone: string;
  address: string;
  landmark: string;
  latitude: string;
  longitude: string;
};

export type RiderPlace = Omit<Address, "id" | "label">;

// --- Orders

export type QuoteRequest = {
  branch: string;
  lines: { service: string; garment_type: string; quantity: number }[];
  scheduled_date: string;
  is_express: boolean;
  inbound: { method: HandoverMethod; place: RiderPlace | null };
  return_trip: { method: HandoverMethod; place: RiderPlace | null };
};

export type Totals = {
  currency: string;
  items_total: number;
  express_charge: number;
  delivery_total: number;
  total: number;
};

export type Quote = Totals & {
  id: string;
  branch: string;
  scheduled_date: string;
  lines: { service_name: string; garment_name: string; unit_amount: number; quantity: number }[];
  due_now: number;
  expires_at: string;
};

export type OrderStatus =
  | "awaiting_payment"
  | "confirmed"
  | "choosing_laundry"
  | "at_laundry"
  | "awaiting_approval"
  | "recount"
  | "disputed"
  | "processing"
  | "ready"
  | "completed"
  | "cancelled";

export type TimelineCode =
  | "confirmed"
  | "waiting_drop_off"
  | "rider_to_customer"
  | "to_laundry"
  | "received"
  | "paid"
  | "washing"
  | "ready_for_collection"
  | "ready"
  | "collected"
  | "to_customer"
  | "delivered"
  | "cancelled";

export type OrderSummary = {
  id: string;
  code: string;
  status: OrderStatus;
  branch_name: string;
  customer_name: string;
  scheduled_date: string;
  is_express: boolean;
  item_count: number;
  currency: string;
  total: number;
  expected_ready_at: string | null;
  finished_at: string | null;
  created_at: string;
};

export type OrderItem = {
  id: string;
  service: string;
  garment_type: string;
  service_name: string;
  garment_name: string;
  unit_amount: number;
  quantity: number;
  counted_quantity: number | null;
  billed_quantity: number;
};

export type HandoverStatus =
  "scheduled" | "rider_assigned" | "on_the_way" | "in_transit" | "done" | "failed";

export type RiderAction = "start" | "collect" | "hand_over" | "fail";

export type Handover = {
  id: string;
  direction: Direction;
  method: HandoverMethod;
  status: HandoverStatus;
  fee: number;
  charged: number;
  distance_km: string | null;
  phone: string;
  address: string;
  landmark: string;
  latitude: string | null;
  longitude: string | null;
  failure_reason: string;
  item_count: number | null;
  count_confirmed_at: string | null;
  retry_pay_by: string | null;
  next_action: RiderAction | null;
};

export type PhotoStage =
  | "collected_from_customer"
  | "received"
  | "collected_from_laundry"
  | "handed_to_laundry"
  | "delivered"
  | "claim";

export type OrderPhoto = { id: string; stage: PhotoStage; url: string; created_at: string };

export type ClaimStatus =
  | "open"
  | "under_review"
  | "waiting_customer"
  | "waiting_laundry"
  | "upheld"
  | "rejected"
  | "closed";
export type ClaimKind = "missing" | "damaged" | "other";
export type Responsible = "laundry" | "rider" | "simame";

export type Claim = {
  id: string;
  order: string;
  kind: ClaimKind;
  description: string;
  status: ClaimStatus;
  answer_by: string | null;
  responsible: Responsible | "";
  compensation: number;
  decision_reason: string;
  created_at: string;
  messages: {
    id: string;
    author_role: "customer" | "laundry" | "simame";
    body: string;
    created_at: string;
  }[];
};

export type Order = OrderSummary &
  Totals & {
    branch: Place;
    status_reason: string;
    items: OrderItem[];
    handovers: Handover[];
    counts: {
      id: string;
      items: { name: string; quantity: number }[];
      item_count: number;
      total: number;
      note: string;
      counted_by: string;
      created_at: string;
    }[];
    photos: OrderPhoto[];
    claims: Claim[];
    timeline: { code: TimelineCode; at: string | null }[];
    original_total: number;
    agreed_at: string | null;
    recounts: number;
    is_count_final: boolean;
    is_unwashed: boolean;
    answer_by: string | null;
    confirmed_at: string | null;
    received_at: string | null;
    ready_at: string | null;
    promised_ready_at: string | null;
    completed_at: string | null;
  };

export type CustomerOrder = Order & {
  amount_due: number;
  can_report: boolean;
  compensation_limit: number;
  review: { rating: number; comment: string; created_at: string } | null;
};

export type PartnerOrder = Order & {
  customer_phone: string;
  refuse_until: string | null;
  your_share: number;
};

export type RefundStatus = "pending" | "processing" | "done" | "failed";
export type Refund = {
  id: string;
  order: string;
  order_code: string;
  status: RefundStatus;
  amount: number;
  currency: string;
  reason: string;
  failure: string;
  created_at: string;
};

export type PaymentStatus = "pending" | "paid" | "failed" | "partly_refunded" | "refunded";
export type Payment = {
  id: string;
  order: string;
  reference: string;
  status: PaymentStatus;
  amount: number;
  currency: string;
  checkout_url: string;
  paid_at: string | null;
  refunds: Refund[];
};

export type TripStatus =
  "offered" | "accepted" | "started" | "collected" | "done" | "failed" | "declined" | "cancelled";

export type TripRecord = {
  id: string;
  direction: Direction;
  rider_name: string;
  rider_phone: string;
  status: TripStatus;
  rider_pay: number;
};

export type AdminOrder = Order & {
  customer_phone: string;
  laundry_commission_rate: string;
  rider_commission_rate: string;
  events: {
    record: "order" | "payment" | "inbound" | "return" | "claim";
    old_status: string;
    new_status: string;
    actor_label: string;
    note: string;
    created_at: string;
  }[];
  payments: Payment[];
  trips: TripRecord[];
  amount_due: number;
  shares: { laundry: number; riders: number; simame: number };
};

// --- Riders

export type TripAction = RiderAction | "accept" | "decline";

/** What a rider sees through the secret link. */
export type Trip = {
  code: string;
  direction: Direction;
  status: TripStatus;
  scheduled_date: string;
  currency: string;
  rider_pay: number;
  distance_km: string;
  wait_minutes: number;
  actions: TripAction[];
  needs_photo: boolean;
  laundry: Place;
  customer: {
    name: string;
    phone: string;
    address: string;
    landmark: string;
    map_link: string;
  } | null;
};

export type RiderStatus = "pending" | "approved" | "suspended";
export type RiderFile = "id_document" | "agreement";

export type Rider = {
  id: string;
  name: string;
  phone: string;
  city: string;
  city_name: string;
  guarantor_name: string;
  guarantor_phone: string;
  allows_recovery: boolean;
  payout_network: string;
  payout_number: string;
  payout_name: string;
  status: RiderStatus;
  files: Record<RiderFile, string | null>;
};

export type DispatchLine = Handover & {
  order: string;
  code: string;
  currency: string;
  scheduled_date: string;
  customer_name: string;
  branch: Place;
  branch_city: string;
  latest_trip: TripRecord | null;
};

// --- Money

export type PayoutStatus = "pending" | "paid" | "cancelled";
export type Payout = {
  id: string;
  payee_name: string;
  payee_kind: "laundry" | "rider";
  payout_network: string;
  payout_number: string;
  payout_name: string;
  status: PayoutStatus;
  amount: number;
  currency: string;
  transfer_reference: string;
  created_at: string;
  paid_at: string | null;
};

export type Earnings = Page<{
  id: string;
  kind: "payment" | "release" | "claim" | "payout";
  order_code: string | null;
  amount: number;
  currency: string;
  created_at: string;
}> & {
  balances: { currency: string; payable: number; held: number; owes: number }[];
  payouts: Payout[];
};

export type LedgerAccount =
  | "cash"
  | "customer_funds"
  | "laundry_earnings"
  | "rider_earnings"
  | "commission"
  | "payment_fees"
  | "payouts_due";

export type FinanceReport = {
  currency: string;
  accounts: Record<LedgerAccount, number>;
  is_balanced: boolean;
};

export type AdminClaim = Claim & {
  order_code: string;
  currency: string;
  branch_name: string;
  rider_name: string | null;
  can_recover_from_rider: boolean;
  compensation_limit: number;
};

export type CommissionRule = {
  id: string;
  city: string | null;
  city_name: string | null;
  partner: string | null;
  partner_name: string | null;
  rate: string;
};

export type Workload = Record<
  "partners" | "dispatch" | "disputes" | "claims" | "refunds" | "payouts" | "uncollected",
  number
>;

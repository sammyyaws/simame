export const routes = {
  home: "/",
  laundries: "/laundries",
  laundry: (id: string) => `/laundries/${id}`,
  orders: "/orders",
  order: (id: string) => `/orders/${id}`,
  signIn: "/sign-in",
  account: "/account",
  partner: "/partner",
  partnerDetails: "/partner/details",
  partnerDocuments: "/partner/documents",
  partnerOrders: "/partner/orders",
  partnerOrder: (id: string) => `/partner/orders/${id}`,
  partnerEarnings: "/partner/earnings",
  partnerBranches: "/partner/branches",
  partnerNewBranch: "/partner/branches/new",
  partnerBranch: (id: string) => `/partner/branches/${id}`,
  partnerSchedule: (id: string) => `/partner/branches/${id}/schedule`,
  partnerPrices: (id: string) => `/partner/branches/${id}/prices`,
  admin: "/admin",
  adminOrders: "/admin/orders",
  adminOrder: (id: string) => `/admin/orders/${id}`,
  adminDispatch: "/admin/dispatch",
  adminClaims: "/admin/claims",
  adminClaim: (id: string) => `/admin/claims/${id}`,
  adminRiders: "/admin/riders",
  adminNewRider: "/admin/riders/new",
  adminRider: (id: string) => `/admin/riders/${id}`,
  adminMoney: "/admin/money",
  adminSettings: "/admin/settings",
  adminPartner: (id: string) => `/admin/partners/${id}`,
  adminCities: "/admin/cities",
  adminNewCity: "/admin/cities/new",
  adminCity: (id: string) => `/admin/cities/${id}`,
  adminCatalogue: "/admin/catalogue",
};

export const signInTo = (next: string) => `${routes.signIn}?next=${encodeURIComponent(next)}`;

/** Only follow paths on this site, never a full address from the query string. */
export const safeNext = (next: string | null, fallback: string) =>
  next && /^\/(?![/\\])/.test(next) ? next : fallback;

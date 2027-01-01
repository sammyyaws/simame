export const routes = {
  home: "/",
  signIn: "/sign-in",
  account: "/account",
  partner: "/partner",
  partnerDetails: "/partner/details",
  partnerDocuments: "/partner/documents",
  partnerBranches: "/partner/branches",
  partnerNewBranch: "/partner/branches/new",
  partnerBranch: (id: string) => `/partner/branches/${id}`,
  partnerSchedule: (id: string) => `/partner/branches/${id}/schedule`,
  partnerPrices: (id: string) => `/partner/branches/${id}/prices`,
  admin: "/admin",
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

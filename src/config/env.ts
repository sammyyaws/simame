/** Public settings. Next.js replaces these names at build time, so each is written out in full. */
function required(name: string, value: string | undefined) {
  if (!value) throw new Error(`${name} is not set. Copy .env.example to .env.local.`);
  return value;
}

export const env = {
  locale: required("NEXT_PUBLIC_LOCALE", process.env.NEXT_PUBLIC_LOCALE),
  mapLink: required("NEXT_PUBLIC_MAP_LINK", process.env.NEXT_PUBLIC_MAP_LINK),
};

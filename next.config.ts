import type { NextConfig } from "next";

const apiUrl = process.env.API_URL;
if (!apiUrl) throw new Error("API_URL is not set. Copy .env.example to .env.local.");

const nextConfig: NextConfig = {
  agentRules: false,
  experimental: { agentUpgrade: false },
  turbopack: {
    rules: { "*.css": { loaders: ["@tailwindcss/turbopack"], as: "*.css" } },
  },
  // The browser only talks to this site, so the session cookie stays first-party.
  // Django paths end in a slash; Next.js must not strip it on the way through.
  skipTrailingSlashRedirect: true,
  rewrites: async () => [{ source: "/api/:path*/", destination: `${apiUrl}/api/:path*/` }],
};

export default nextConfig;

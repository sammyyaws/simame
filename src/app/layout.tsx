import type { Metadata } from "next";

import { SiteHeader } from "@/components/layout/site-header";
import { Notices } from "@/components/ui/notices";
import { env } from "@/config/env";
import { text } from "@/content";
import { themeScript } from "@/lib/theme-script";

import "./globals.css";
import { Providers } from "./providers";

export const metadata: Metadata = {
  title: { default: text.app.name, template: `%s | ${text.app.name}` },
  description: text.app.description,
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    // The script sets data-theme before React starts, so that one difference is expected.
    <html lang={env.locale} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>
        <Providers>
          <SiteHeader />
          <main className="mx-auto max-w-6xl px-4 pt-6 pb-20 sm:px-6">{children}</main>
          <Notices />
        </Providers>
      </body>
    </html>
  );
}

import type { Metadata, Viewport } from "next";

import { AppNav } from "@/components/AppNav";
import { Providers } from "@/components/Providers";

import "./globals.css";

export const metadata: Metadata = {
  title: "SUPNUM AI COMMAND",
  description:
    "Human command, approval and live operations dashboard for the SUPNUM AI COMMAND control plane.",
  applicationName: "SUPNUM AI COMMAND",
  robots: { index: false, follow: false },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#07111d",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Providers>
          <a className="skip-link" href="#main-content">
            Skip to main content
          </a>
          <div className="app-shell">
            <AppNav />
            <div className="app-main">
              <main className="main" id="main-content">
                {children}
              </main>
              <footer className="app-footer">
                <span>SUPNUM AI COMMAND — private control plane.</span>
                <span>
                  Data comes from the bridge. Missing values remain unknown; nothing is
                  fabricated.
                </span>
              </footer>
            </div>
          </div>
        </Providers>
      </body>
    </html>
  );
}

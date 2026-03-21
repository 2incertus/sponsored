import type { Metadata } from "next";
import "./globals.css";
import { Nav } from "@/components/nav";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL || "https://sponsored.library.icu"),
  title: "SPONSORED -- Who Bought Your Politicians?",
  description:
    "See which industries fund your elected officials and how that money correlates with their votes. Open source. No ads. No paywall.",
  openGraph: {
    title: "SPONSORED -- Who Bought Your Politicians?",
    description:
      "Campaign finance data meets voting records. NASCAR-style sponsor patches for every member of Congress.",
    type: "website",
    images: [{ url: "/api/og", width: 1200, height: 630, alt: "SPONSORED" }],
  },
  twitter: {
    card: "summary_large_image",
    title: "SPONSORED -- Who Bought Your Politicians?",
    description:
      "Campaign finance data meets voting records. See the Pay to Play score for every member of Congress.",
    images: ["/api/og"],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col" style={{ background: 'var(--background)', color: 'var(--foreground)' }}>
        <Nav />
        <main className="flex-1">{children}</main>
        <footer className="border-t py-10 px-6" style={{ borderColor: 'var(--ruled)' }}>
          <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
            <div className="font-display text-lg tracking-widest text-gold-dim" style={{ color: 'var(--gold-dim)' }}>
              SPONSORED
            </div>
            <div className="text-center md:text-right text-xs" style={{ color: '#525252' }}>
              <p>
                Data from{" "}
                <a href="https://www.fec.gov" className="underline hover:text-neutral-400" target="_blank" rel="noopener noreferrer">FEC</a>
                {" & "}
                <a href="https://www.opensecrets.org" className="underline hover:text-neutral-400" target="_blank" rel="noopener noreferrer">OpenSecrets</a>
                . Voting records from Congress.gov.
              </p>
              <p className="mt-1">
                Correlation, not causation. Open source. No ads. No paywall.
              </p>
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}

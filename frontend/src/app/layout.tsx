import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import { Nav } from "@/components/nav";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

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
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col bg-neutral-950 text-neutral-100">
        <Nav />
        <main className="flex-1">{children}</main>
        <footer className="border-t border-neutral-800 py-8 px-6">
          <div className="max-w-7xl mx-auto text-center text-sm text-neutral-500">
            <p>
              Campaign finance data provided by{" "}
              <a
                href="https://www.opensecrets.org"
                className="underline hover:text-neutral-300"
                target="_blank"
                rel="noopener noreferrer"
              >
                OpenSecrets.org
              </a>
              . Voting records from Congress.gov (public domain).
            </p>
            <p className="mt-2">
              The Pay to Play Score measures statistical correlation between
              funding sources and voting records. It does not prove causation.
            </p>
            <p className="mt-2">
              Open source. No ads. No paywall. No monetization.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}

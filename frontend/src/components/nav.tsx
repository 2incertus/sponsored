"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const links = [
  { href: "/leaderboard", label: "THE AUCTION BLOCK" },
  { href: "/compare", label: "COMPARE" },
  { href: "/quiz", label: "QUIZ" },
];

export function Nav() {
  const pathname = usePathname();

  return (
    <nav
      className="sticky top-0 z-50 backdrop-blur-md"
      style={{
        background: 'rgba(7, 8, 10, 0.85)',
        borderBottom: '1px solid var(--ruled)',
      }}
    >
      <div className="max-w-7xl mx-auto px-6 h-14 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-3 group">
          <span
            className="font-display text-2xl tracking-[0.2em] transition-colors"
            style={{ color: 'var(--gold)' }}
          >
            SPONSORED
          </span>
        </Link>

        <div className="flex items-center gap-1">
          {links.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="relative px-3 py-1.5 text-xs tracking-[0.15em] font-medium transition-all duration-200"
              style={{
                fontFamily: 'var(--font-display)',
                color: pathname === link.href || pathname.startsWith(link.href + '/')
                  ? 'var(--gold)'
                  : '#6b7280',
              }}
            >
              {link.label}
              {(pathname === link.href || pathname.startsWith(link.href + '/')) && (
                <span
                  className="absolute bottom-0 left-3 right-3 h-px"
                  style={{ background: 'var(--gold)' }}
                />
              )}
            </Link>
          ))}
        </div>
      </div>
    </nav>
  );
}

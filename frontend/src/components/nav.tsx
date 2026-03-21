"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";

const links = [
  { href: "/leaderboard", label: "THE AUCTION BLOCK" },
  { href: "/compare", label: "COMPARE" },
  { href: "/quiz", label: "QUIZ" },
];

export function Nav() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <nav
      className="sticky top-0 z-50 backdrop-blur-md"
      style={{
        background: 'rgba(7, 8, 10, 0.85)',
        borderBottom: '1px solid var(--ruled)',
      }}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-3 group" onClick={() => setOpen(false)}>
          <span
            className="font-display text-xl sm:text-2xl tracking-[0.2em] transition-colors"
            style={{ color: 'var(--gold)' }}
          >
            SPONSORED
          </span>
        </Link>

        {/* Desktop nav */}
        <div className="hidden sm:flex items-center gap-1">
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

        {/* Mobile hamburger */}
        <button
          className="sm:hidden flex flex-col gap-1.5 p-2"
          onClick={() => setOpen(!open)}
          aria-label="Menu"
        >
          <span
            className="block w-5 h-px transition-transform duration-200"
            style={{
              background: 'var(--gold)',
              transform: open ? 'rotate(45deg) translate(2px, 2px)' : 'none',
            }}
          />
          <span
            className="block w-5 h-px transition-opacity duration-200"
            style={{
              background: 'var(--gold)',
              opacity: open ? 0 : 1,
            }}
          />
          <span
            className="block w-5 h-px transition-transform duration-200"
            style={{
              background: 'var(--gold)',
              transform: open ? 'rotate(-45deg) translate(2px, -2px)' : 'none',
            }}
          />
        </button>
      </div>

      {/* Mobile menu */}
      {open && (
        <div
          className="sm:hidden px-4 pb-4 animate-fade-in"
          style={{ borderTop: '1px solid var(--ruled)' }}
        >
          {links.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              onClick={() => setOpen(false)}
              className="block py-3 text-sm tracking-[0.15em] transition-colors"
              style={{
                fontFamily: 'var(--font-display)',
                color: pathname === link.href ? 'var(--gold)' : '#6b7280',
                borderBottom: '1px solid var(--ruled)',
              }}
            >
              {link.label}
            </Link>
          ))}
        </div>
      )}
    </nav>
  );
}

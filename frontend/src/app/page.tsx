"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

function AnimatedCounter({ target, prefix = "", suffix = "", duration = 2000 }: {
  target: number; prefix?: string; suffix?: string; duration?: number;
}) {
  const [count, setCount] = useState(0);
  const [started, setStarted] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setStarted(true), 400);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (!started) return;
    const steps = 60;
    const increment = target / steps;
    let current = 0;
    const interval = setInterval(() => {
      current += increment;
      if (current >= target) {
        setCount(target);
        clearInterval(interval);
      } else {
        setCount(Math.floor(current));
      }
    }, duration / steps);
    return () => clearInterval(interval);
  }, [started, target, duration]);

  return <span>{prefix}{count.toLocaleString()}{suffix}</span>;
}

export default function Home() {
  const [search, setSearch] = useState("");
  const [stats, setStats] = useState<Record<string, number> | null>(null);
  const router = useRouter();

  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8940";

  useEffect(() => {
    fetch(`${apiBase}/api/stats`)
      .then(r => r.ok ? r.json() : null)
      .then(setStats)
      .catch(() => null);
  }, [apiBase]);

  const handleSearch = () => {
    if (search.trim()) {
      router.push(`/leaderboard?search=${encodeURIComponent(search.trim())}`);
    }
  };

  return (
    <div className="flex flex-col">
      {/* Hero */}
      <section className="relative overflow-hidden min-h-[80vh] sm:min-h-[85vh] flex items-center justify-center">
        {/* Background grid -- hidden on mobile for performance */}
        <div className="absolute inset-0 hidden sm:block" style={{
          backgroundImage: `
            linear-gradient(rgba(201, 168, 76, 0.03) 1px, transparent 1px),
            linear-gradient(90deg, rgba(201, 168, 76, 0.03) 1px, transparent 1px)
          `,
          backgroundSize: '60px 60px',
        }} />
        <div className="absolute inset-0" style={{
          background: 'radial-gradient(ellipse at 50% 30%, rgba(201, 168, 76, 0.06) 0%, transparent 60%)',
        }} />

        <div className="relative w-full max-w-5xl mx-auto px-4 sm:px-6 py-16 sm:py-24">
          {/* Classified header -- shortened on mobile */}
          <div className="animate-fade-up flex items-center gap-3 sm:gap-4 mb-6 sm:mb-8">
            <div className="h-px flex-1" style={{ background: 'var(--gold-dim)' }} />
            <span
              className="text-[10px] sm:text-xs tracking-[0.2em] sm:tracking-[0.3em] whitespace-nowrap"
              style={{ color: 'var(--gold-dim)', fontFamily: 'var(--font-data)' }}
            >
              <span className="hidden sm:inline">CAMPAIGN FINANCE TRANSPARENCY PROJECT</span>
              <span className="sm:hidden">TRANSPARENCY PROJECT</span>
            </span>
            <div className="h-px flex-1" style={{ background: 'var(--gold-dim)' }} />
          </div>

          {/* Main headline */}
          <h1
            className="animate-fade-up font-display text-center leading-[0.9]"
            style={{
              fontSize: 'clamp(2.8rem, 10vw, 8rem)',
              letterSpacing: '0.04em',
              animationDelay: '100ms',
            }}
          >
            EVERY POLITICIAN
            <br />
            HAS A{" "}
            <span style={{ color: 'var(--gold)' }}>PRICE TAG</span>
          </h1>

          {/* Subhead */}
          <p
            className="animate-fade-up text-center mx-auto mt-6 sm:mt-8 text-base sm:text-xl italic leading-relaxed px-2"
            style={{
              maxWidth: '38rem',
              color: '#9ca3af',
              animationDelay: '200ms',
              fontFamily: 'var(--font-serif)',
            }}
          >
            The data is public. The connections are hidden in plain sight.
            We just made them impossible to ignore.
          </p>

          {/* Search -- stacked on mobile */}
          <div className="animate-fade-up mt-10 sm:mt-14 max-w-xl mx-auto" style={{ animationDelay: '300ms' }}>
            <div className="flex flex-col sm:flex-row sm:relative gap-3 sm:gap-0">
              <input
                type="text"
                placeholder="Search any politician..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleSearch()}
                className="w-full px-4 sm:px-6 py-3.5 sm:py-4 text-base rounded-none focus:outline-none transition-all"
                style={{
                  background: 'var(--paper)',
                  border: '1px solid var(--ruled)',
                  borderBottom: '2px solid var(--gold-dim)',
                  fontFamily: 'var(--font-body)',
                  color: 'var(--foreground)',
                }}
                onFocus={(e) => { e.target.style.borderBottomColor = 'var(--gold)'; }}
                onBlur={(e) => { e.target.style.borderBottomColor = 'var(--gold-dim)'; }}
              />
              <button
                onClick={handleSearch}
                className="sm:absolute sm:right-2 sm:top-1/2 sm:-translate-y-1/2 px-6 py-3 sm:py-2 font-display tracking-widest text-sm transition-all text-center"
                style={{
                  background: 'var(--gold)',
                  color: 'var(--background)',
                }}
              >
                INVESTIGATE
              </button>
            </div>
          </div>

          {/* Stats -- responsive grid */}
          <div className="animate-fade-up mt-14 sm:mt-20 stagger" style={{ animationDelay: '500ms' }}>
            <div className="grid grid-cols-3 gap-4 sm:gap-8 max-w-2xl mx-auto">
              <div className="animate-fade-up text-center">
                <div className="font-display text-3xl sm:text-5xl" style={{ color: 'var(--foreground)' }}>
                  <AnimatedCounter target={stats?.in_office || 538} />
                </div>
                <div className="mt-1.5 sm:mt-2 text-[9px] sm:text-xs tracking-[0.15em] sm:tracking-[0.2em] uppercase" style={{ color: 'var(--gold-dim)', fontFamily: 'var(--font-data)' }}>
                  Members
                </div>
              </div>
              <div className="animate-fade-up text-center">
                <div className="font-display text-3xl sm:text-5xl" style={{ color: 'var(--gold)' }}>
                  {stats?.contributions
                    ? <AnimatedCounter target={Math.round(stats.contributions / 1000000)} suffix="M" prefix="$" />
                    : "$--"
                  }
                </div>
                <div className="mt-1.5 sm:mt-2 text-[9px] sm:text-xs tracking-[0.15em] sm:tracking-[0.2em] uppercase" style={{ color: 'var(--gold-dim)', fontFamily: 'var(--font-data)' }}>
                  Tracked
                </div>
              </div>
              <div className="animate-fade-up text-center">
                <div className="font-display text-3xl sm:text-5xl" style={{ color: 'var(--foreground)' }}>
                  <AnimatedCounter target={stats?.bills || 14357} />
                </div>
                <div className="mt-1.5 sm:mt-2 text-[9px] sm:text-xs tracking-[0.15em] sm:tracking-[0.2em] uppercase" style={{ color: 'var(--gold-dim)', fontFamily: 'var(--font-data)' }}>
                  Bills
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Feature cards -- stack on mobile */}
      <section className="py-12 sm:py-20 px-4 sm:px-6" style={{ borderTop: '1px solid var(--ruled)' }}>
        <div className="max-w-6xl mx-auto grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-6 stagger">
          <Link href="/leaderboard" className="evidence-card glow-gold rounded-sm p-6 sm:p-8 group animate-fade-up transition-all duration-300">
            <div className="flex items-center gap-3 mb-3 sm:mb-4">
              <span className="stamp text-[10px] sm:text-xs" style={{ color: 'var(--blood-bright)', borderColor: 'var(--blood-bright)' }}>
                RANKED
              </span>
            </div>
            <h3 className="font-display text-2xl sm:text-3xl tracking-wider mb-2 sm:mb-3 transition-colors" style={{ color: 'var(--foreground)' }}>
              THE AUCTION BLOCK
            </h3>
            <p className="font-serif italic text-sm leading-relaxed" style={{ color: '#9ca3af', fontFamily: 'var(--font-serif)' }}>
              Every sitting member of Congress, ranked by how much money they take
              and how loyally they vote for their donors.
            </p>
            <div className="mt-4 sm:mt-6 text-xs tracking-[0.15em] font-display" style={{ color: 'var(--gold-dim)' }}>
              VIEW LEADERBOARD &rarr;
            </div>
          </Link>

          <Link href="/quiz" className="evidence-card glow-gold rounded-sm p-6 sm:p-8 group animate-fade-up transition-all duration-300">
            <div className="flex items-center gap-3 mb-3 sm:mb-4">
              <span className="stamp text-[10px] sm:text-xs" style={{ color: 'var(--gold)', borderColor: 'var(--gold)' }}>
                INTERACTIVE
              </span>
            </div>
            <h3 className="font-display text-2xl sm:text-3xl tracking-wider mb-2 sm:mb-3 transition-colors" style={{ color: 'var(--foreground)' }}>
              GUESS WHO BOUGHT THEM
            </h3>
            <p className="font-serif italic text-sm leading-relaxed" style={{ color: '#9ca3af', fontFamily: 'var(--font-serif)' }}>
              Think you know which industries own your politicians?
              Test your instincts. Share your score.
            </p>
            <div className="mt-4 sm:mt-6 text-xs tracking-[0.15em] font-display" style={{ color: 'var(--gold-dim)' }}>
              TAKE THE QUIZ &rarr;
            </div>
          </Link>

          <div className="evidence-card glow-gold rounded-sm p-6 sm:p-8 animate-fade-up sm:col-span-2 lg:col-span-1">
            <div className="flex items-center gap-3 mb-3 sm:mb-4">
              <span className="stamp text-[10px] sm:text-xs" style={{ color: '#10b981', borderColor: '#10b981' }}>
                SHAREABLE
              </span>
            </div>
            <h3 className="font-display text-2xl sm:text-3xl tracking-wider mb-2 sm:mb-3" style={{ color: 'var(--foreground)' }}>
              THE RECEIPT
            </h3>
            <p className="font-serif italic text-sm leading-relaxed mb-4 sm:mb-6" style={{ color: '#9ca3af', fontFamily: 'var(--font-serif)' }}>
              A shareable card showing exactly who paid for your representative.
              Built for Instagram, TikTok, and X.
            </p>
            <div className="flex gap-2">
              <input
                type="text"
                placeholder="ZIP CODE"
                maxLength={5}
                className="flex-1 px-3 py-2.5 rounded-none text-xs tracking-widest focus:outline-none font-display"
                style={{
                  background: 'var(--ink)',
                  border: '1px solid var(--ruled)',
                  color: 'var(--foreground)',
                }}
              />
              <button
                className="px-4 py-2.5 text-xs font-display tracking-widest transition-colors"
                style={{ background: 'var(--gold)', color: 'var(--background)' }}
              >
                GO
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* How it works -- 2x2 on mobile, 4 col on desktop */}
      <section className="py-16 sm:py-24 px-4 sm:px-6" style={{ borderTop: '1px solid var(--ruled)', background: 'var(--paper)' }}>
        <div className="max-w-4xl mx-auto">
          <div className="flex items-center gap-3 sm:gap-4 mb-10 sm:mb-16">
            <div className="h-px flex-1" style={{ background: 'var(--ruled)' }} />
            <h2 className="font-display text-lg sm:text-2xl tracking-[0.2em] sm:tracking-[0.3em]" style={{ color: 'var(--gold-dim)' }}>
              HOW IT WORKS
            </h2>
            <div className="h-px flex-1" style={{ background: 'var(--ruled)' }} />
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-8 sm:gap-12 stagger">
            {[
              { n: "01", title: "FOLLOW THE MONEY", desc: "Every campaign contribution from FEC records, categorized by industry and employer." },
              { n: "02", title: "TRACK THE LOBBYING", desc: "Which bills each industry lobbied for or against, from Senate disclosure filings." },
              { n: "03", title: "CHECK THE VOTES", desc: "How each politician voted on the bills their donors cared about most." },
              { n: "04", title: "SCORE ALIGNMENT", desc: "The Pay to Play Score: how often they vote the way their money wants." },
            ].map((item) => (
              <div key={item.n} className="animate-fade-up">
                <div
                  className="font-display text-4xl sm:text-5xl mb-3 sm:mb-4"
                  style={{ color: 'var(--gold)', opacity: 0.3 }}
                >
                  {item.n}
                </div>
                <div className="font-display text-xs sm:text-sm tracking-[0.1em] sm:tracking-[0.15em] mb-2 sm:mb-3" style={{ color: 'var(--foreground)' }}>
                  {item.title}
                </div>
                <p className="text-[11px] sm:text-xs leading-relaxed" style={{ color: '#9ca3af' }}>
                  {item.desc}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-16 sm:py-20 px-4 sm:px-6 text-center" style={{ borderTop: '1px solid var(--ruled)' }}>
        <p className="font-serif italic text-lg sm:text-2xl mx-auto px-4" style={{ maxWidth: '32rem', color: '#9ca3af', fontFamily: 'var(--font-serif)' }}>
          &ldquo;Democracy works better when you can see the receipts.&rdquo;
        </p>
        <div className="mt-3 text-[10px] sm:text-xs tracking-[0.2em]" style={{ color: 'var(--gold-dim)' }}>
          OPEN SOURCE &middot; NO ADS &middot; NO PAYWALL
        </div>
        <Link
          href="/leaderboard"
          className="inline-block mt-8 sm:mt-10 px-8 sm:px-10 py-3.5 font-display tracking-[0.2em] text-sm transition-all"
          style={{ background: 'var(--gold)', color: 'var(--background)' }}
        >
          SEE THE LEADERBOARD
        </Link>
      </section>
    </div>
  );
}

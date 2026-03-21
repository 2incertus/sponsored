"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
// formatMoney used in stats display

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
      <section className="relative overflow-hidden min-h-[85vh] flex items-center justify-center">
        {/* Background grid */}
        <div className="absolute inset-0" style={{
          backgroundImage: `
            linear-gradient(rgba(201, 168, 76, 0.03) 1px, transparent 1px),
            linear-gradient(90deg, rgba(201, 168, 76, 0.03) 1px, transparent 1px)
          `,
          backgroundSize: '60px 60px',
        }} />
        {/* Radial fade */}
        <div className="absolute inset-0" style={{
          background: 'radial-gradient(ellipse at 50% 30%, rgba(201, 168, 76, 0.06) 0%, transparent 60%)',
        }} />

        <div className="relative max-w-5xl mx-auto px-6 py-24">
          {/* Classified header */}
          <div className="animate-fade-up flex items-center gap-4 mb-8">
            <div className="h-px flex-1" style={{ background: 'var(--gold-dim)' }} />
            <span
              className="text-xs tracking-[0.3em] font-data"
              style={{ color: 'var(--gold-dim)', fontFamily: 'var(--font-data)' }}
            >
              CAMPAIGN FINANCE TRANSPARENCY PROJECT
            </span>
            <div className="h-px flex-1" style={{ background: 'var(--gold-dim)' }} />
          </div>

          {/* Main headline */}
          <h1
            className="animate-fade-up font-display text-center leading-[0.9]"
            style={{
              fontSize: 'clamp(3.5rem, 10vw, 8rem)',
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
            className="animate-fade-up font-serif text-center mx-auto mt-8 text-lg md:text-xl italic leading-relaxed"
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

          {/* Search */}
          <div className="animate-fade-up mt-14 max-w-xl mx-auto" style={{ animationDelay: '300ms' }}>
            <div className="relative">
              <input
                type="text"
                placeholder="Search any politician..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleSearch()}
                className="w-full px-6 py-4 text-lg rounded-none focus:outline-none transition-all"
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
                className="absolute right-2 top-1/2 -translate-y-1/2 px-6 py-2 font-display tracking-widest text-sm transition-all"
                style={{
                  background: 'var(--gold)',
                  color: 'var(--background)',
                }}
                onMouseEnter={(e) => { e.currentTarget.style.background = '#dbb85a'; }}
                onMouseLeave={(e) => { e.currentTarget.style.background = 'var(--gold)'; }}
              >
                INVESTIGATE
              </button>
            </div>
          </div>

          {/* Stats */}
          <div className="animate-fade-up mt-20 stagger" style={{ animationDelay: '500ms' }}>
            <div className="grid grid-cols-3 gap-8 max-w-2xl mx-auto">
              <div className="animate-fade-up text-center">
                <div className="font-display text-4xl md:text-5xl" style={{ color: 'var(--foreground)' }}>
                  <AnimatedCounter target={stats?.in_office || 538} />
                </div>
                <div className="mt-2 text-xs tracking-[0.2em] uppercase" style={{ color: 'var(--gold-dim)', fontFamily: 'var(--font-data)' }}>
                  Members Tracked
                </div>
              </div>
              <div className="animate-fade-up text-center">
                <div className="font-display text-4xl md:text-5xl" style={{ color: 'var(--gold)' }}>
                  {stats?.contributions
                    ? <AnimatedCounter target={Math.round(stats.contributions / 1000)} suffix="K" prefix="$" />
                    : "$--"
                  }
                </div>
                <div className="mt-2 text-xs tracking-[0.2em] uppercase" style={{ color: 'var(--gold-dim)', fontFamily: 'var(--font-data)' }}>
                  Contributions Tracked
                </div>
              </div>
              <div className="animate-fade-up text-center">
                <div className="font-display text-4xl md:text-5xl" style={{ color: 'var(--foreground)' }}>
                  <AnimatedCounter target={stats?.bills || 14357} />
                </div>
                <div className="mt-2 text-xs tracking-[0.2em] uppercase" style={{ color: 'var(--gold-dim)', fontFamily: 'var(--font-data)' }}>
                  Bills Analyzed
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Feature cards */}
      <section className="py-20 px-6" style={{ borderTop: '1px solid var(--ruled)' }}>
        <div className="max-w-6xl mx-auto grid md:grid-cols-3 gap-6 stagger">
          {/* The Auction Block */}
          <Link href="/leaderboard" className="evidence-card glow-gold rounded-sm p-8 group animate-fade-up transition-all duration-300">
            <div className="flex items-center gap-3 mb-4">
              <span className="stamp text-xs" style={{ color: 'var(--blood-bright)', borderColor: 'var(--blood-bright)' }}>
                RANKED
              </span>
            </div>
            <h3 className="font-display text-3xl tracking-wider mb-3 transition-colors" style={{ color: 'var(--foreground)' }}>
              THE AUCTION BLOCK
            </h3>
            <p className="font-serif italic text-sm leading-relaxed" style={{ color: '#6b7280', fontFamily: 'var(--font-serif)' }}>
              Every sitting member of Congress, ranked by how much money they take
              and how loyally they vote for their donors.
            </p>
            <div className="mt-6 text-xs tracking-[0.15em] font-display transition-colors" style={{ color: 'var(--gold-dim)' }}>
              VIEW LEADERBOARD &rarr;
            </div>
          </Link>

          {/* Guess Who */}
          <Link href="/quiz" className="evidence-card glow-gold rounded-sm p-8 group animate-fade-up transition-all duration-300">
            <div className="flex items-center gap-3 mb-4">
              <span className="stamp text-xs" style={{ color: 'var(--gold)', borderColor: 'var(--gold)' }}>
                INTERACTIVE
              </span>
            </div>
            <h3 className="font-display text-3xl tracking-wider mb-3 transition-colors" style={{ color: 'var(--foreground)' }}>
              GUESS WHO BOUGHT THEM
            </h3>
            <p className="font-serif italic text-sm leading-relaxed" style={{ color: '#6b7280', fontFamily: 'var(--font-serif)' }}>
              Think you know which industries own your politicians?
              Test your instincts. Share your score.
            </p>
            <div className="mt-6 text-xs tracking-[0.15em] font-display transition-colors" style={{ color: 'var(--gold-dim)' }}>
              TAKE THE QUIZ &rarr;
            </div>
          </Link>

          {/* The Receipt */}
          <div className="evidence-card glow-gold rounded-sm p-8 animate-fade-up">
            <div className="flex items-center gap-3 mb-4">
              <span className="stamp text-xs" style={{ color: '#10b981', borderColor: '#10b981' }}>
                SHAREABLE
              </span>
            </div>
            <h3 className="font-display text-3xl tracking-wider mb-3" style={{ color: 'var(--foreground)' }}>
              THE RECEIPT
            </h3>
            <p className="font-serif italic text-sm leading-relaxed mb-6" style={{ color: '#6b7280', fontFamily: 'var(--font-serif)' }}>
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

      {/* How it works */}
      <section className="py-24 px-6" style={{ borderTop: '1px solid var(--ruled)', background: 'var(--paper)' }}>
        <div className="max-w-4xl mx-auto">
          <div className="flex items-center gap-4 mb-16">
            <div className="h-px flex-1" style={{ background: 'var(--ruled)' }} />
            <h2 className="font-display text-2xl tracking-[0.3em]" style={{ color: 'var(--gold-dim)' }}>
              HOW IT WORKS
            </h2>
            <div className="h-px flex-1" style={{ background: 'var(--ruled)' }} />
          </div>

          <div className="grid md:grid-cols-4 gap-12 stagger">
            {[
              { n: "01", title: "FOLLOW THE MONEY", desc: "Every campaign contribution from FEC records, categorized by industry and employer." },
              { n: "02", title: "TRACK THE LOBBYING", desc: "Which bills each industry lobbied for or against, from Senate disclosure filings." },
              { n: "03", title: "CHECK THE VOTES", desc: "How each politician voted on the bills their donors cared about most." },
              { n: "04", title: "SCORE ALIGNMENT", desc: "The Pay to Play Score: how often they vote the way their money wants." },
            ].map((item) => (
              <div key={item.n} className="animate-fade-up">
                <div
                  className="font-display text-5xl mb-4"
                  style={{ color: 'var(--gold)', opacity: 0.3 }}
                >
                  {item.n}
                </div>
                <div className="font-display text-sm tracking-[0.15em] mb-3" style={{ color: 'var(--foreground)' }}>
                  {item.title}
                </div>
                <p className="text-xs leading-relaxed" style={{ color: '#6b7280' }}>
                  {item.desc}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20 px-6 text-center" style={{ borderTop: '1px solid var(--ruled)' }}>
        <p className="font-serif italic text-xl md:text-2xl mx-auto" style={{ maxWidth: '32rem', color: '#9ca3af', fontFamily: 'var(--font-serif)' }}>
          &ldquo;Democracy works better when you can see the receipts.&rdquo;
        </p>
        <div className="mt-3 text-xs tracking-[0.2em]" style={{ color: 'var(--gold-dim)' }}>
          OPEN SOURCE &middot; NO ADS &middot; NO PAYWALL
        </div>
        <Link
          href="/leaderboard"
          className="inline-block mt-10 px-10 py-3.5 font-display tracking-[0.2em] text-sm transition-all"
          style={{ background: 'var(--gold)', color: 'var(--background)' }}
        >
          SEE THE LEADERBOARD
        </Link>
      </section>
    </div>
  );
}

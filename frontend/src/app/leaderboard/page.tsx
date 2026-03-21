"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { formatMoney, scoreColor } from "@/lib/api";
import type { Legislator } from "@/lib/api";

const STATES = [
  "AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA","HI","ID","IL","IN",
  "IA","KS","KY","LA","ME","MD","MA","MI","MN","MS","MO","MT","NE","NV",
  "NH","NJ","NM","NY","NC","ND","OH","OK","OR","PA","RI","SC","SD","TN",
  "TX","UT","VT","VA","WA","WV","WI","WY",
];

export default function LeaderboardPage() {
  return (
    <Suspense fallback={
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-12" style={{ color: 'var(--gold-dim)' }}>
        <span className="font-data text-xs tracking-widest">LOADING DOSSIERS...</span>
      </div>
    }>
      <LeaderboardContent />
    </Suspense>
  );
}

function LeaderboardContent() {
  const searchParams = useSearchParams();
  const [legislators, setLegislators] = useState<Legislator[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [party, setParty] = useState(searchParams.get("party") || "");
  const [state, setState] = useState(searchParams.get("state") || "");
  const [chamber, setChamber] = useState(searchParams.get("chamber") || "");
  const [search, setSearch] = useState(searchParams.get("search") || "");

  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8940";

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const qs = new URLSearchParams();
        if (party) qs.set("party", party);
        if (state) qs.set("state", state);
        if (chamber) qs.set("chamber", chamber);
        if (search) qs.set("search", search);
        qs.set("limit", "100");
        const res = await fetch(`${apiBase}/api/leaderboard?${qs}`);
        if (res.ok) {
          const data = await res.json();
          setLegislators(data.leaderboard || []);
          setTotal(data.total || 0);
        }
      } catch { /* API not available */ }
      setLoading(false);
    };
    fetchData();
  }, [party, state, chamber, search, apiBase]);

  const partyClass = (p: string) => {
    if (p === "Republican") return "party-r";
    if (p === "Democrat") return "party-d";
    return "party-i";
  };

  const selectStyle = {
    background: 'var(--ink)',
    border: '1px solid var(--ruled)',
    color: 'var(--foreground)',
    fontFamily: 'var(--font-data)',
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 sm:py-12">
      {/* Header */}
      <div className="mb-6 sm:mb-10 animate-fade-up">
        <div className="flex items-center gap-3 mb-2 sm:mb-3">
          <span className="stamp text-[10px] sm:text-xs" style={{ color: 'var(--blood-bright)', borderColor: 'var(--blood-bright)' }}>
            RANKED
          </span>
          <span className="text-[10px] sm:text-xs tracking-[0.15em] sm:tracking-[0.2em]" style={{ color: 'var(--gold-dim)', fontFamily: 'var(--font-data)' }}>
            119TH CONGRESS
          </span>
        </div>
        <h1 className="font-display text-4xl sm:text-6xl tracking-wider">
          THE AUCTION BLOCK
        </h1>
        <p className="mt-2 sm:mt-3 font-serif italic text-xs sm:text-sm" style={{ color: '#9ca3af', fontFamily: 'var(--font-serif)' }}>
          Every sitting member of Congress, ranked by total campaign contributions.
        </p>
      </div>

      {/* Filters -- horizontal scroll on mobile */}
      <div className="flex flex-nowrap sm:flex-wrap gap-2 sm:gap-3 mb-4 sm:mb-6 animate-fade-up overflow-x-auto pb-2 -mx-4 px-4 sm:mx-0 sm:px-0" style={{ animationDelay: '100ms' }}>
        <input
          type="text"
          placeholder="SEARCH..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="px-3 sm:px-4 py-2.5 rounded-none text-[11px] sm:text-xs tracking-widest focus:outline-none font-display shrink-0"
          style={{ ...selectStyle, minWidth: '140px' }}
          onFocus={(e) => { e.target.style.borderColor = 'var(--gold)'; }}
          onBlur={(e) => { e.target.style.borderColor = 'var(--ruled)'; }}
        />
        <select value={party} onChange={(e) => setParty(e.target.value)}
          className="px-3 sm:px-4 py-2.5 rounded-none text-[11px] sm:text-xs tracking-wider focus:outline-none shrink-0"
          style={selectStyle}>
          <option value="">PARTY</option>
          <option value="Republican">REP</option>
          <option value="Democrat">DEM</option>
          <option value="Independent">IND</option>
        </select>
        <select value={state} onChange={(e) => setState(e.target.value)}
          className="px-3 sm:px-4 py-2.5 rounded-none text-[11px] sm:text-xs tracking-wider focus:outline-none shrink-0"
          style={selectStyle}>
          <option value="">STATE</option>
          {STATES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <select value={chamber} onChange={(e) => setChamber(e.target.value)}
          className="px-3 sm:px-4 py-2.5 rounded-none text-[11px] sm:text-xs tracking-wider focus:outline-none shrink-0"
          style={selectStyle}>
          <option value="">CHAMBER</option>
          <option value="house">HOUSE</option>
          <option value="senate">SENATE</option>
        </select>
      </div>

      {/* Count */}
      <div className="mb-3 sm:mb-4 text-[10px] sm:text-xs tracking-[0.15em]" style={{ color: 'var(--gold-dim)', fontFamily: 'var(--font-data)' }}>
        {loading ? "QUERYING..." : `${total.toLocaleString()} LEGISLATORS`}
      </div>

      {/* Desktop table */}
      <div className="hidden md:block animate-fade-up overflow-hidden" style={{ animationDelay: '200ms', background: 'var(--paper)', border: '1px solid var(--ruled)' }}>
        <div className="grid grid-cols-[3rem_1fr_5rem_5rem_6rem_8rem] gap-0 text-xs tracking-[0.12em] py-3 px-4"
          style={{ background: 'var(--ink)', color: 'var(--gold-dim)', fontFamily: 'var(--font-data)', borderBottom: '1px solid var(--ruled)' }}>
          <span>#</span>
          <span>NAME</span>
          <span>PARTY</span>
          <span>STATE</span>
          <span className="text-right">SCORE</span>
          <span className="text-right">TOTAL RAISED</span>
        </div>

        <div className="stagger">
          {legislators.map((leg, i) => {
            const maxContrib = legislators[0]?.total_contributions || 1;
            const barWidth = leg.total_contributions ? (leg.total_contributions / maxContrib) * 100 : 0;

            return (
              <Link
                key={leg.bioguide_id}
                href={`/legislator/${leg.bioguide_id}`}
                className="animate-fade-up grid grid-cols-[3rem_1fr_5rem_5rem_6rem_8rem] gap-0 py-3.5 px-4 items-center transition-all duration-200 relative group"
                style={{ borderBottom: '1px solid var(--ruled)' }}
                onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(201, 168, 76, 0.03)'; }}
                onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
              >
                <div className="absolute left-0 top-0 bottom-0 transition-all duration-500 opacity-0 group-hover:opacity-100"
                  style={{ width: `${barWidth}%`, background: 'linear-gradient(90deg, rgba(201, 168, 76, 0.04) 0%, transparent 100%)' }} />

                <span className="text-xs tabular-nums relative" style={{ color: '#525252', fontFamily: 'var(--font-data)' }}>
                  {String(leg.rank_overall || i + 1).padStart(3, '0')}
                </span>
                <span className="font-medium text-sm relative flex items-center gap-2">
                  {leg.photo_url && (
                    <img src={leg.photo_url} alt="" className="w-7 h-7 rounded-full object-cover"
                      style={{ border: '1px solid var(--ruled)' }}
                      onError={(e) => { (e.target as HTMLImageElement).style.display = 'none'; }} />
                  )}
                  <span>{leg.last_name}, {leg.first_name}</span>
                  <span className="text-xs" style={{ color: '#525252' }}>{leg.chamber === "senate" ? "Sen." : "Rep."}</span>
                </span>
                <span className={`text-xs font-display tracking-wider relative ${partyClass(leg.party)}`}>{leg.party?.[0] || "?"}</span>
                <span className="text-xs tabular-nums relative" style={{ color: '#6b7280', fontFamily: 'var(--font-data)' }}>
                  {leg.state}{leg.district ? `-${leg.district}` : ""}
                </span>
                <span className={`text-right text-sm font-bold tabular-nums relative ${scoreColor(leg.pay_to_play_score)}`}
                  style={{ fontFamily: 'var(--font-data)' }}>
                  {leg.pay_to_play_score !== null ? `${Math.round(leg.pay_to_play_score)}%` : "--"}
                </span>
                <span className="text-right text-sm tabular-nums relative" style={{ color: 'var(--gold)', fontFamily: 'var(--font-data)' }}>
                  {leg.total_contributions ? formatMoney(leg.total_contributions) : "--"}
                </span>
              </Link>
            );
          })}
        </div>
      </div>

      {/* Mobile card layout */}
      <div className="md:hidden space-y-2 animate-fade-up" style={{ animationDelay: '200ms' }}>
        {legislators.map((leg, i) => (
          <Link
            key={leg.bioguide_id}
            href={`/legislator/${leg.bioguide_id}`}
            className="evidence-card block p-4 active:scale-[0.99] transition-transform"
          >
            <div className="flex items-center gap-3">
              {/* Rank */}
              <span className="text-lg font-display w-8 text-center" style={{ color: '#525252' }}>
                {leg.rank_overall || i + 1}
              </span>

              {/* Photo */}
              {leg.photo_url && (
                <img
                  src={leg.photo_url}
                  alt=""
                  className="w-10 h-10 rounded-full object-cover shrink-0"
                  style={{ border: '1px solid var(--ruled)' }}
                  onError={(e) => { (e.target as HTMLImageElement).style.display = 'none'; }}
                />
              )}

              {/* Info */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-medium text-sm truncate" style={{ color: 'var(--foreground)' }}>
                    {leg.first_name} {leg.last_name}
                  </span>
                  <span className={`text-xs font-display ${partyClass(leg.party)}`}>
                    ({leg.party?.[0]})
                  </span>
                </div>
                <div className="text-[11px] mt-0.5" style={{ color: '#6b7280', fontFamily: 'var(--font-data)' }}>
                  {leg.chamber === "senate" ? "Senator" : "Rep."} -- {leg.state}{leg.district ? `-${leg.district}` : ""}
                </div>
              </div>

              {/* Amount */}
              <div className="text-right shrink-0">
                <div className="text-sm font-bold tabular-nums" style={{ color: 'var(--gold)', fontFamily: 'var(--font-data)' }}>
                  {leg.total_contributions ? formatMoney(leg.total_contributions) : "--"}
                </div>
                {leg.pay_to_play_score !== null && (
                  <div className={`text-xs font-bold tabular-nums ${scoreColor(leg.pay_to_play_score)}`}
                    style={{ fontFamily: 'var(--font-data)' }}>
                    {Math.round(leg.pay_to_play_score)}%
                  </div>
                )}
              </div>
            </div>
          </Link>
        ))}
      </div>

      {/* Empty state */}
      {!loading && legislators.length === 0 && (
        <div className="px-4 py-16 text-center font-serif italic" style={{ color: '#525252', fontFamily: 'var(--font-serif)' }}>
          No records found matching your filters.
        </div>
      )}
    </div>
  );
}

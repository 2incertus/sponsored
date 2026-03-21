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
      <div className="max-w-7xl mx-auto px-6 py-12" style={{ color: 'var(--gold-dim)' }}>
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
    <div className="max-w-7xl mx-auto px-6 py-12">
      {/* Header */}
      <div className="mb-10 animate-fade-up">
        <div className="flex items-center gap-3 mb-3">
          <span className="stamp text-xs" style={{ color: 'var(--blood-bright)', borderColor: 'var(--blood-bright)' }}>
            RANKED
          </span>
          <span className="text-xs tracking-[0.2em]" style={{ color: 'var(--gold-dim)', fontFamily: 'var(--font-data)' }}>
            119TH CONGRESS
          </span>
        </div>
        <h1 className="font-display text-5xl md:text-6xl tracking-wider">
          THE AUCTION BLOCK
        </h1>
        <p className="mt-3 font-serif italic text-sm" style={{ color: '#6b7280', fontFamily: 'var(--font-serif)' }}>
          Every sitting member of Congress, ranked by total campaign contributions from PACs and individual donors.
        </p>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-6 animate-fade-up" style={{ animationDelay: '100ms' }}>
        <input
          type="text"
          placeholder="SEARCH NAME..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="px-4 py-2.5 rounded-none text-xs tracking-widest focus:outline-none font-display"
          style={{ ...selectStyle, minWidth: '200px' }}
          onFocus={(e) => { e.target.style.borderColor = 'var(--gold)'; }}
          onBlur={(e) => { e.target.style.borderColor = 'var(--ruled)'; }}
        />
        <select value={party} onChange={(e) => setParty(e.target.value)}
          className="px-4 py-2.5 rounded-none text-xs tracking-wider focus:outline-none"
          style={selectStyle}>
          <option value="">ALL PARTIES</option>
          <option value="Republican">REPUBLICAN</option>
          <option value="Democrat">DEMOCRAT</option>
          <option value="Independent">INDEPENDENT</option>
        </select>
        <select value={state} onChange={(e) => setState(e.target.value)}
          className="px-4 py-2.5 rounded-none text-xs tracking-wider focus:outline-none"
          style={selectStyle}>
          <option value="">ALL STATES</option>
          {STATES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <select value={chamber} onChange={(e) => setChamber(e.target.value)}
          className="px-4 py-2.5 rounded-none text-xs tracking-wider focus:outline-none"
          style={selectStyle}>
          <option value="">ALL CHAMBERS</option>
          <option value="house">HOUSE</option>
          <option value="senate">SENATE</option>
        </select>
      </div>

      {/* Count */}
      <div className="mb-4 text-xs tracking-[0.15em] font-data" style={{ color: 'var(--gold-dim)', fontFamily: 'var(--font-data)' }}>
        {loading ? "QUERYING..." : `${total.toLocaleString()} LEGISLATORS`}
      </div>

      {/* Table */}
      <div className="animate-fade-up overflow-hidden" style={{ animationDelay: '200ms', background: 'var(--paper)', border: '1px solid var(--ruled)' }}>
        {/* Header row */}
        <div className="grid grid-cols-[3rem_1fr_4rem_5rem_5rem_7rem] md:grid-cols-[3rem_1fr_5rem_5rem_6rem_8rem] gap-0 text-xs tracking-[0.12em] py-3 px-4"
          style={{ background: 'var(--ink)', color: 'var(--gold-dim)', fontFamily: 'var(--font-data)', borderBottom: '1px solid var(--ruled)' }}>
          <span>#</span>
          <span>NAME</span>
          <span>PARTY</span>
          <span>STATE</span>
          <span className="text-right">SCORE</span>
          <span className="text-right">TOTAL RAISED</span>
        </div>

        {/* Rows */}
        <div className="stagger">
          {legislators.map((leg, i) => {
            const maxContrib = legislators[0]?.total_contributions || 1;
            const barWidth = leg.total_contributions ? (leg.total_contributions / maxContrib) * 100 : 0;

            return (
              <Link
                key={leg.bioguide_id}
                href={`/legislator/${leg.bioguide_id}`}
                className="animate-fade-up grid grid-cols-[3rem_1fr_4rem_5rem_5rem_7rem] md:grid-cols-[3rem_1fr_5rem_5rem_6rem_8rem] gap-0 py-3.5 px-4 items-center transition-all duration-200 relative group"
                style={{
                  borderBottom: '1px solid var(--ruled)',
                }}
                onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(201, 168, 76, 0.03)'; }}
                onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
              >
                {/* Money bar background */}
                <div
                  className="absolute left-0 top-0 bottom-0 transition-all duration-500 opacity-0 group-hover:opacity-100"
                  style={{
                    width: `${barWidth}%`,
                    background: 'linear-gradient(90deg, rgba(201, 168, 76, 0.04) 0%, transparent 100%)',
                  }}
                />

                {/* Rank */}
                <span className="font-data text-xs tabular-nums relative" style={{ color: '#525252', fontFamily: 'var(--font-data)' }}>
                  {String(leg.rank_overall || i + 1).padStart(3, '0')}
                </span>

                {/* Name */}
                <span className="font-medium text-sm relative flex items-center gap-2">
                  {leg.photo_url && (
                    <img
                      src={leg.photo_url}
                      alt=""
                      className="w-7 h-7 rounded-full object-cover hidden md:block"
                      style={{ border: '1px solid var(--ruled)' }}
                      onError={(e) => { (e.target as HTMLImageElement).style.display = 'none'; }}
                    />
                  )}
                  <span className="group-hover:text-gold transition-colors" style={{ color: 'var(--foreground)' }}>
                    {leg.last_name}, {leg.first_name}
                  </span>
                  <span className="text-xs hidden md:inline" style={{ color: '#525252' }}>
                    {leg.chamber === "senate" ? "Sen." : "Rep."}
                  </span>
                </span>

                {/* Party */}
                <span className={`text-xs font-display tracking-wider relative ${partyClass(leg.party)}`}>
                  {leg.party?.[0] || "?"}
                </span>

                {/* State */}
                <span className="text-xs font-data tabular-nums relative" style={{ color: '#6b7280', fontFamily: 'var(--font-data)' }}>
                  {leg.state}{leg.district ? `-${leg.district}` : ""}
                </span>

                {/* Score */}
                <span className={`text-right text-sm font-bold font-data tabular-nums relative ${scoreColor(leg.pay_to_play_score)}`}
                  style={{ fontFamily: 'var(--font-data)' }}>
                  {leg.pay_to_play_score !== null ? `${Math.round(leg.pay_to_play_score)}%` : "--"}
                </span>

                {/* Total */}
                <span className="text-right text-sm font-data tabular-nums relative" style={{ color: 'var(--gold)', fontFamily: 'var(--font-data)' }}>
                  {leg.total_contributions ? formatMoney(leg.total_contributions) : "--"}
                </span>
              </Link>
            );
          })}
        </div>

        {/* Empty state */}
        {!loading && legislators.length === 0 && (
          <div className="px-4 py-16 text-center font-serif italic" style={{ color: '#525252', fontFamily: 'var(--font-serif)' }}>
            No records found matching your filters.
          </div>
        )}
      </div>
    </div>
  );
}

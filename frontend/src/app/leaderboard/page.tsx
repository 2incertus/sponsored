"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { formatMoney, partyColor, scoreColor } from "@/lib/api";
import type { Legislator } from "@/lib/api";
import { ScoreBadge } from "@/components/score-badge";

const STATES = [
  "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
  "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
  "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
  "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
  "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
];

export default function LeaderboardPage() {
  return (
    <Suspense fallback={<div className="max-w-7xl mx-auto px-6 py-12 text-neutral-500">Loading...</div>}>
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
      } catch {
        // API not available yet -- show empty state
      }
      setLoading(false);
    };
    fetchData();
  }, [party, state, chamber, search, apiBase]);

  return (
    <div className="max-w-7xl mx-auto px-6 py-12">
      <div className="mb-8">
        <h1 className="text-4xl font-black">The Auction Block</h1>
        <p className="mt-2 text-neutral-400">
          Every sitting member of Congress ranked by their Pay to Play score.
        </p>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-8">
        <input
          type="text"
          placeholder="Search by name..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="px-4 py-2 bg-neutral-900 border border-neutral-700 rounded-lg text-sm placeholder:text-neutral-600 focus:outline-none focus:border-red-500/50"
        />

        <select
          value={party}
          onChange={(e) => setParty(e.target.value)}
          className="px-4 py-2 bg-neutral-900 border border-neutral-700 rounded-lg text-sm focus:outline-none focus:border-red-500/50"
        >
          <option value="">All Parties</option>
          <option value="Republican">Republican</option>
          <option value="Democrat">Democrat</option>
          <option value="Independent">Independent</option>
        </select>

        <select
          value={state}
          onChange={(e) => setState(e.target.value)}
          className="px-4 py-2 bg-neutral-900 border border-neutral-700 rounded-lg text-sm focus:outline-none focus:border-red-500/50"
        >
          <option value="">All States</option>
          {STATES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>

        <select
          value={chamber}
          onChange={(e) => setChamber(e.target.value)}
          className="px-4 py-2 bg-neutral-900 border border-neutral-700 rounded-lg text-sm focus:outline-none focus:border-red-500/50"
        >
          <option value="">All Chambers</option>
          <option value="house">House</option>
          <option value="senate">Senate</option>
        </select>
      </div>

      {/* Results count */}
      <div className="text-sm text-neutral-500 mb-4">
        {loading ? "Loading..." : `${total} legislators`}
      </div>

      {/* Table */}
      <div className="border border-neutral-800 rounded-xl overflow-hidden">
        <table className="w-full">
          <thead className="bg-neutral-900/50">
            <tr className="text-left text-sm text-neutral-400">
              <th className="px-4 py-3 w-12">#</th>
              <th className="px-4 py-3">Name</th>
              <th className="px-4 py-3 w-16">Party</th>
              <th className="px-4 py-3 w-20">State</th>
              <th className="px-4 py-3 w-24 text-right">Score</th>
              <th className="px-4 py-3 w-32 text-right">Total Raised</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-neutral-800">
            {legislators.map((leg, i) => (
              <tr
                key={leg.bioguide_id}
                className="hover:bg-neutral-900/50 transition-colors"
              >
                <td className="px-4 py-3 text-neutral-500 tabular-nums">
                  {leg.rank_overall || i + 1}
                </td>
                <td className="px-4 py-3">
                  <Link
                    href={`/legislator/${leg.bioguide_id}`}
                    className="font-medium hover:text-red-400 transition-colors"
                  >
                    {leg.first_name} {leg.last_name}
                  </Link>
                  <span className="ml-2 text-xs text-neutral-600">
                    {leg.chamber === "senate" ? "Sen." : "Rep."}
                  </span>
                </td>
                <td className={`px-4 py-3 ${partyColor(leg.party)}`}>
                  {leg.party?.[0] || "?"}
                </td>
                <td className="px-4 py-3 text-neutral-400">
                  {leg.state}
                  {leg.district ? `-${leg.district}` : ""}
                </td>
                <td
                  className={`px-4 py-3 text-right font-bold tabular-nums ${scoreColor(
                    leg.pay_to_play_score
                  )}`}
                >
                  {leg.pay_to_play_score !== null
                    ? `${Math.round(leg.pay_to_play_score)}%`
                    : "--"}
                </td>
                <td className="px-4 py-3 text-right text-neutral-400 tabular-nums">
                  {leg.total_contributions
                    ? formatMoney(leg.total_contributions)
                    : "--"}
                </td>
              </tr>
            ))}
            {!loading && legislators.length === 0 && (
              <tr>
                <td
                  colSpan={6}
                  className="px-4 py-12 text-center text-neutral-500"
                >
                  No data available yet. Run the ETL pipeline to populate.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

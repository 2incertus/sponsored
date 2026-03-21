"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { NascarCard } from "@/components/nascar-card";
import { formatMoney } from "@/lib/api";

interface LegislatorProfile {
  legislator: {
    bioguide_id: string;
    first_name: string;
    last_name: string;
    party: string;
    state: string;
    district: string | null;
    chamber: string;
  };
  scores: {
    weighted_alignment_pct: number;
    total_contributions: number;
  } | null;
  industry_scores: {
    industry_name: string;
    total_contributions: number;
    alignment_pct: number;
  }[];
}

export default function ComparePage() {
  return (
    <Suspense fallback={<div className="max-w-7xl mx-auto px-6 py-12 text-neutral-500">Loading...</div>}>
      <CompareContent />
    </Suspense>
  );
}

function CompareContent() {
  const searchParams = useSearchParams();
  const [leftId, setLeftId] = useState(searchParams.get("left") || "");
  const [rightId, setRightId] = useState(searchParams.get("right") || "");
  const [leftData, setLeftData] = useState<LegislatorProfile | null>(null);
  const [rightData, setRightData] = useState<LegislatorProfile | null>(null);
  const [searchLeft, setSearchLeft] = useState("");
  const [searchRight, setSearchRight] = useState("");
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [activeSearch, setActiveSearch] = useState<"left" | "right" | null>(null);

  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8940";

  // Fetch legislator data
  useEffect(() => {
    if (!leftId) return;
    fetch(`${apiBase}/api/legislators/${leftId}`)
      .then((r) => (r.ok ? r.json() : null))
      .then(setLeftData)
      .catch(() => setLeftData(null));
  }, [leftId, apiBase]);

  useEffect(() => {
    if (!rightId) return;
    fetch(`${apiBase}/api/legislators/${rightId}`)
      .then((r) => (r.ok ? r.json() : null))
      .then(setRightData)
      .catch(() => setRightData(null));
  }, [rightId, apiBase]);

  // Search
  const handleSearch = async (query: string, side: "left" | "right") => {
    if (query.length < 2) {
      setSearchResults([]);
      return;
    }
    setActiveSearch(side);
    try {
      const res = await fetch(
        `${apiBase}/api/legislators?search=${encodeURIComponent(query)}&limit=8`
      );
      if (res.ok) {
        const data = await res.json();
        setSearchResults(data.legislators || []);
      }
    } catch {
      setSearchResults([]);
    }
  };

  const selectLegislator = (bioguideId: string) => {
    if (activeSearch === "left") {
      setLeftId(bioguideId);
      setSearchLeft("");
    } else {
      setRightId(bioguideId);
      setSearchRight("");
    }
    setSearchResults([]);
    setActiveSearch(null);
  };

  const renderSearchInput = (
    side: "left" | "right",
    value: string,
    onChange: (v: string) => void
  ) => (
    <div className="relative">
      <input
        type="text"
        placeholder="Search legislator..."
        value={value}
        onChange={(e) => {
          onChange(e.target.value);
          handleSearch(e.target.value, side);
        }}
        className="w-full bg-neutral-900 border border-neutral-700 rounded-lg px-4 py-2 text-sm focus:outline-none focus:border-red-500/50"
      />
      {activeSearch === side && searchResults.length > 0 && (
        <div className="absolute top-full left-0 right-0 mt-1 bg-neutral-900 border border-neutral-700 rounded-lg overflow-hidden z-20 max-h-64 overflow-y-auto">
          {searchResults.map((leg: any) => (
            <button
              key={leg.bioguide_id}
              onClick={() => selectLegislator(leg.bioguide_id)}
              className="w-full text-left px-4 py-2 hover:bg-neutral-800 text-sm"
            >
              <span className="font-medium">
                {leg.first_name} {leg.last_name}
              </span>{" "}
              <span className="text-neutral-500">
                ({leg.party === "Republican" ? "R" : leg.party === "Democrat" ? "D" : "I"})
                {leg.state}
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );

  // Find shared industries
  const leftIndustries = new Map(
    (leftData?.industry_scores || []).map((i) => [i.industry_name, i])
  );
  const rightIndustries = new Map(
    (rightData?.industry_scores || []).map((i) => [i.industry_name, i])
  );
  const sharedIndustries = [...leftIndustries.keys()].filter((k) =>
    rightIndustries.has(k)
  );

  return (
    <div className="max-w-7xl mx-auto px-6 py-12">
      <h1 className="text-4xl font-black mb-2">Compare</h1>
      <p className="text-neutral-400 mb-8">
        Side-by-side comparison of two legislators&apos; corporate sponsors and Pay to Play scores.
      </p>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        {/* Left */}
        <div>
          {renderSearchInput("left", searchLeft, setSearchLeft)}
          {leftData && (
            <div className="mt-6">
              <NascarCard
                name={`${leftData.legislator.first_name} ${leftData.legislator.last_name}`}
                party={leftData.legislator.party}
                state={leftData.legislator.state}
                district={leftData.legislator.district}
                chamber={leftData.legislator.chamber as "house" | "senate"}
                payToPlayScore={leftData.scores?.weighted_alignment_pct ?? null}
                totalContributions={leftData.scores?.total_contributions ?? 0}
                patches={(leftData.industry_scores || []).slice(0, 12).map((ind) => ({
                  industry: ind.industry_name,
                  amount: ind.total_contributions,
                  alignmentPct: ind.alignment_pct,
                }))}
              />
            </div>
          )}
          {!leftData && leftId && (
            <div className="mt-6 text-neutral-500 text-center py-12">
              Loading...
            </div>
          )}
          {!leftData && !leftId && (
            <div className="mt-6 bg-neutral-900/50 border border-dashed border-neutral-700 rounded-xl p-12 text-center text-neutral-500">
              Search for a legislator
            </div>
          )}
        </div>

        {/* Right */}
        <div>
          {renderSearchInput("right", searchRight, setSearchRight)}
          {rightData && (
            <div className="mt-6">
              <NascarCard
                name={`${rightData.legislator.first_name} ${rightData.legislator.last_name}`}
                party={rightData.legislator.party}
                state={rightData.legislator.state}
                district={rightData.legislator.district}
                chamber={rightData.legislator.chamber as "house" | "senate"}
                payToPlayScore={rightData.scores?.weighted_alignment_pct ?? null}
                totalContributions={rightData.scores?.total_contributions ?? 0}
                patches={(rightData.industry_scores || []).slice(0, 12).map((ind) => ({
                  industry: ind.industry_name,
                  amount: ind.total_contributions,
                  alignmentPct: ind.alignment_pct,
                }))}
              />
            </div>
          )}
          {!rightData && rightId && (
            <div className="mt-6 text-neutral-500 text-center py-12">
              Loading...
            </div>
          )}
          {!rightData && !rightId && (
            <div className="mt-6 bg-neutral-900/50 border border-dashed border-neutral-700 rounded-xl p-12 text-center text-neutral-500">
              Search for a legislator
            </div>
          )}
        </div>
      </div>

      {/* Shared donors breakdown */}
      {leftData && rightData && sharedIndustries.length > 0 && (
        <div className="mt-12">
          <h2 className="text-2xl font-bold mb-4">Shared Industry Donors</h2>
          <p className="text-neutral-400 text-sm mb-6">
            Industries that fund both legislators. Same money, potentially different votes.
          </p>
          <div className="border border-neutral-800 rounded-xl overflow-hidden">
            <table className="w-full">
              <thead className="bg-neutral-900/50">
                <tr className="text-sm text-neutral-400">
                  <th className="px-4 py-3 text-left">Industry</th>
                  <th className="px-4 py-3 text-right">
                    {leftData.legislator.last_name}
                  </th>
                  <th className="px-4 py-3 text-right">
                    {rightData.legislator.last_name}
                  </th>
                  <th className="px-4 py-3 text-right">Difference</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-neutral-800">
                {sharedIndustries
                  .sort((a, b) => {
                    const aTotal =
                      (leftIndustries.get(a)?.total_contributions || 0) +
                      (rightIndustries.get(a)?.total_contributions || 0);
                    const bTotal =
                      (leftIndustries.get(b)?.total_contributions || 0) +
                      (rightIndustries.get(b)?.total_contributions || 0);
                    return bTotal - aTotal;
                  })
                  .map((industry) => {
                    const left = leftIndustries.get(industry)!;
                    const right = rightIndustries.get(industry)!;
                    const diff =
                      left.total_contributions - right.total_contributions;
                    return (
                      <tr key={industry} className="hover:bg-neutral-900/50">
                        <td className="px-4 py-3 font-medium">{industry}</td>
                        <td className="px-4 py-3 text-right tabular-nums">
                          {formatMoney(left.total_contributions)}
                        </td>
                        <td className="px-4 py-3 text-right tabular-nums">
                          {formatMoney(right.total_contributions)}
                        </td>
                        <td
                          className={`px-4 py-3 text-right tabular-nums ${
                            diff > 0 ? "text-red-400" : "text-green-400"
                          }`}
                        >
                          {diff > 0 ? "+" : ""}
                          {formatMoney(Math.abs(diff))}
                        </td>
                      </tr>
                    );
                  })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

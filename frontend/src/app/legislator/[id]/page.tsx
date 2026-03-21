"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  formatMoney,
  partyBg,
  scoreColor,
} from "@/lib/api";
import { ScoreBadge } from "@/components/score-badge";
import { ReceiptCard } from "@/components/receipt-card";
import { NascarSuit } from "@/components/nascar-suit";

interface LegislatorProfile {
  legislator: {
    bioguide_id: string;
    first_name: string;
    last_name: string;
    party: string;
    state: string;
    district: string | null;
    chamber: string;
    in_office: boolean;
    photo_url: string | null;
  };
  scores: {
    weighted_alignment_pct: number;
    overall_alignment_pct: number;
    total_contributions: number;
    rank_overall: number;
    rank_in_party: number;
    rank_in_state: number;
    party_avg_alignment: number;
    cycle: number;
  } | null;
  industry_scores: {
    industry_code: string;
    industry_name: string;
    sector_name: string;
    total_contributions: number;
    relevant_votes: number;
    aligned_votes: number;
    alignment_pct: number;
    confidence: string;
  }[];
  top_contributors: {
    contributor_employer: string;
    total: number;
    contribution_count: number;
  }[];
  recent_votes: {
    position: string;
    date: string;
    question: string;
    result: string;
    bill_id: string;
    title: string;
    policy_area: string;
  }[];
}

export default function LegislatorPage() {
  const params = useParams<{ id: string }>();
  const [data, setData] = useState<LegislatorProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<
    "nascar" | "industries" | "contributors" | "votes" | "receipt"
  >("nascar");

  const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8940";

  useEffect(() => {
    const fetchData = async () => {
      try {
        const res = await fetch(`${apiBase}/api/legislators/${params.id}`);
        if (res.ok) {
          setData(await res.json());
        }
      } catch {
        // API not available
      }
      setLoading(false);
    };
    fetchData();
  }, [params.id, apiBase]);

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto px-6 py-12 text-neutral-500">
        Loading...
      </div>
    );
  }

  if (!data) {
    return (
      <div className="max-w-6xl mx-auto px-6 py-12 text-neutral-500">
        Legislator not found.
      </div>
    );
  }

  const { legislator: leg, scores, industry_scores, top_contributors, recent_votes } = data;

  return (
    <div className="max-w-6xl mx-auto px-6 py-12">
      {/* Header */}
      <div className="flex items-start justify-between mb-8">
        <div>
          <Link
            href="/leaderboard"
            className="text-sm text-neutral-500 hover:text-neutral-300 mb-4 inline-block"
          >
            &larr; Back to Leaderboard
          </Link>
          <h1 className="text-4xl font-black">
            {leg.first_name} {leg.last_name}
          </h1>
          <div className="mt-2 flex items-center gap-3">
            <span
              className={`px-3 py-1 rounded-full text-sm font-medium border ${partyBg(
                leg.party
              )}`}
            >
              {leg.party}
            </span>
            <span className="text-neutral-400">
              {leg.chamber === "senate" ? "Senator" : "Representative"},{" "}
              {leg.state}
              {leg.district ? `-${leg.district}` : ""}
            </span>
            {!leg.in_office && (
              <span className="text-xs text-neutral-600 bg-neutral-800 px-2 py-1 rounded">
                Former Member
              </span>
            )}
          </div>
        </div>

        {scores && (
          <ScoreBadge
            score={scores.weighted_alignment_pct}
            size="lg"
            label="Pay to Play"
          />
        )}
      </div>

      {/* Score Summary */}
      {scores && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
          <div className="bg-neutral-900 rounded-xl p-4 border border-neutral-800">
            <div className="text-xs text-neutral-500 uppercase">
              Overall Score
            </div>
            <div
              className={`text-2xl font-bold ${scoreColor(
                scores.weighted_alignment_pct
              )}`}
            >
              {Math.round(scores.weighted_alignment_pct)}%
            </div>
          </div>
          <div className="bg-neutral-900 rounded-xl p-4 border border-neutral-800">
            <div className="text-xs text-neutral-500 uppercase">
              Total Raised
            </div>
            <div className="text-2xl font-bold">
              {formatMoney(scores.total_contributions)}
            </div>
          </div>
          <div className="bg-neutral-900 rounded-xl p-4 border border-neutral-800">
            <div className="text-xs text-neutral-500 uppercase">
              Rank Overall
            </div>
            <div className="text-2xl font-bold">
              #{scores.rank_overall}
            </div>
          </div>
          <div className="bg-neutral-900 rounded-xl p-4 border border-neutral-800">
            <div className="text-xs text-neutral-500 uppercase">
              Rank in Party
            </div>
            <div className="text-2xl font-bold">
              #{scores.rank_in_party}
            </div>
          </div>
          <div className="bg-neutral-900 rounded-xl p-4 border border-neutral-800">
            <div className="text-xs text-neutral-500 uppercase">
              Party Average
            </div>
            <div className="text-2xl font-bold text-neutral-400">
              {Math.round(scores.party_avg_alignment)}%
            </div>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="border-b border-neutral-800 mb-6">
        <div className="flex gap-6">
          {(
            [
              ["nascar", "Sponsor Card"],
              ["industries", "Industry Breakdown"],
              ["contributors", "Top Contributors"],
              ["votes", "Recent Votes"],
              ["receipt", "The Receipt"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setActiveTab(key)}
              className={`pb-3 text-sm font-medium border-b-2 transition-colors ${
                activeTab === key
                  ? "border-red-500 text-white"
                  : "border-transparent text-neutral-500 hover:text-neutral-300"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Tab Content */}
      {activeTab === "nascar" && (
        <div className="py-8 flex flex-col items-center gap-8">
          <NascarSuit
            name={`${leg.first_name} ${leg.last_name}`}
            party={leg.party}
            state={leg.state}
            district={leg.district}
            chamber={leg.chamber as "house" | "senate"}
            photoUrl={leg.photo_url}
            payToPlayScore={scores?.weighted_alignment_pct ?? null}
            totalContributions={scores?.total_contributions ?? 0}
            patches={industry_scores.length > 0
              ? industry_scores.slice(0, 12).map((ind) => ({
                  industry: ind.industry_name,
                  amount: ind.total_contributions,
                  alignmentPct: ind.alignment_pct,
                }))
              : top_contributors.slice(0, 12).map((c) => ({
                  industry: c.contributor_employer,
                  amount: c.total,
                }))
            }
          />
          <div className="flex gap-3">
            <button
              onClick={() => {
                const url = `${window.location.origin}/legislator/${leg.bioguide_id}`;
                navigator.clipboard.writeText(url);
              }}
              className="px-5 py-2 bg-neutral-800 hover:bg-neutral-700 rounded-lg text-sm font-medium transition-colors"
            >
              Copy Link
            </button>
            <a
              href={`https://twitter.com/intent/tweet?text=${encodeURIComponent(
                `${leg.first_name} ${leg.last_name}'s corporate sponsors -- see who bought your politician`
              )}&url=${encodeURIComponent(
                `${typeof window !== "undefined" ? window.location.origin : ""}/legislator/${leg.bioguide_id}`
              )}`}
              target="_blank"
              rel="noopener noreferrer"
              className="px-5 py-2 bg-neutral-800 hover:bg-neutral-700 rounded-lg text-sm font-medium transition-colors"
            >
              Share on X
            </a>
          </div>
        </div>
      )}

      {activeTab === "industries" && (
        <div className="space-y-3">
          {industry_scores.length === 0 ? (
            <p className="text-neutral-500 py-8 text-center">
              No industry score data available yet.
            </p>
          ) : (
            industry_scores.map((ind) => (
              <div
                key={ind.industry_code}
                className="flex items-center gap-4 bg-neutral-900 rounded-lg p-4 border border-neutral-800"
              >
                <div className="flex-1">
                  <div className="font-medium">{ind.industry_name}</div>
                  <div className="text-xs text-neutral-500">
                    {ind.sector_name}
                  </div>
                </div>
                <div className="text-right text-sm">
                  <div className="text-neutral-300">
                    {formatMoney(ind.total_contributions)}
                  </div>
                  <div className="text-xs text-neutral-500">
                    {ind.relevant_votes} votes ({ind.aligned_votes} aligned)
                  </div>
                </div>
                <div className="w-20 text-right">
                  <div
                    className={`text-lg font-bold ${scoreColor(
                      ind.alignment_pct
                    )}`}
                  >
                    {Math.round(ind.alignment_pct)}%
                  </div>
                  <div className="text-xs text-neutral-600">
                    {ind.confidence}
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {activeTab === "contributors" && (
        <div className="border border-neutral-800 rounded-xl overflow-hidden">
          <table className="w-full">
            <thead className="bg-neutral-900/50">
              <tr className="text-left text-sm text-neutral-400">
                <th className="px-4 py-3">Employer/Organization</th>
                <th className="px-4 py-3 text-right">Total</th>
                <th className="px-4 py-3 text-right"># Contributions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-800">
              {top_contributors.map((c, i) => (
                <tr key={i} className="hover:bg-neutral-900/50">
                  <td className="px-4 py-3 font-medium">
                    {c.contributor_employer}
                  </td>
                  <td className="px-4 py-3 text-right tabular-nums">
                    {formatMoney(c.total)}
                  </td>
                  <td className="px-4 py-3 text-right text-neutral-400 tabular-nums">
                    {c.contribution_count}
                  </td>
                </tr>
              ))}
              {top_contributors.length === 0 && (
                <tr>
                  <td
                    colSpan={3}
                    className="px-4 py-8 text-center text-neutral-500"
                  >
                    No contribution data available yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {activeTab === "votes" && (
        <div className="space-y-2">
          {recent_votes.length === 0 ? (
            <p className="text-neutral-500 py-8 text-center">
              No vote data available yet.
            </p>
          ) : (
            recent_votes.map((v, i) => (
              <div
                key={i}
                className="flex items-center gap-4 bg-neutral-900 rounded-lg p-4 border border-neutral-800"
              >
                <div
                  className={`w-16 text-center font-bold text-sm rounded py-1 ${
                    v.position === "Yea"
                      ? "bg-green-500/20 text-green-400"
                      : v.position === "Nay"
                      ? "bg-red-500/20 text-red-400"
                      : "bg-neutral-800 text-neutral-500"
                  }`}
                >
                  {v.position}
                </div>
                <div className="flex-1">
                  <div className="font-medium text-sm">{v.title || v.bill_id}</div>
                  <div className="text-xs text-neutral-500">
                    {v.question} -- {v.result} -- {v.date}
                  </div>
                </div>
                {v.policy_area && (
                  <div className="text-xs text-neutral-600 bg-neutral-800 px-2 py-1 rounded">
                    {v.policy_area}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {activeTab === "receipt" && (
        <div className="py-8">
          <ReceiptCard
            name={`${leg.first_name} ${leg.last_name}`}
            party={leg.party}
            state={leg.state}
            district={leg.district}
            chamber={leg.chamber}
            lineItems={industry_scores.slice(0, 10).map((ind) => ({
              industry: ind.industry_name,
              amount: ind.total_contributions,
            }))}
            total={industry_scores.reduce(
              (sum, ind) => sum + ind.total_contributions,
              0
            )}
            payToPlayScore={
              scores?.weighted_alignment_pct ?? null
            }
          />
          <div className="text-center mt-6">
            <button className="px-6 py-2 bg-neutral-800 hover:bg-neutral-700 rounded-lg text-sm font-medium transition-colors">
              Share This Receipt
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

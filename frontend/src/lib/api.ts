/**
 * API client for the SPONSORED backend.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8940";

export interface Legislator {
  bioguide_id: string;
  first_name: string;
  last_name: string;
  party: string;
  state: string;
  district: string | null;
  chamber: "house" | "senate";
  in_office: boolean;
  photo_url: string | null;
  pay_to_play_score: number | null;
  total_contributions: number | null;
  rank_overall: number | null;
}

export interface LegislatorDetail extends Legislator {
  opensecrets_id: string | null;
  fec_ids: string[];
  birthday: string | null;
  gender: string | null;
}

export interface IndustryScore {
  industry_code: string;
  industry_name: string;
  sector_name: string;
  total_contributions: number;
  relevant_votes: number;
  aligned_votes: number;
  alignment_pct: number;
  confidence: "low" | "medium" | "high";
}

export interface Contributor {
  contributor_employer: string;
  total: number;
  contribution_count: number;
}

export interface ReceiptData {
  receipt: {
    name: string;
    party: string;
    state: string;
    district: string | null;
    chamber: string;
    line_items: { industry: string; amount: number }[];
    total: number;
    pay_to_play_score: number | null;
  };
}

export interface PricePerVoter {
  industry: string;
  industry_code: string;
  total_contributions: number;
  population: number;
  per_person: number;
}

async function fetchAPI<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    next: { revalidate: 3600 }, // Cache for 1 hour
  });
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

export async function getStats() {
  return fetchAPI<Record<string, number>>("/api/stats");
}

export async function getLegislators(params?: {
  state?: string;
  party?: string;
  chamber?: string;
  search?: string;
  limit?: number;
  offset?: number;
}) {
  const qs = new URLSearchParams();
  if (params?.state) qs.set("state", params.state);
  if (params?.party) qs.set("party", params.party);
  if (params?.chamber) qs.set("chamber", params.chamber);
  if (params?.search) qs.set("search", params.search);
  if (params?.limit) qs.set("limit", String(params.limit));
  if (params?.offset) qs.set("offset", String(params.offset));
  const query = qs.toString();
  return fetchAPI<{
    legislators: Legislator[];
    total: number;
  }>(`/api/legislators${query ? `?${query}` : ""}`);
}

export async function getLegislator(bioguideId: string) {
  return fetchAPI<{
    legislator: LegislatorDetail;
    scores: {
      weighted_alignment_pct: number;
      overall_alignment_pct: number;
      total_contributions: number;
      rank_overall: number;
      rank_in_party: number;
      rank_in_state: number;
      party_avg_alignment: number;
      top_industries: IndustryScore[];
      cycle: number;
    } | null;
    industry_scores: IndustryScore[];
    top_contributors: Contributor[];
    recent_votes: {
      position: string;
      date: string;
      question: string;
      result: string;
      bill_id: string;
      title: string;
      policy_area: string;
    }[];
  }>(`/api/legislators/${bioguideId}`);
}

export async function getLeaderboard(params?: {
  cycle?: number;
  party?: string;
  state?: string;
  chamber?: string;
  sort?: string;
  limit?: number;
  offset?: number;
}) {
  const qs = new URLSearchParams();
  if (params?.party) qs.set("party", params.party);
  if (params?.state) qs.set("state", params.state);
  if (params?.chamber) qs.set("chamber", params.chamber);
  if (params?.sort) qs.set("sort", params.sort);
  if (params?.limit) qs.set("limit", String(params.limit));
  if (params?.offset) qs.set("offset", String(params.offset));
  const query = qs.toString();
  return fetchAPI<{
    leaderboard: Legislator[];
    total: number;
    cycle: number;
  }>(`/api/leaderboard${query ? `?${query}` : ""}`);
}

export async function getReceipt(bioguideId: string) {
  return fetchAPI<ReceiptData>(`/api/receipt/${bioguideId}`);
}

export async function getPricePerVoter(bioguideId: string) {
  return fetchAPI<{
    legislator: {
      name: string;
      party: string;
      state: string;
      district: string | null;
      chamber: string;
    };
    population: number;
    price_per_voter: PricePerVoter[];
  }>(`/api/price-per-voter?bioguide_id=${bioguideId}`);
}

export function formatMoney(amount: number): string {
  if (amount >= 1_000_000) {
    return `$${(amount / 1_000_000).toFixed(1)}M`;
  }
  if (amount >= 1_000) {
    return `$${(amount / 1_000).toFixed(0)}K`;
  }
  return `$${amount.toFixed(0)}`;
}

export function partyColor(party: string): string {
  switch (party) {
    case "Republican":
      return "text-red-500";
    case "Democrat":
      return "text-blue-500";
    case "Independent":
      return "text-purple-500";
    default:
      return "text-neutral-400";
  }
}

export function partyBg(party: string): string {
  switch (party) {
    case "Republican":
      return "bg-red-500/10 border-red-500/30";
    case "Democrat":
      return "bg-blue-500/10 border-blue-500/30";
    case "Independent":
      return "bg-purple-500/10 border-purple-500/30";
    default:
      return "bg-neutral-500/10 border-neutral-500/30";
  }
}

export function scoreColor(score: number | null): string {
  if (score === null) return "text-neutral-500";
  if (score >= 80) return "text-red-400";
  if (score >= 60) return "text-orange-400";
  if (score >= 40) return "text-yellow-400";
  if (score >= 20) return "text-green-400";
  return "text-emerald-400";
}

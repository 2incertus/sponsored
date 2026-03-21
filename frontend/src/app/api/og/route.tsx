import { ImageResponse } from "@vercel/og";
import { NextRequest } from "next/server";

export const runtime = "nodejs";

// Use internal Docker URL for server-side fetches, public URL for edge
const API_BASE = process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8940";

function scoreColorHex(score: number | null): string {
  if (score === null) return "#737373";
  if (score >= 80) return "#f87171";
  if (score >= 60) return "#fb923c";
  if (score >= 40) return "#facc15";
  if (score >= 20) return "#4ade80";
  return "#34d399";
}

function formatMoney(amount: number): string {
  if (amount >= 1_000_000) return `$${(amount / 1_000_000).toFixed(1)}M`;
  if (amount >= 1_000) return `$${(amount / 1_000).toFixed(0)}K`;
  return `$${amount.toFixed(0)}`;
}

const INDUSTRY_COLORS: Record<string, string> = {
  "Energy/Natural Resources": "#c2884a",
  "Finance/Insurance/Real Estate": "#4a90c2",
  "Finance, Insurance & Real Estate": "#4a90c2",
  Health: "#c24a6a",
  "Pharmaceuticals/Health Products": "#c24a6a",
  Defense: "#6b6b6b",
  "Communications/Electronics": "#7b4ac2",
  Labor: "#c24a4a",
  Agribusiness: "#5a9e3d",
  Construction: "#9e7a3d",
  Transportation: "#3d7a9e",
  "Lawyers & Lobbyists": "#9e3d5a",
  "Lawyers/Law Firms": "#9e3d5a",
  "Ideology/Single-Issue": "#4a7a6b",
};

function getColor(industry: string): string {
  for (const [key, color] of Object.entries(INDUSTRY_COLORS)) {
    if (industry.includes(key) || key.includes(industry)) return color;
  }
  let hash = 0;
  for (let i = 0; i < industry.length; i++) {
    hash = industry.charCodeAt(i) + ((hash << 5) - hash);
  }
  return `hsl(${Math.abs(hash) % 360}, 45%, 50%)`;
}

export async function GET(req: NextRequest) {
  const { searchParams } = new URL(req.url);
  const bioguideId = searchParams.get("id");

  if (!bioguideId) {
    // Default SPONSORED card
    return new ImageResponse(
      (
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            width: "1200px",
            height: "630px",
            backgroundColor: "#0a0a0a",
            color: "#ededed",
            fontFamily: "system-ui, sans-serif",
          }}
        >
          <div style={{ fontSize: 72, fontWeight: 900, color: "#ef4444" }}>
            SPONSORED
          </div>
          <div style={{ fontSize: 28, color: "#a3a3a3", marginTop: 16 }}>
            Who Bought Your Politicians?
          </div>
          <div
            style={{
              fontSize: 18,
              color: "#525252",
              marginTop: 32,
              textAlign: "center",
              maxWidth: 600,
            }}
          >
            Campaign finance transparency. NASCAR-style sponsor patches for
            every member of Congress.
          </div>
        </div>
      ),
      { width: 1200, height: 630 }
    );
  }

  // Fetch legislator data
  let legislator: any = null;
  let scores: any = null;
  let industries: any[] = [];

  try {
    const res = await fetch(`${API_BASE}/api/legislators/${bioguideId}`);
    if (res.ok) {
      const data = await res.json();
      legislator = data.legislator;
      scores = data.scores;
      industries = (data.industry_scores || []).slice(0, 8);
    }
  } catch {
    // Fall through to default card
  }

  if (!legislator) {
    return new ImageResponse(
      (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            width: "1200px",
            height: "630px",
            backgroundColor: "#0a0a0a",
            color: "#ef4444",
            fontSize: 48,
            fontWeight: 900,
          }}
        >
          SPONSORED
        </div>
      ),
      { width: 1200, height: 630 }
    );
  }

  const partyLetter =
    legislator.party === "Republican"
      ? "R"
      : legislator.party === "Democrat"
        ? "D"
        : "I";
  const location =
    legislator.chamber === "senate"
      ? legislator.state
      : `${legislator.state}-${legislator.district}`;
  const score = scores?.weighted_alignment_pct ?? null;
  const total = scores?.total_contributions ?? 0;

  return new ImageResponse(
    (
      <div
        style={{
          display: "flex",
          flexDirection: "row",
          width: "1200px",
          height: "630px",
          backgroundColor: "#0a0a0a",
          color: "#ededed",
          fontFamily: "system-ui, sans-serif",
          padding: "40px",
        }}
      >
        {/* Left side - info */}
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            width: "400px",
            paddingRight: "40px",
          }}
        >
          <div style={{ display: "flex", flexDirection: "column" }}>
            <div style={{ fontSize: 20, color: "#ef4444", fontWeight: 900, letterSpacing: 4 }}>
              SPONSORED
            </div>
            <div style={{ fontSize: 40, fontWeight: 800, marginTop: 24, lineHeight: 1.1 }}>
              {legislator.first_name} {legislator.last_name}
            </div>
            <div style={{ fontSize: 22, color: "#a3a3a3", marginTop: 8 }}>
              ({partyLetter}) {location}
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            {score !== null && (
              <div style={{ display: "flex", flexDirection: "column" }}>
                <div style={{ fontSize: 14, color: "#525252", textTransform: "uppercase", letterSpacing: 3 }}>
                  Pay to Play Score
                </div>
                <div style={{ fontSize: 64, fontWeight: 900, color: scoreColorHex(score) }}>
                  {Math.round(score)}%
                </div>
              </div>
            )}
            <div style={{ display: "flex", flexDirection: "column" }}>
              <div style={{ fontSize: 14, color: "#525252", textTransform: "uppercase", letterSpacing: 3 }}>
                Total Raised
              </div>
              <div style={{ fontSize: 32, fontWeight: 700, color: "#d4a843", fontVariantNumeric: "tabular-nums" }}>
                {formatMoney(total)}
              </div>
            </div>
          </div>
        </div>

        {/* Right side - patches grid */}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: "8px",
            width: "720px",
            alignContent: "flex-start",
          }}
        >
          {industries.map((ind: any, i: number) => {
            const maxVal = industries[0]?.total_contributions || 1;
            const ratio = ind.total_contributions / maxVal;
            const w = ratio > 0.6 ? 348 : ratio > 0.3 ? 228 : 168;
            const h = ratio > 0.5 ? 120 : ratio > 0.2 ? 90 : 70;

            return (
              <div
                key={i}
                style={{
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "center",
                  alignItems: "center",
                  width: w,
                  height: h,
                  backgroundColor: getColor(ind.industry_name || ind.sector_name),
                  borderRadius: 8,
                  padding: "8px 12px",
                }}
              >
                <div
                  style={{
                    fontSize: h > 80 ? 14 : 11,
                    fontWeight: 700,
                    color: "white",
                    textAlign: "center",
                    lineHeight: 1.2,
                  }}
                >
                  {(ind.industry_name || ind.sector_name || "").slice(0, 30)}
                </div>
                <div
                  style={{
                    fontSize: h > 80 ? 13 : 10,
                    color: "rgba(255,255,255,0.8)",
                    marginTop: 4,
                    fontVariantNumeric: "tabular-nums",
                  }}
                >
                  {formatMoney(ind.total_contributions)}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    ),
    { width: 1200, height: 630 }
  );
}

"use client";

import { useMemo } from "react";
import { formatMoney } from "@/lib/api";

interface SponsorPatch {
  industry: string;
  amount: number;
  alignmentPct?: number;
}

interface NascarSuitProps {
  name: string;
  party: string;
  state: string;
  district: string | null;
  chamber: "house" | "senate";
  photoUrl?: string | null;
  payToPlayScore: number | null;
  totalContributions: number;
  patches: SponsorPatch[];
}

const INDUSTRY_COLORS: Record<string, string> = {
  "Defense Aerospace": "#5a6670",
  "Defense Electronics": "#4a5660",
  "Misc Defense": "#6a7680",
  "Oil & Gas": "#8b6914",
  "Electric Utilities": "#9a7a24",
  "Coal Mining": "#5a4a2a",
  "Securities & Investment": "#2a5a8a",
  "Commercial Banks": "#1a4a7a",
  "Insurance": "#3a5a7a",
  "Real Estate": "#2a6a6a",
  "Pharmaceuticals/Health Products": "#8a2a4a",
  "Health Professionals": "#7a3a5a",
  "Hospitals/Nursing Homes": "#6a2a4a",
  "Computer Software": "#4a2a8a",
  "Internet": "#5a3a9a",
  "Telecom Services & Equipment": "#3a4a7a",
  "TV/Movies/Music": "#7a4a2a",
  "Lawyers/Law Firms": "#6a3a3a",
  "Lobbyists": "#5a3a3a",
  "Public Sector Unions": "#8a3a3a",
  "Building Trade Unions": "#7a4a3a",
  "Crop Production & Basic Processing": "#3a6a2a",
  "Food Processing & Sales": "#4a7a3a",
  "General Contractors": "#7a6a3a",
  "Home Builders": "#8a7a4a",
  "Air Transport": "#3a5a6a",
  "Automotive": "#5a5a5a",
  "Retail Sales": "#6a5a3a",
  "Education": "#3a5a5a",
  "Civil Servants/Public Officials": "#4a5a5a",
  "Retired": "#5a5a5a",
};

function getColor(industry: string): string {
  if (INDUSTRY_COLORS[industry]) return INDUSTRY_COLORS[industry];
  let hash = 0;
  for (let i = 0; i < industry.length; i++) {
    hash = industry.charCodeAt(i) + ((hash << 5) - hash);
  }
  const h = Math.abs(hash) % 360;
  return `hsl(${h}, 35%, 40%)`;
}

function scoreColorHex(score: number | null): string {
  if (score === null) return "#737373";
  if (score >= 80) return "#ef4444";
  if (score >= 60) return "#f97316";
  if (score >= 40) return "#eab308";
  if (score >= 20) return "#22c55e";
  return "#10b981";
}

// Patch positions on the suit -- each zone has x, y, maxWidth, maxHeight
// Arranged like actual NASCAR suit patches
const PATCH_ZONES = [
  // Chest center (biggest sponsor) -- the main patch
  { x: 105, y: 100, maxW: 130, maxH: 55, tier: 1 },
  // Chest left
  { x: 40, y: 100, maxW: 60, maxH: 45, tier: 2 },
  // Chest right
  { x: 240, y: 100, maxW: 60, maxH: 45, tier: 2 },
  // Belly center
  { x: 115, y: 170, maxW: 110, maxH: 45, tier: 2 },
  // Left arm
  { x: 15, y: 160, maxW: 50, maxH: 40, tier: 3 },
  // Right arm
  { x: 275, y: 160, maxW: 50, maxH: 40, tier: 3 },
  // Lower left
  { x: 70, y: 230, maxW: 80, maxH: 35, tier: 3 },
  // Lower right
  { x: 190, y: 230, maxW: 80, maxH: 35, tier: 3 },
  // Lower center
  { x: 120, y: 280, maxW: 100, maxH: 30, tier: 3 },
  // Small patches
  { x: 50, y: 60, maxW: 55, maxH: 28, tier: 4 },
  { x: 235, y: 60, maxW: 55, maxH: 28, tier: 4 },
  { x: 80, y: 320, maxW: 70, maxH: 25, tier: 4 },
];

export function NascarSuit({
  name,
  party,
  state,
  district,
  chamber,
  photoUrl,
  payToPlayScore,
  totalContributions,
  patches,
}: NascarSuitProps) {
  const partyLetter = party === "Republican" ? "R" : party === "Democrat" ? "D" : "I";
  const location = chamber === "senate" ? state : `${state}-${district}`;

  const sortedPatches = useMemo(
    () => [...patches].sort((a, b) => b.amount - a.amount).slice(0, PATCH_ZONES.length),
    [patches]
  );

  const maxAmount = sortedPatches[0]?.amount || 1;

  return (
    <div className="relative mx-auto" style={{ maxWidth: 380 }}>
      {/* Name plate */}
      <div className="text-center mb-4">
        <div className="font-display text-2xl sm:text-3xl tracking-wider" style={{ color: "var(--foreground)" }}>
          {name.toUpperCase()}
        </div>
        <div className="text-xs tracking-[0.2em] mt-1" style={{ color: "var(--gold-dim)", fontFamily: "var(--font-data)" }}>
          ({partyLetter}) {location} &middot; {chamber === "senate" ? "SENATOR" : "REPRESENTATIVE"}
        </div>
      </div>

      {/* The suit */}
      <div className="relative" style={{ width: 340, height: 400, margin: "0 auto" }}>
        <svg viewBox="0 0 340 400" width="340" height="400" className="w-full h-auto">
          {/* Suit silhouette */}
          <defs>
            <linearGradient id="suitGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#1a1c22" />
              <stop offset="100%" stopColor="#12141a" />
            </linearGradient>
            <clipPath id="suitClip">
              <path d="
                M 170 10
                C 140 10, 120 30, 115 50
                L 70 50
                C 40 50, 10 70, 5 100
                L 0 200
                C 0 210, 5 215, 15 215
                L 45 200
                L 50 350
                C 50 370, 60 390, 80 390
                L 260 390
                C 280 390, 290 370, 290 350
                L 295 200
                L 325 215
                C 335 215, 340 210, 340 200
                L 335 100
                C 330 70, 300 50, 270 50
                L 225 50
                C 220 30, 200 10, 170 10
                Z
              " />
            </clipPath>
          </defs>

          {/* Suit body */}
          <path
            d="
              M 170 10
              C 140 10, 120 30, 115 50
              L 70 50
              C 40 50, 10 70, 5 100
              L 0 200
              C 0 210, 5 215, 15 215
              L 45 200
              L 50 350
              C 50 370, 60 390, 80 390
              L 260 390
              C 280 390, 290 370, 290 350
              L 295 200
              L 325 215
              C 335 215, 340 210, 340 200
              L 335 100
              C 330 70, 300 50, 270 50
              L 225 50
              C 220 30, 200 10, 170 10
              Z
            "
            fill="url(#suitGrad)"
            stroke="#2a2c32"
            strokeWidth="1.5"
          />

          {/* Collar / neckline */}
          <path
            d="M 135 50 C 140 25, 150 15, 170 10 C 190 15, 200 25, 205 50"
            fill="none"
            stroke="#2a2c32"
            strokeWidth="1.5"
          />

          {/* Center zipper line */}
          <line x1="170" y1="50" x2="170" y2="390" stroke="#252730" strokeWidth="1" strokeDasharray="4,4" />

          {/* Photo circle at top */}
          {photoUrl && (
            <>
              <defs>
                <clipPath id="photoClip">
                  <circle cx="170" cy="10" r="25" />
                </clipPath>
              </defs>
              <image
                href={photoUrl}
                x="145" y="-15" width="50" height="60"
                clipPath="url(#photoClip)"
                style={{ objectFit: "cover" }}
              />
              <circle cx="170" cy="10" r="25" fill="none" stroke="#2a2c32" strokeWidth="1.5" />
            </>
          )}

          {/* Sponsor patches */}
          {sortedPatches.map((patch, i) => {
            const zone = PATCH_ZONES[i];
            if (!zone) return null;

            // Scale patch size by relative amount
            const ratio = patch.amount / maxAmount;
            const scale = 0.5 + ratio * 0.5; // 50% to 100% of zone size
            const w = zone.maxW * scale;
            const h = zone.maxH * scale;
            const x = zone.x + (zone.maxW - w) / 2;
            const y = zone.y + (zone.maxH - h) / 2;
            const color = getColor(patch.industry);
            const fontSize = w > 80 ? 9 : w > 50 ? 7.5 : 6;
            const amountSize = w > 80 ? 8 : w > 50 ? 7 : 5.5;

            // Truncate name to fit
            const maxChars = Math.floor(w / (fontSize * 0.55));
            const displayName = patch.industry.length > maxChars
              ? patch.industry.slice(0, maxChars - 1) + "\u2026"
              : patch.industry;

            return (
              <g key={i}>
                {/* Patch background */}
                <rect
                  x={x} y={y} width={w} height={h}
                  rx={3}
                  fill={color}
                  opacity={0.9}
                  stroke="rgba(255,255,255,0.12)"
                  strokeWidth={0.5}
                />
                {/* Stitching effect */}
                <rect
                  x={x + 2} y={y + 2} width={w - 4} height={h - 4}
                  rx={2}
                  fill="none"
                  stroke="rgba(255,255,255,0.08)"
                  strokeWidth={0.5}
                  strokeDasharray="3,2"
                />
                {/* Industry name */}
                <text
                  x={x + w / 2} y={y + h / 2 - (h > 35 ? 4 : 2)}
                  textAnchor="middle"
                  dominantBaseline="middle"
                  fill="white"
                  fontSize={fontSize}
                  fontWeight="700"
                  fontFamily="var(--font-display)"
                  letterSpacing="0.05em"
                >
                  {displayName.toUpperCase()}
                </text>
                {/* Amount */}
                {h > 25 && (
                  <text
                    x={x + w / 2} y={y + h / 2 + (h > 35 ? 8 : 6)}
                    textAnchor="middle"
                    dominantBaseline="middle"
                    fill="rgba(255,255,255,0.7)"
                    fontSize={amountSize}
                    fontFamily="var(--font-data)"
                  >
                    {formatMoney(patch.amount)}
                  </text>
                )}
              </g>
            );
          })}

          {/* Score badge on collar */}
          {payToPlayScore !== null && payToPlayScore > 0 && (
            <g>
              <circle cx="170" cy="50" r="18" fill={scoreColorHex(payToPlayScore)} opacity={0.15} />
              <circle cx="170" cy="50" r="18" fill="none" stroke={scoreColorHex(payToPlayScore)} strokeWidth="1.5" />
              <text
                x="170" y="51"
                textAnchor="middle"
                dominantBaseline="middle"
                fill={scoreColorHex(payToPlayScore)}
                fontSize="11"
                fontWeight="800"
                fontFamily="var(--font-data)"
              >
                {Math.round(payToPlayScore)}%
              </text>
            </g>
          )}
        </svg>
      </div>

      {/* Total raised */}
      <div className="text-center mt-4">
        <div className="text-xs tracking-[0.2em] uppercase" style={{ color: "var(--gold-dim)", fontFamily: "var(--font-data)" }}>
          TOTAL INDUSTRY FUNDING
        </div>
        <div className="font-display text-2xl mt-1" style={{ color: "var(--gold)" }}>
          {formatMoney(totalContributions)}
        </div>
      </div>
    </div>
  );
}

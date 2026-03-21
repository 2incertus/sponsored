"use client";

import { useMemo, useState } from "react";
import { formatMoney } from "@/lib/api";
import { getLogoUrl } from "@/lib/logos";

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

function scoreColorHex(score: number | null): string {
  if (score === null) return "#737373";
  if (score >= 80) return "#ef4444";
  if (score >= 60) return "#f97316";
  if (score >= 40) return "#eab308";
  if (score >= 20) return "#22c55e";
  return "#10b981";
}

// Patch placement zones on the politician's body
// Coordinates are percentages of the container
const PATCH_POSITIONS = [
  // Big chest patch (top sponsor)
  { top: "38%", left: "20%", width: "60%", height: "auto", tier: 1 },
  // Upper left
  { top: "28%", left: "5%", width: "35%", height: "auto", tier: 2 },
  // Upper right
  { top: "28%", left: "60%", width: "35%", height: "auto", tier: 2 },
  // Mid left
  { top: "52%", left: "5%", width: "40%", height: "auto", tier: 2 },
  // Mid right
  { top: "52%", left: "55%", width: "40%", height: "auto", tier: 2 },
  // Lower center
  { top: "66%", left: "15%", width: "70%", height: "auto", tier: 3 },
  // Lower left
  { top: "78%", left: "5%", width: "42%", height: "auto", tier: 3 },
  // Lower right
  { top: "78%", left: "53%", width: "42%", height: "auto", tier: 3 },
  // Small top left
  { top: "18%", left: "8%", width: "28%", height: "auto", tier: 4 },
  // Small top right
  { top: "18%", left: "64%", width: "28%", height: "auto", tier: 4 },
  // Bottom
  { top: "90%", left: "25%", width: "50%", height: "auto", tier: 4 },
];

function Patch({
  sponsor,
  position,
  maxAmount,
}: {
  sponsor: SponsorPatch;
  position: (typeof PATCH_POSITIONS)[0];
  maxAmount: number;
}) {
  const [logoError, setLogoError] = useState(false);
  const logoUrl = useMemo(() => getLogoUrl(sponsor.industry), [sponsor.industry]);
  const ratio = sponsor.amount / maxAmount;

  // Scale patch opacity and size by relative contribution amount
  const opacity = 0.75 + ratio * 0.2;
  const padding = position.tier === 1 ? "8px 12px" : position.tier <= 2 ? "6px 10px" : "4px 8px";
  const fontSize = position.tier === 1 ? 11 : position.tier <= 2 ? 9 : 7;
  const amountSize = position.tier === 1 ? 10 : position.tier <= 2 ? 8 : 6.5;
  const logoSize = position.tier === 1 ? 28 : position.tier <= 2 ? 22 : 16;

  return (
    <div
      className="absolute flex items-center gap-1.5 transition-all duration-300 hover:scale-105 hover:z-10"
      style={{
        top: position.top,
        left: position.left,
        width: position.width,
        padding,
        background: "rgba(10, 10, 14, 0.85)",
        border: "1px solid rgba(255,255,255,0.15)",
        borderRadius: 4,
        opacity,
        backdropFilter: "blur(4px)",
        cursor: "pointer",
        boxShadow: "0 2px 8px rgba(0,0,0,0.4)",
      }}
    >
      {/* Logo or initial */}
      {logoUrl && !logoError ? (
        <img
          src={logoUrl}
          alt=""
          width={logoSize}
          height={logoSize}
          className="shrink-0 rounded-sm"
          style={{ objectFit: "contain", background: "white", padding: 2 }}
          onError={() => setLogoError(true)}
        />
      ) : (
        <div
          className="shrink-0 rounded-sm flex items-center justify-center font-bold"
          style={{
            width: logoSize,
            height: logoSize,
            background: "rgba(201, 168, 76, 0.2)",
            color: "var(--gold)",
            fontSize: logoSize * 0.45,
            fontFamily: "var(--font-display)",
          }}
        >
          {sponsor.industry.charAt(0)}
        </div>
      )}

      {/* Name + amount */}
      <div className="min-w-0 flex-1">
        <div
          className="truncate font-bold uppercase"
          style={{
            fontSize,
            color: "white",
            fontFamily: "var(--font-display)",
            letterSpacing: "0.04em",
            lineHeight: 1.2,
          }}
        >
          {sponsor.industry}
        </div>
        <div
          style={{
            fontSize: amountSize,
            color: "var(--gold)",
            fontFamily: "var(--font-data)",
            lineHeight: 1.2,
          }}
        >
          {formatMoney(sponsor.amount)}
        </div>
      </div>
    </div>
  );
}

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
    () => [...patches].sort((a, b) => b.amount - a.amount).slice(0, PATCH_POSITIONS.length),
    [patches]
  );

  const maxAmount = sortedPatches[0]?.amount || 1;
  const scoreColor = scoreColorHex(payToPlayScore);

  return (
    <div className="mx-auto" style={{ maxWidth: 420 }}>
      {/* Name + score header */}
      <div className="flex items-start justify-between mb-3">
        <div>
          <div
            className="font-display text-xl sm:text-2xl tracking-wider"
            style={{ color: "var(--foreground)" }}
          >
            {name.toUpperCase()}
          </div>
          <div
            className="text-[10px] tracking-[0.2em] mt-0.5"
            style={{ color: "var(--gold-dim)", fontFamily: "var(--font-data)" }}
          >
            ({partyLetter}) {location}
          </div>
        </div>
        {payToPlayScore !== null && payToPlayScore > 0 && (
          <div className="text-right">
            <div
              className="font-display text-3xl"
              style={{ color: scoreColor }}
            >
              {Math.round(payToPlayScore)}%
            </div>
            <div
              className="text-[9px] tracking-[0.15em] uppercase"
              style={{ color: scoreColor, fontFamily: "var(--font-data)", opacity: 0.7 }}
            >
              CAPTURE
            </div>
          </div>
        )}
      </div>

      {/* The politician photo with sponsor patches layered on */}
      <div
        className="relative overflow-hidden"
        style={{
          borderRadius: 6,
          border: `2px solid ${scoreColor}22`,
          background: "var(--ink)",
        }}
      >
        {/* Politician photo */}
        {photoUrl ? (
          <img
            src={photoUrl}
            alt={name}
            className="w-full"
            style={{
              aspectRatio: "3/4",
              objectFit: "cover",
              objectPosition: "top center",
              filter: "brightness(0.6) contrast(1.1)",
            }}
            onError={(e) => {
              (e.target as HTMLImageElement).style.display = "none";
            }}
          />
        ) : (
          <div
            className="w-full flex items-center justify-center font-display text-6xl"
            style={{
              aspectRatio: "3/4",
              background: "linear-gradient(180deg, var(--ink) 0%, var(--paper) 100%)",
              color: "var(--ruled)",
            }}
          >
            {name.charAt(0)}
          </div>
        )}

        {/* Dark gradient overlay so patches are readable */}
        <div
          className="absolute inset-0"
          style={{
            background:
              "linear-gradient(180deg, rgba(7,8,10,0.3) 0%, rgba(7,8,10,0.15) 20%, rgba(7,8,10,0.4) 50%, rgba(7,8,10,0.7) 100%)",
          }}
        />

        {/* Scan lines for that raw/gritty feel */}
        <div
          className="absolute inset-0 pointer-events-none"
          style={{
            background:
              "repeating-linear-gradient(0deg, transparent, transparent 3px, rgba(255,255,255,0.015) 3px, rgba(255,255,255,0.015) 4px)",
          }}
        />

        {/* Sponsor patches layered on the photo */}
        {sortedPatches.map((patch, i) => {
          const pos = PATCH_POSITIONS[i];
          if (!pos) return null;
          return (
            <Patch
              key={i}
              sponsor={patch}
              position={pos}
              maxAmount={maxAmount}
            />
          );
        })}

        {/* "SPONSORED" watermark */}
        <div
          className="absolute bottom-2 right-3 font-display text-xs tracking-[0.3em]"
          style={{ color: "rgba(201, 168, 76, 0.25)" }}
        >
          SPONSORED
        </div>
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between mt-3">
        <div>
          <div
            className="text-[9px] tracking-[0.2em] uppercase"
            style={{ color: "var(--gold-dim)", fontFamily: "var(--font-data)" }}
          >
            TOTAL INDUSTRY FUNDING
          </div>
          <div className="font-display text-lg" style={{ color: "var(--gold)" }}>
            {formatMoney(totalContributions)}
          </div>
        </div>
        <div
          className="text-[8px] tracking-[0.15em] uppercase text-right"
          style={{ color: "#525252", fontFamily: "var(--font-data)" }}
        >
          SOURCE: FEC / OPENSECRETS
          <br />
          SPONSORED.LIBRARY.ICU
        </div>
      </div>
    </div>
  );
}

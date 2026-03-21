"use client";

import { useEffect, useRef, useState } from "react";
import * as d3 from "d3";
import { formatMoney, scoreColor } from "@/lib/api";

// Industry -> color mapping (muted, professional palette)
const INDUSTRY_COLORS: Record<string, string> = {
  // Energy & Natural Resources
  "Energy/Natural Resources": "#c2884a",
  "Oil & Gas": "#c2884a",
  "Mining": "#a67c52",
  "Electric Utilities": "#d4a843",
  // Finance
  "Finance/Insurance/Real Estate": "#4a90c2",
  "Finance, Insurance & Real Estate": "#4a90c2",
  "Securities & Investment": "#5b9bd5",
  "Real Estate": "#4a7fb5",
  "Insurance": "#3d7fad",
  "Commercial Banks": "#2e6d9e",
  // Health
  "Health": "#c24a6a",
  "Pharmaceuticals/Health Products": "#c24a6a",
  "Health Professionals": "#d45b7b",
  "Hospitals/Nursing Homes": "#b34060",
  // Defense
  "Defense": "#6b6b6b",
  "Defense Aerospace": "#7a7a7a",
  "Defense Electronics": "#5c5c5c",
  // Tech
  "Communications/Electronics": "#7b4ac2",
  "Electronics Mfg & Equip": "#8b5cd4",
  "Computer Equipment & Services": "#6b3db5",
  "Telecom Services": "#9b6de0",
  // Labor
  "Labor": "#c24a4a",
  "Public Sector Unions": "#d45b5b",
  "Building Trade Unions": "#b34040",
  // Agribusiness
  "Agribusiness": "#5a9e3d",
  "Crop Production & Basic Processing": "#4a8e2d",
  "Food Processing & Sales": "#6aae4d",
  // Construction
  "Construction": "#9e7a3d",
  "General Contractors": "#8e6a2d",
  // Transportation
  "Transportation": "#3d7a9e",
  "Air Transport": "#2d6a8e",
  // Lawyers
  "Lawyers & Lobbyists": "#9e3d5a",
  "Lawyers/Law Firms": "#9e3d5a",
  // Misc
  "Misc Business": "#7a7a4a",
  "Ideology/Single-Issue": "#4a7a6b",
  "Other": "#6b6b6b",
};

function getIndustryColor(industry: string): string {
  // Try exact match first, then partial
  if (INDUSTRY_COLORS[industry]) return INDUSTRY_COLORS[industry];
  for (const [key, color] of Object.entries(INDUSTRY_COLORS)) {
    if (industry.toLowerCase().includes(key.toLowerCase()) ||
        key.toLowerCase().includes(industry.toLowerCase())) {
      return color;
    }
  }
  // Hash-based fallback
  let hash = 0;
  for (let i = 0; i < industry.length; i++) {
    hash = industry.charCodeAt(i) + ((hash << 5) - hash);
  }
  const hue = Math.abs(hash) % 360;
  return `hsl(${hue}, 45%, 55%)`;
}

interface IndustryPatch {
  industry: string;
  amount: number;
  alignmentPct?: number;
}

interface NascarCardProps {
  name: string;
  party: string;
  state: string;
  district: string | null;
  chamber: "house" | "senate";
  photoUrl?: string | null;
  payToPlayScore: number | null;
  totalContributions: number;
  patches: IndustryPatch[];
  onPatchClick?: (patch: IndustryPatch) => void;
}

export function NascarCard({
  name,
  party,
  state,
  district,
  chamber,
  payToPlayScore,
  totalContributions,
  patches,
  onPatchClick,
}: NascarCardProps) {
  const svgRef = useRef<SVGSVGElement>(null);
  const [hoveredPatch, setHoveredPatch] = useState<IndustryPatch | null>(null);
  const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 });

  const partyLetter = party === "Republican" ? "R" : party === "Democrat" ? "D" : "I";
  const location = chamber === "senate" ? state : `${state}-${district}`;

  // Sort patches by amount descending
  const sortedPatches = [...patches].sort((a, b) => b.amount - a.amount);
  const maxAmount = sortedPatches[0]?.amount || 1;

  useEffect(() => {
    if (!svgRef.current || sortedPatches.length === 0) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const width = 340;
    const height = 400;

    svg.attr("viewBox", `0 0 ${width} ${height}`);

    // Define the body silhouette region (torso area for patches)
    // Patches are arranged in a grid-like layout on the "jersey"
    const patchArea = {
      x: 40,
      y: 20,
      width: 260,
      height: 360,
    };

    // Use treemap layout for proportional sizing
    const root = d3
      .hierarchy({ children: sortedPatches.map((p) => ({ ...p, value: p.amount })) })
      .sum((d: any) => d.value || 0)
      .sort((a: any, b: any) => (b.value || 0) - (a.value || 0));

    d3.treemap<any>()
      .size([patchArea.width, patchArea.height])
      .paddingInner(3)
      .paddingOuter(4)
      .round(true)(root);

    // Draw patches
    const leaves = root.leaves();

    const patchGroups = svg
      .selectAll("g.patch")
      .data(leaves)
      .join("g")
      .attr("class", "patch")
      .attr("transform", (d: any) => `translate(${patchArea.x + d.x0}, ${patchArea.y + d.y0})`)
      .style("cursor", "pointer");

    // Patch background
    patchGroups
      .append("rect")
      .attr("width", (d: any) => Math.max(0, d.x1 - d.x0))
      .attr("height", (d: any) => Math.max(0, d.y1 - d.y0))
      .attr("rx", 4)
      .attr("fill", (d: any) => getIndustryColor(d.data.industry))
      .attr("opacity", 0.85)
      .attr("stroke", "rgba(255,255,255,0.15)")
      .attr("stroke-width", 1);

    // Patch label (industry name)
    patchGroups
      .append("text")
      .attr("x", (d: any) => (d.x1 - d.x0) / 2)
      .attr("y", (d: any) => (d.y1 - d.y0) / 2 - 6)
      .attr("text-anchor", "middle")
      .attr("dominant-baseline", "middle")
      .attr("fill", "white")
      .attr("font-size", (d: any) => {
        const area = (d.x1 - d.x0) * (d.y1 - d.y0);
        if (area > 8000) return "11px";
        if (area > 4000) return "9px";
        if (area > 2000) return "8px";
        return "7px";
      })
      .attr("font-weight", "600")
      .text((d: any) => {
        const w = d.x1 - d.x0;
        const h = d.y1 - d.y0;
        if (w < 40 || h < 25) return "";
        const name = d.data.industry;
        const maxChars = Math.floor(w / 6);
        return name.length > maxChars ? name.slice(0, maxChars - 1) + "\u2026" : name;
      });

    // Patch amount
    patchGroups
      .append("text")
      .attr("x", (d: any) => (d.x1 - d.x0) / 2)
      .attr("y", (d: any) => (d.y1 - d.y0) / 2 + 8)
      .attr("text-anchor", "middle")
      .attr("dominant-baseline", "middle")
      .attr("fill", "rgba(255,255,255,0.8)")
      .attr("font-size", (d: any) => {
        const area = (d.x1 - d.x0) * (d.y1 - d.y0);
        if (area > 8000) return "10px";
        if (area > 4000) return "9px";
        return "7px";
      })
      .attr("font-family", "var(--font-geist-mono), monospace")
      .text((d: any) => {
        const w = d.x1 - d.x0;
        const h = d.y1 - d.y0;
        if (w < 40 || h < 30) return "";
        return formatMoney(d.data.amount);
      });

    // Hover interactions
    patchGroups
      .on("mouseenter", function (event: MouseEvent, d: any) {
        d3.select(this).select("rect").attr("opacity", 1).attr("stroke", "#fff").attr("stroke-width", 2);
        setHoveredPatch(d.data);
        const rect = svgRef.current!.getBoundingClientRect();
        setTooltipPos({
          x: event.clientX - rect.left,
          y: event.clientY - rect.top - 10,
        });
      })
      .on("mousemove", function (event: MouseEvent) {
        const rect = svgRef.current!.getBoundingClientRect();
        setTooltipPos({
          x: event.clientX - rect.left,
          y: event.clientY - rect.top - 10,
        });
      })
      .on("mouseleave", function () {
        d3.select(this).select("rect").attr("opacity", 0.85).attr("stroke", "rgba(255,255,255,0.15)").attr("stroke-width", 1);
        setHoveredPatch(null);
      })
      .on("click", function (_event: MouseEvent, d: any) {
        onPatchClick?.(d.data);
      });

  }, [sortedPatches, onPatchClick]);

  // Get score color class and extract actual color for the border
  const scoreColorClass = scoreColor(payToPlayScore);
  const borderColorMap: Record<string, string> = {
    "text-red-400": "border-red-400",
    "text-orange-400": "border-orange-400",
    "text-yellow-400": "border-yellow-400",
    "text-green-400": "border-green-400",
    "text-emerald-400": "border-emerald-400",
    "text-neutral-500": "border-neutral-500",
  };
  const borderColor = borderColorMap[scoreColorClass] || "border-neutral-500";

  return (
    <div className={`relative bg-neutral-950 border ${borderColor} rounded-xl overflow-hidden max-w-sm mx-auto`}>
      {/* Header */}
      <div className="px-4 pt-4 pb-2 flex items-start justify-between">
        <div>
          <h3 className="text-lg font-bold text-neutral-100">{name}</h3>
          <p className="text-sm text-neutral-400">
            ({partyLetter}) {location}
          </p>
        </div>
        {payToPlayScore !== null && (
          <div className="text-right">
            <div className={`text-2xl font-bold font-mono ${scoreColorClass}`}>
              {Math.round(payToPlayScore)}%
            </div>
            <div className="text-[10px] text-neutral-500 uppercase tracking-wider">
              Pay to Play
            </div>
          </div>
        )}
      </div>

      {/* Patches SVG */}
      <div className="relative px-2 pb-1">
        <svg
          ref={svgRef}
          className="w-full"
          style={{ aspectRatio: "340/400" }}
        />

        {/* Tooltip */}
        {hoveredPatch && (
          <div
            className="absolute pointer-events-none z-10 bg-neutral-900/95 border border-neutral-600 rounded-lg px-3 py-2 text-sm shadow-xl backdrop-blur-sm"
            style={{
              left: tooltipPos.x,
              top: tooltipPos.y,
              transform: "translate(-50%, -100%)",
            }}
          >
            <div className="font-bold text-neutral-100">{hoveredPatch.industry}</div>
            <div className="text-neutral-300 font-mono tabular-nums">
              {formatMoney(hoveredPatch.amount)}
            </div>
            {hoveredPatch.alignmentPct !== undefined && (
              <div className="text-neutral-400 text-xs mt-1">
                Vote alignment: {Math.round(hoveredPatch.alignmentPct)}%
              </div>
            )}
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="px-4 py-3 border-t border-neutral-800 flex items-center justify-between">
        <div className="text-xs text-neutral-500">
          Total: <span className="text-neutral-300 font-mono">{formatMoney(totalContributions)}</span>
        </div>
        <div className="text-[10px] text-neutral-600 uppercase tracking-wider">
          SPONSORED
        </div>
      </div>
    </div>
  );
}

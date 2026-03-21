"use client";

import { useEffect, useRef } from "react";
import * as d3 from "d3";
import { sankey, sankeyLinkHorizontal, SankeyNode, SankeyLink } from "d3-sankey";
import { formatMoney } from "@/lib/api";

interface FlowNode {
  name: string;
  category: "industry" | "pac" | "politician" | "vote";
}

interface FlowLink {
  source: string;
  target: string;
  value: number;
}

interface MoneyFlowProps {
  nodes: FlowNode[];
  links: FlowLink[];
  width?: number;
  height?: number;
}

const CATEGORY_COLORS: Record<string, string> = {
  industry: "#d4a843",
  pac: "#7b4ac2",
  politician: "#4a90c2",
  vote: "#c24a6a",
};

export function MoneyFlow({
  nodes,
  links,
  width = 700,
  height = 400,
}: MoneyFlowProps) {
  const svgRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    if (!svgRef.current || nodes.length === 0 || links.length === 0) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const margin = { top: 10, right: 10, bottom: 10, left: 10 };
    const innerWidth = width - margin.left - margin.right;
    const innerHeight = height - margin.top - margin.bottom;

    svg.attr("viewBox", `0 0 ${width} ${height}`);

    const g = svg
      .append("g")
      .attr("transform", `translate(${margin.left},${margin.top})`);

    // Build node index
    const nodeIndex = new Map(nodes.map((n, i) => [n.name, i]));

    // Build sankey data
    const sankeyData = {
      nodes: nodes.map((n) => ({ ...n })),
      links: links
        .filter((l) => nodeIndex.has(l.source) && nodeIndex.has(l.target))
        .map((l) => ({
          source: nodeIndex.get(l.source)!,
          target: nodeIndex.get(l.target)!,
          value: l.value,
        })),
    };

    if (sankeyData.links.length === 0) return;

    const sankeyGenerator = sankey<FlowNode, any>()
      .nodeWidth(20)
      .nodePadding(12)
      .extent([
        [0, 0],
        [innerWidth, innerHeight],
      ]);

    const { nodes: layoutNodes, links: layoutLinks } = sankeyGenerator(sankeyData as any);

    // Draw links
    g.append("g")
      .selectAll("path")
      .data(layoutLinks)
      .join("path")
      .attr("d", sankeyLinkHorizontal())
      .attr("fill", "none")
      .attr("stroke", (d: any) => {
        const sourceNode = d.source as any;
        return CATEGORY_COLORS[sourceNode.category] || "#666";
      })
      .attr("stroke-opacity", 0.35)
      .attr("stroke-width", (d: any) => Math.max(1, d.width))
      .on("mouseenter", function () {
        d3.select(this).attr("stroke-opacity", 0.6);
      })
      .on("mouseleave", function () {
        d3.select(this).attr("stroke-opacity", 0.35);
      })
      .append("title")
      .text(
        (d: any) =>
          `${(d.source as any).name} \u2192 ${(d.target as any).name}\n${formatMoney(d.value)}`
      );

    // Draw nodes
    const nodeGroups = g
      .append("g")
      .selectAll("g")
      .data(layoutNodes)
      .join("g")
      .attr("transform", (d: any) => `translate(${d.x0},${d.y0})`);

    nodeGroups
      .append("rect")
      .attr("width", (d: any) => d.x1 - d.x0)
      .attr("height", (d: any) => Math.max(1, d.y1 - d.y0))
      .attr("fill", (d: any) => CATEGORY_COLORS[d.category] || "#666")
      .attr("rx", 2)
      .attr("opacity", 0.9);

    // Node labels
    nodeGroups
      .append("text")
      .attr("x", (d: any) => (d.x0 < innerWidth / 2 ? d.x1 - d.x0 + 8 : -8))
      .attr("y", (d: any) => (d.y1 - d.y0) / 2)
      .attr("text-anchor", (d: any) => (d.x0 < innerWidth / 2 ? "start" : "end"))
      .attr("dominant-baseline", "middle")
      .attr("fill", "#e5e5e5")
      .attr("font-size", "11px")
      .text((d: any) => {
        const maxLen = 20;
        const name = d.name;
        return name.length > maxLen ? name.slice(0, maxLen - 1) + "\u2026" : name;
      });

  }, [nodes, links, width, height]);

  return (
    <div className="w-full overflow-x-auto">
      <svg ref={svgRef} className="w-full" style={{ minWidth: width, aspectRatio: `${width}/${height}` }} />
    </div>
  );
}

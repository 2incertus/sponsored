#!/usr/bin/env python3
"""Calculate Capture Scores -- a meaningful Pay to Play metric without lobbying data.

Instead of requiring lobbying position data (support/oppose on specific bills),
this calculates how "captured" a legislator appears based on:

1. Industry Concentration: HHI (Herfindahl-Hirschman Index) of contributions
   - High HHI = money concentrated in few industries = more captured
2. Committee Conflict: Does the legislator sit on committees that regulate
   their top donor industries?
3. Contribution Magnitude: How much total industry money vs peers

Score = weighted combination producing 0-100 scale where:
  0-20  = Diversified funding, few conflicts
  20-40 = Some concentration
  40-60 = Notable industry dependence
  60-80 = Heavy industry capture
  80-100 = Extreme concentration + committee conflicts

This is a PROXY until we get lobbying position data for true vote alignment.
"""

import asyncio
import json
import logging
from decimal import Decimal

import asyncpg

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

DB_URL = "postgresql://sponsored:sponsored_pwd_change_me@localhost:5433/sponsored"

# Committee -> industry conflict mapping
# If a legislator sits on this committee and receives money from this industry,
# that's a conflict of interest
COMMITTEE_INDUSTRY_CONFLICTS = {
    "HSAS": ["D01", "D02", "D03"],  # Armed Services -> Defense
    "SSAS": ["D01", "D02", "D03"],
    "HSBA": ["F01", "F02", "F03", "F04", "F05", "F06", "F07", "F09"],  # Financial Services -> Finance
    "SSBK": ["F01", "F02", "F03", "F04", "F05", "F06", "F07", "F09"],
    "HSIF": ["B02", "B08", "B09", "B12", "B13", "H04"],  # Energy & Commerce -> Tech/Pharma
    "SSEG": ["E01", "E08", "E12", "E11"],  # Energy -> Energy
    "HSHM": ["D01", "D02", "D03"],  # Homeland Security -> Defense
    "HSAG": ["A01", "A02", "A04", "A05", "A06", "A07", "A08"],  # Agriculture -> Agri
    "SSAF": ["A01", "A02", "A04", "A05", "A06", "A07", "A08"],
    "HSJY": ["K01", "K02"],  # Judiciary -> Lawyers
    "SSJU": ["K01", "K02"],
    "HSVR": ["H01", "H02", "H03", "H04", "H05"],  # Veterans -> Health
    "HSII": ["E01", "E07", "E12", "A09"],  # Natural Resources -> Energy/Mining
    "HSTR": ["M01", "M02", "M03", "M04", "M05"],  # Transportation -> Transport
    "SSCM": ["M01", "M02", "M03", "M04", "M05", "B08"],  # Commerce -> Transport/Telecom
}


async def main():
    conn = await asyncpg.connect(DB_URL)

    # Get all legislators with industry-coded contributions
    legislators = await conn.fetch("""
        SELECT DISTINCT c.recipient_bioguide_id as bioguide_id,
               l.party, l.state, l.first_name, l.last_name
        FROM contributions c
        JOIN legislators l ON l.bioguide_id = c.recipient_bioguide_id
        WHERE c.crp_industry_code IS NOT NULL
          AND l.in_office = true
    """)
    logger.info("Legislators with industry data: %d", len(legislators))

    # Get committee assignments
    committee_map = {}
    rows = await conn.fetch("SELECT bioguide_id, committee_id FROM committee_assignments")
    for r in rows:
        committee_map.setdefault(r["bioguide_id"], []).append(r["committee_id"])

    # Calculate scores
    all_scores = []
    for leg in legislators:
        bid = leg["bioguide_id"]

        # Get industry breakdown
        industries = await conn.fetch("""
            SELECT crp_industry_code, SUM(amount) as total
            FROM contributions
            WHERE recipient_bioguide_id = $1 AND crp_industry_code IS NOT NULL
            GROUP BY crp_industry_code
            ORDER BY total DESC
        """, bid)

        if not industries:
            continue

        total_industry = sum(float(r["total"]) for r in industries)
        if total_industry <= 0:
            continue

        # 1. HHI (Herfindahl-Hirschman Index) -- concentration metric
        shares = [(float(r["total"]) / total_industry) for r in industries]
        hhi = sum(s * s for s in shares)
        # HHI ranges 0 to 1. With 1 industry = 1.0, with many equal = near 0
        # Normalize to 0-100 scale
        # A score of 0.25 (4 equal industries) is moderate
        concentration_score = min(100, hhi * 200)  # 0.5 HHI -> 100

        # 2. Committee conflicts
        committees = committee_map.get(bid, [])
        conflict_score = 0
        conflict_industries = []
        top_industry_codes = [r["crp_industry_code"] for r in industries[:5]]

        for cmte_id in committees:
            conflicting = COMMITTEE_INDUSTRY_CONFLICTS.get(cmte_id, [])
            for code in top_industry_codes:
                if code in conflicting:
                    # Found a conflict -- weight by how much money
                    for r in industries:
                        if r["crp_industry_code"] == code:
                            conflict_amount = float(r["total"])
                            conflict_pct = conflict_amount / total_industry * 100
                            conflict_score += min(50, conflict_pct)
                            conflict_industries.append(code)

        conflict_score = min(100, conflict_score)

        # 3. Magnitude relative to peers (percentile)
        # We'll compute this after gathering all scores

        # Combined score (before magnitude adjustment)
        raw_score = (concentration_score * 0.5) + (conflict_score * 0.5)

        all_scores.append({
            "bioguide_id": bid,
            "party": leg["party"],
            "state": leg["state"],
            "total_industry": total_industry,
            "hhi": hhi,
            "concentration_score": concentration_score,
            "conflict_score": conflict_score,
            "conflict_industries": conflict_industries,
            "raw_score": raw_score,
            "top_industries": [
                {"code": r["crp_industry_code"], "amount": float(r["total"])}
                for r in industries[:10]
            ],
        })

    # Compute magnitude percentiles
    amounts = sorted([s["total_industry"] for s in all_scores])
    for s in all_scores:
        # Percentile rank of this legislator's industry funding
        rank = sum(1 for a in amounts if a <= s["total_industry"])
        percentile = rank / len(amounts) * 100 if amounts else 0
        # Boost score slightly for high-magnitude funding (up to +20 points)
        magnitude_boost = percentile / 5  # 0-20 range
        s["final_score"] = min(100, s["raw_score"] + magnitude_boost)

    # Sort by final score descending for rankings
    all_scores.sort(key=lambda x: x["final_score"], reverse=True)

    # Compute party averages
    party_scores = {}
    for s in all_scores:
        party_scores.setdefault(s["party"], []).append(s["final_score"])
    party_avgs = {p: sum(v) / len(v) for p, v in party_scores.items()}

    # Persist to legislator_scores and pay_to_play_scores
    logger.info("Persisting scores for %d legislators...", len(all_scores))

    # Track rankings
    party_ranks = {}
    state_ranks = {}
    for i, s in enumerate(all_scores):
        s["rank_overall"] = i + 1
        p = s["party"]
        party_ranks.setdefault(p, 0)
        party_ranks[p] += 1
        s["rank_in_party"] = party_ranks[p]

        st = s["state"]
        state_ranks.setdefault(st, 0)
        state_ranks[st] += 1
        s["rank_in_state"] = state_ranks[st]

    for s in all_scores:
        bid = s["bioguide_id"]
        score = Decimal(str(round(s["final_score"], 2)))
        total = Decimal(str(round(s["total_industry"], 2)))
        party_avg = Decimal(str(round(party_avgs.get(s["party"], 0), 2)))

        top_ind_json = json.dumps([
            {
                "code": ind["code"],
                "name": "",  # filled below
                "amount": ind["amount"],
                "alignment_pct": 0,
                "votes": 0,
                "confidence": "low",
            }
            for ind in s["top_industries"]
        ])

        # Update legislator_scores
        await conn.execute("""
            INSERT INTO legislator_scores (
                bioguide_id, cycle, overall_alignment_pct, weighted_alignment_pct,
                total_contributions, top_industries,
                rank_overall, rank_in_party, rank_in_state,
                party_avg_alignment, computed_at
            ) VALUES ($1, 2024, $2, $2, $3, $4, $5, $6, $7, $8, NOW())
            ON CONFLICT (bioguide_id, cycle) DO UPDATE SET
                weighted_alignment_pct = EXCLUDED.weighted_alignment_pct,
                overall_alignment_pct = EXCLUDED.overall_alignment_pct,
                total_contributions = EXCLUDED.total_contributions,
                top_industries = EXCLUDED.top_industries,
                rank_overall = EXCLUDED.rank_overall,
                rank_in_party = EXCLUDED.rank_in_party,
                rank_in_state = EXCLUDED.rank_in_state,
                party_avg_alignment = EXCLUDED.party_avg_alignment,
                computed_at = NOW()
        """, bid, score, total, top_ind_json,
            s["rank_overall"], s["rank_in_party"], s["rank_in_state"], party_avg)

    # Verify
    top = await conn.fetch("""
        SELECT l.first_name, l.last_name, l.party, ls.weighted_alignment_pct as score,
               ls.total_contributions, ls.rank_overall
        FROM legislator_scores ls
        JOIN legislators l ON l.bioguide_id = ls.bioguide_id
        WHERE ls.cycle = 2024
        ORDER BY ls.weighted_alignment_pct DESC
        LIMIT 15
    """)
    logger.info("Top 15 by Capture Score:")
    for r in top:
        logger.info(
            "  #%d %s %s (%s) - Score: %.1f%% - $%s",
            r["rank_overall"], r["first_name"], r["last_name"],
            r["party"][0], float(r["score"]),
            f"{float(r['total_contributions']):,.0f}"
        )

    await conn.close()
    logger.info("Done. %d legislators scored.", len(all_scores))


if __name__ == "__main__":
    asyncio.run(main())

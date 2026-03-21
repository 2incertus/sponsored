"""Score and leaderboard API endpoints."""

import logging

from fastapi import APIRouter, Query

from app.db import fetch, fetchrow, fetchval

logger = logging.getLogger(__name__)
router = APIRouter(tags=["scores"])


@router.get("/leaderboard")
async def leaderboard(
    cycle: int | None = Query(None, description="Election cycle (defaults to latest)"),
    party: str | None = Query(None, description="Filter by party"),
    state: str | None = Query(None, description="Filter by state"),
    chamber: str | None = Query(None, description="Filter by chamber"),
    search: str | None = Query(None, description="Search by name"),
    sort: str = Query(
        "alignment_desc",
        description="Sort: alignment_desc, alignment_asc, contributions_desc",
    ),
    limit: int = Query(50, ge=1, le=535),
    offset: int = Query(0, ge=0),
):
    """Ranked leaderboard of legislators by Pay to Play score."""
    # Determine cycle
    if not cycle:
        cycle = await fetchval("SELECT MAX(cycle) FROM legislator_scores")

    # If we have scores, use them
    if cycle:
        conditions = ["ls.cycle = $1"]
        params = [cycle]
        idx = 2

        if party:
            conditions.append(f"l.party = ${idx}")
            params.append(party)
            idx += 1
        if state:
            conditions.append(f"l.state = ${idx}")
            params.append(state.upper())
            idx += 1
        if chamber:
            conditions.append(f"l.chamber = ${idx}")
            params.append(chamber.lower())
            idx += 1
        if search:
            words = search.strip().split()
            if len(words) == 1:
                conditions.append(
                    f"(l.first_name ILIKE ${idx} OR l.last_name ILIKE ${idx})"
                )
                params.append(f"%{words[0]}%")
                idx += 1
            else:
                # Multi-word: match full name or each word against first/last
                conditions.append(
                    f"(l.first_name || ' ' || l.last_name ILIKE ${idx}"
                    f" OR l.last_name || ', ' || l.first_name ILIKE ${idx})"
                )
                params.append(f"%{search.strip()}%")
                idx += 1

        where = " AND ".join(conditions)

        sort_map = {
            "alignment_desc": "ls.weighted_alignment_pct DESC NULLS LAST",
            "alignment_asc": "ls.weighted_alignment_pct ASC NULLS LAST",
            "contributions_desc": "ls.total_contributions DESC NULLS LAST",
        }
        order = sort_map.get(sort, sort_map["alignment_desc"])

        rows = await fetch(
            f"""
            SELECT
                l.bioguide_id, l.first_name, l.last_name, l.party,
                l.state, l.district, l.chamber, l.photo_url,
                ls.weighted_alignment_pct as pay_to_play_score,
                ls.overall_alignment_pct,
                ls.total_contributions,
                ls.rank_overall, ls.rank_in_party, ls.rank_in_state,
                ls.party_avg_alignment,
                ls.top_industries
            FROM legislator_scores ls
            JOIN legislators l ON ls.bioguide_id = l.bioguide_id
            WHERE {where}
            ORDER BY {order}
            LIMIT ${idx} OFFSET ${idx + 1}
            """,
            *params,
            limit,
            offset,
        )

        from app.db import fetchval as fv

        total = await fv(
            f"""
            SELECT COUNT(*) FROM legislator_scores ls
            JOIN legislators l ON ls.bioguide_id = l.bioguide_id
            WHERE {where}
            """,
            *params,
        )
    else:
        # Fallback: show legislators with contribution totals (no scores yet)
        conditions = ["l.in_office = true"]
        params: list = []
        idx = 1

        if party:
            conditions.append(f"l.party = ${idx}")
            params.append(party)
            idx += 1
        if state:
            conditions.append(f"l.state = ${idx}")
            params.append(state.upper())
            idx += 1
        if chamber:
            conditions.append(f"l.chamber = ${idx}")
            params.append(chamber.lower())
            idx += 1
        if search:
            words = search.strip().split()
            if len(words) == 1:
                conditions.append(
                    f"(l.first_name ILIKE ${idx} OR l.last_name ILIKE ${idx})"
                )
                params.append(f"%{words[0]}%")
                idx += 1
            else:
                # Multi-word: match full name or each word against first/last
                conditions.append(
                    f"(l.first_name || ' ' || l.last_name ILIKE ${idx}"
                    f" OR l.last_name || ', ' || l.first_name ILIKE ${idx})"
                )
                params.append(f"%{search.strip()}%")
                idx += 1

        where = " AND ".join(conditions)

        rows = await fetch(
            f"""
            SELECT
                l.bioguide_id, l.first_name, l.last_name, l.party,
                l.state, l.district, l.chamber, l.photo_url,
                NULL::float as pay_to_play_score,
                NULL::float as overall_alignment_pct,
                COALESCE(c.total, 0) as total_contributions,
                NULL::int as rank_overall,
                NULL::int as rank_in_party,
                NULL::int as rank_in_state,
                NULL::float as party_avg_alignment,
                NULL::jsonb as top_industries
            FROM legislators l
            LEFT JOIN (
                SELECT recipient_bioguide_id, SUM(amount) as total
                FROM contributions
                GROUP BY recipient_bioguide_id
            ) c ON l.bioguide_id = c.recipient_bioguide_id
            WHERE {where}
            ORDER BY c.total DESC NULLS LAST
            LIMIT ${idx} OFFSET ${idx + 1}
            """,
            *params,
            limit,
            offset,
        )

        from app.db import fetchval as fv

        total = await fv(
            f"SELECT COUNT(*) FROM legislators l WHERE {where}",
            *params,
        )

    return {
        "leaderboard": [dict(r) for r in rows],
        "total": total,
        "cycle": cycle,
        "limit": limit,
        "offset": offset,
    }


@router.get("/industries")
async def list_industries(
    sector: str | None = Query(None, description="Filter by sector code"),
):
    """Browse industry taxonomy."""
    if sector:
        rows = await fetch(
            """
            SELECT code, name, sector, sector_name, parent_industry
            FROM industries
            WHERE sector = $1
            ORDER BY name
            """,
            sector,
        )
    else:
        rows = await fetch(
            """
            SELECT DISTINCT sector, sector_name,
                COUNT(*) as industry_count
            FROM industries
            GROUP BY sector, sector_name
            ORDER BY sector_name
            """
        )

    return {"industries": [dict(r) for r in rows]}


@router.get("/industries/{code}/recipients")
async def industry_recipients(
    code: str,
    cycle: int | None = Query(None),
    limit: int = Query(20, ge=1, le=100),
):
    """Top recipients of contributions from a specific industry."""
    conditions = ["c.crp_industry_code = $1"]
    params = [code]
    idx = 2

    if cycle:
        conditions.append(f"c.cycle = ${idx}")
        params.append(cycle)
        idx += 1

    where = " AND ".join(conditions)

    rows = await fetch(
        f"""
        SELECT
            l.bioguide_id, l.first_name, l.last_name, l.party,
            l.state, l.chamber,
            SUM(c.amount) as total_from_industry,
            COUNT(*) as contribution_count
        FROM contributions c
        JOIN legislators l ON c.recipient_bioguide_id = l.bioguide_id
        WHERE {where}
        GROUP BY l.bioguide_id, l.first_name, l.last_name,
                 l.party, l.state, l.chamber
        ORDER BY total_from_industry DESC
        LIMIT ${idx}
        """,
        *params,
        limit,
    )

    industry = await fetchrow("SELECT * FROM industries WHERE code = $1", code)

    return {
        "industry": dict(industry) if industry else None,
        "recipients": [dict(r) for r in rows],
    }


@router.get("/price-per-voter")
async def price_per_voter(
    bioguide_id: str = Query(..., description="Legislator bioguide ID"),
    industry: str | None = Query(None, description="Filter by industry code"),
):
    """Calculate per-capita industry spending for a legislator's district."""
    # District populations (approximate, from Census)
    # House districts: ~760,000 people
    # Senate: varies by state population
    HOUSE_DISTRICT_POP = 760_000

    # State populations (2024 estimates, top states)
    STATE_POPS = {
        "CA": 39_029_342,
        "TX": 30_503_301,
        "FL": 22_610_726,
        "NY": 19_677_151,
        "PA": 12_972_008,
        "IL": 12_582_032,
        "OH": 11_756_058,
        "GA": 10_912_876,
        "NC": 10_698_973,
        "MI": 10_037_261,
        "NJ": 9_261_699,
        "VA": 8_683_619,
        "WA": 7_785_786,
        "AZ": 7_359_197,
        "MA": 7_001_399,
        "TN": 7_051_339,
        "IN": 6_833_037,
        "MD": 6_164_660,
        "MO": 6_177_957,
        "WI": 5_892_539,
        "CO": 5_839_926,
        "MN": 5_717_184,
        "SC": 5_282_634,
        "AL": 5_074_296,
        "LA": 4_590_241,
        "KY": 4_512_310,
        "OR": 4_240_137,
        "OK": 4_019_800,
        "CT": 3_626_205,
        "UT": 3_380_800,
        "IA": 3_200_517,
        "NV": 3_177_772,
        "AR": 3_045_637,
        "MS": 2_940_057,
        "KS": 2_937_150,
        "NM": 2_113_344,
        "NE": 1_967_923,
        "ID": 1_939_033,
        "WV": 1_775_156,
        "HI": 1_440_196,
        "NH": 1_395_231,
        "ME": 1_385_340,
        "MT": 1_122_867,
        "RI": 1_093_734,
        "DE": 1_018_396,
        "SD": 909_824,
        "ND": 779_261,
        "AK": 733_583,
        "DC": 671_803,
        "VT": 647_064,
        "WY": 576_851,
    }

    legislator = await fetchrow(
        "SELECT * FROM legislators WHERE bioguide_id = $1",
        bioguide_id,
    )
    if not legislator:
        return {"error": "Legislator not found"}

    chamber = legislator["chamber"]
    state = legislator["state"]

    if chamber == "house":
        population = HOUSE_DISTRICT_POP
    else:
        population = STATE_POPS.get(state, 3_000_000)

    # Get industry contributions
    conditions = ["c.recipient_bioguide_id = $1"]
    params = [bioguide_id]
    idx = 2

    if industry:
        conditions.append(f"c.crp_industry_code = ${idx}")
        params.append(industry)
        idx += 1

    where = " AND ".join(conditions)

    rows = await fetch(
        f"""
        SELECT
            i.name as industry_name,
            i.code as industry_code,
            SUM(c.amount) as total
        FROM contributions c
        JOIN industries i ON c.crp_industry_code = i.code
        WHERE {where}
        GROUP BY i.code, i.name
        ORDER BY total DESC
        LIMIT 10
        """,
        *params,
    )

    results = []
    for row in rows:
        total = float(row["total"])
        per_person = round(total / population, 2)
        results.append(
            {
                "industry": row["industry_name"],
                "industry_code": row["industry_code"],
                "total_contributions": total,
                "population": population,
                "per_person": per_person,
            }
        )

    return {
        "legislator": {
            "name": f"{legislator['first_name']} {legislator['last_name']}",
            "party": legislator["party"],
            "state": state,
            "district": legislator["district"],
            "chamber": chamber,
        },
        "population": population,
        "price_per_voter": results,
    }


@router.get("/receipt/{bioguide_id}")
async def receipt_card(bioguide_id: str):
    """Generate 'The Receipt' -- shareable card data for a legislator."""
    legislator = await fetchrow(
        "SELECT * FROM legislators WHERE bioguide_id = $1",
        bioguide_id,
    )
    if not legislator:
        return {"error": "Legislator not found"}

    # Top industries as line items -- try industry-coded first, fall back to PAC names
    line_items = await fetch(
        """
        SELECT
            i.name as industry,
            SUM(c.amount) as total
        FROM contributions c
        JOIN industries i ON c.crp_industry_code = i.code
        WHERE c.recipient_bioguide_id = $1
        GROUP BY i.code, i.name
        ORDER BY total DESC
        LIMIT 10
        """,
        bioguide_id,
    )

    if not line_items:
        # Fallback: group by PAC name (contributor_name) when no industry coding
        line_items = await fetch(
            """
            SELECT
                contributor_name as industry,
                SUM(amount) as total
            FROM contributions
            WHERE recipient_bioguide_id = $1
                AND contributor_name IS NOT NULL
                AND contributor_name != ''
            GROUP BY contributor_name
            ORDER BY total DESC
            LIMIT 10
            """,
            bioguide_id,
        )

    # Get score
    score = await fetchrow(
        """
        SELECT weighted_alignment_pct, total_contributions
        FROM legislator_scores
        WHERE bioguide_id = $1
        ORDER BY cycle DESC LIMIT 1
        """,
        bioguide_id,
    )

    total = sum(float(r["total"]) for r in line_items)

    return {
        "receipt": {
            "name": f"{legislator['first_name']} {legislator['last_name']}",
            "party": legislator["party"],
            "state": legislator["state"],
            "district": legislator["district"],
            "chamber": legislator["chamber"],
            "line_items": [
                {"industry": r["industry"], "amount": float(r["total"])} for r in line_items
            ],
            "total": total,
            "pay_to_play_score": (float(score["weighted_alignment_pct"]) if score else None),
        },
    }

"""Legislator API endpoints."""

import logging

from fastapi import APIRouter, HTTPException, Query

from app.db import fetch, fetchrow

logger = logging.getLogger(__name__)
router = APIRouter(tags=["legislators"])


@router.get("/legislators")
async def list_legislators(
    state: str | None = Query(None, description="Filter by state (2-letter code)"),
    party: str | None = Query(None, description="Filter by party"),
    chamber: str | None = Query(None, description="Filter by chamber (house/senate)"),
    search: str | None = Query(None, description="Search by name"),
    in_office: bool = Query(True, description="Only current members"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    """List legislators with optional filters."""
    conditions = []
    params = []
    idx = 1

    if in_office:
        conditions.append(f"l.in_office = ${idx}")
        params.append(True)
        idx += 1

    if state:
        conditions.append(f"l.state = ${idx}")
        params.append(state.upper())
        idx += 1

    if party:
        conditions.append(f"l.party = ${idx}")
        params.append(party)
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
        else:
            conditions.append(
                f"(l.first_name || ' ' || l.last_name ILIKE ${idx}"
                f" OR l.last_name || ', ' || l.first_name ILIKE ${idx})"
            )
            params.append(f"%{search.strip()}%")
        idx += 1

    where = "WHERE " + " AND ".join(conditions) if conditions else ""

    query = f"""
        SELECT
            l.bioguide_id, l.first_name, l.last_name, l.party,
            l.state, l.district, l.chamber, l.in_office, l.photo_url,
            ls.weighted_alignment_pct as pay_to_play_score,
            ls.total_contributions,
            ls.rank_overall
        FROM legislators l
        LEFT JOIN legislator_scores ls
            ON l.bioguide_id = ls.bioguide_id
            AND ls.cycle = (SELECT MAX(cycle) FROM legislator_scores)
        {where}
        ORDER BY ls.weighted_alignment_pct DESC NULLS LAST
        LIMIT ${idx} OFFSET ${idx + 1}
    """
    params.extend([limit, offset])

    rows = await fetch(query, *params)

    count_query = f"SELECT COUNT(*) FROM legislators l {where}"
    count_params = params[:-2]  # exclude limit/offset

    from app.db import fetchval

    total = await fetchval(count_query, *count_params)

    return {
        "legislators": [dict(r) for r in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/legislators/{bioguide_id}")
async def get_legislator(bioguide_id: str):
    """Get full legislator profile with scores and top donors."""
    legislator = await fetchrow(
        "SELECT * FROM legislators WHERE bioguide_id = $1",
        bioguide_id,
    )
    if not legislator:
        raise HTTPException(status_code=404, detail="Legislator not found")

    # Get scores
    scores = await fetchrow(
        """
        SELECT * FROM legislator_scores
        WHERE bioguide_id = $1
        ORDER BY cycle DESC LIMIT 1
        """,
        bioguide_id,
    )

    # Get per-industry scores
    industry_scores = await fetch(
        """
        SELECT
            p.industry_code, i.name as industry_name, i.sector_name,
            p.total_contributions, p.relevant_votes, p.aligned_votes,
            p.alignment_pct, p.confidence
        FROM pay_to_play_scores p
        JOIN industries i ON p.industry_code = i.code
        WHERE p.bioguide_id = $1
        ORDER BY p.total_contributions DESC
        LIMIT 20
        """,
        bioguide_id,
    )

    # Get top contributors (aggregated) -- try employer first, fall back to name
    top_contributors = await fetch(
        """
        SELECT
            COALESCE(NULLIF(contributor_employer, ''), contributor_name) as contributor_employer,
            SUM(amount) as total,
            COUNT(*) as contribution_count
        FROM contributions
        WHERE recipient_bioguide_id = $1
            AND (contributor_employer IS NOT NULL AND contributor_employer != ''
                 OR contributor_name IS NOT NULL AND contributor_name != '')
        GROUP BY COALESCE(NULLIF(contributor_employer, ''), contributor_name)
        ORDER BY total DESC
        LIMIT 20
        """,
        bioguide_id,
    )

    # Get recent votes on lobbied bills
    recent_votes = await fetch(
        """
        SELECT
            mv.position,
            rcv.date, rcv.question, rcv.result,
            b.bill_id, b.title, b.policy_area
        FROM member_votes mv
        JOIN roll_call_votes rcv ON mv.vote_id = rcv.vote_id
        JOIN bills b ON rcv.bill_id = b.bill_id
        WHERE mv.bioguide_id = $1
        ORDER BY rcv.date DESC
        LIMIT 20
        """,
        bioguide_id,
    )

    # Get ideology score
    ideology = await fetchrow(
        """
        SELECT nominate_dim1, nominate_dim2, nokken_poole_dim1, num_votes
        FROM ideology_scores
        WHERE bioguide_id = $1
        ORDER BY congress DESC LIMIT 1
        """,
        bioguide_id,
    )

    # Get committee assignments
    committees = await fetch(
        """
        SELECT committee_id, committee_name, rank, is_chair, is_ranking_member
        FROM committee_assignments
        WHERE bioguide_id = $1
        ORDER BY rank ASC
        """,
        bioguide_id,
    )

    return {
        "legislator": dict(legislator),
        "scores": dict(scores) if scores else None,
        "industry_scores": [dict(r) for r in industry_scores],
        "top_contributors": [dict(r) for r in top_contributors],
        "recent_votes": [dict(r) for r in recent_votes],
        "ideology": dict(ideology) if ideology else None,
        "committees": [dict(r) for r in committees],
    }


@router.get("/legislators/{bioguide_id}/contributions")
async def get_contributions(
    bioguide_id: str,
    cycle: int | None = Query(None),
    industry: str | None = Query(None, description="Filter by CRP industry code"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    """Get itemized contributions for a legislator."""
    conditions = ["c.recipient_bioguide_id = $1"]
    params = [bioguide_id]
    idx = 2

    if cycle:
        conditions.append(f"c.cycle = ${idx}")
        params.append(cycle)
        idx += 1

    if industry:
        conditions.append(f"c.crp_industry_code = ${idx}")
        params.append(industry)
        idx += 1

    where = " AND ".join(conditions)

    rows = await fetch(
        f"""
        SELECT
            c.contributor_name, c.contributor_employer,
            c.contributor_occupation, c.amount, c.date,
            c.contribution_type, c.cycle,
            i.name as industry_name, i.sector_name
        FROM contributions c
        LEFT JOIN industries i ON c.crp_industry_code = i.code
        WHERE {where}
        ORDER BY c.amount DESC
        LIMIT ${idx} OFFSET ${idx + 1}
        """,
        *params,
        limit,
        offset,
    )

    return {
        "contributions": [dict(r) for r in rows],
        "limit": limit,
        "offset": offset,
    }

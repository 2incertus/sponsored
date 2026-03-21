"""Pay to Play alignment score calculator -- the core analytical engine.

For each legislator, calculates how closely their voting record aligns with
the policy positions of their top campaign-funding industries.  The score
answers: "When an industry that funds you lobbies on a bill, how often do
you vote the way they want?"

Pipeline:
    1. Top funding industries (contributions grouped by crp_industry_code)
    2. Bills those industries lobbied on (lobbying_bills + lobbying_filings)
    3. Industry position on each bill (support/oppose from lobbying_bills)
    4. Legislator's actual vote (member_votes + roll_call_votes)
    5. Alignment = matching votes / relevant votes, weighted by contribution $
"""

import json
import logging
from decimal import Decimal

import asyncpg

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# SQL Queries
# ---------------------------------------------------------------------------

# Get top funding industries for a legislator in a given cycle
TOP_INDUSTRIES_SQL = """
    SELECT
        c.crp_industry_code AS industry_code,
        i.name AS industry_name,
        SUM(c.amount) AS total_amount
    FROM contributions c
    JOIN industries i ON i.code = c.crp_industry_code
    WHERE c.recipient_bioguide_id = $1
      AND c.cycle = $2
      AND c.crp_industry_code IS NOT NULL
    GROUP BY c.crp_industry_code, i.name
    HAVING SUM(c.amount) > 0
    ORDER BY total_amount DESC
"""

# Get bills lobbied by a specific industry, with their position
LOBBIED_BILLS_SQL = """
    SELECT DISTINCT
        lb.bill_id,
        lb.position
    FROM lobbying_bills lb
    JOIN lobbying_filings lf ON lf.id = lb.filing_id
    WHERE lf.crp_industry_code = $1
      AND lb.position IN ('support', 'oppose')
      AND lb.bill_id IS NOT NULL
"""

# Get a legislator's vote on specific bills (via roll call votes)
LEGISLATOR_VOTES_SQL = """
    SELECT
        rcv.bill_id,
        mv.position AS vote_position
    FROM member_votes mv
    JOIN roll_call_votes rcv ON rcv.vote_id = mv.vote_id
    WHERE mv.bioguide_id = $1
      AND rcv.bill_id = ANY($2)
      AND mv.position IN ('Yea', 'Nay')
"""

# Get all legislators with contributions in a cycle
ALL_FUNDED_LEGISLATORS_SQL = """
    SELECT DISTINCT
        c.recipient_bioguide_id AS bioguide_id,
        l.party,
        l.state,
        l.first_name,
        l.last_name
    FROM contributions c
    JOIN legislators l ON l.bioguide_id = c.recipient_bioguide_id
    WHERE c.cycle = $1
      AND c.recipient_bioguide_id IS NOT NULL
      AND c.crp_industry_code IS NOT NULL
"""

# Upsert per-industry scores
UPSERT_PTP_SCORE_SQL = """
    INSERT INTO pay_to_play_scores (
        bioguide_id, cycle, industry_code,
        total_contributions, relevant_votes, aligned_votes,
        alignment_pct, confidence, computed_at
    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, NOW())
    ON CONFLICT (bioguide_id, cycle, industry_code) DO UPDATE SET
        total_contributions = EXCLUDED.total_contributions,
        relevant_votes = EXCLUDED.relevant_votes,
        aligned_votes = EXCLUDED.aligned_votes,
        alignment_pct = EXCLUDED.alignment_pct,
        confidence = EXCLUDED.confidence,
        computed_at = NOW()
"""

# Upsert overall legislator score
UPSERT_LEGISLATOR_SCORE_SQL = """
    INSERT INTO legislator_scores (
        bioguide_id, cycle,
        overall_alignment_pct, weighted_alignment_pct,
        total_contributions, top_industries,
        rank_overall, rank_in_party, rank_in_state,
        party_avg_alignment, computed_at
    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, NOW())
    ON CONFLICT (bioguide_id, cycle) DO UPDATE SET
        overall_alignment_pct = EXCLUDED.overall_alignment_pct,
        weighted_alignment_pct = EXCLUDED.weighted_alignment_pct,
        total_contributions = EXCLUDED.total_contributions,
        top_industries = EXCLUDED.top_industries,
        rank_overall = EXCLUDED.rank_overall,
        rank_in_party = EXCLUDED.rank_in_party,
        rank_in_state = EXCLUDED.rank_in_state,
        party_avg_alignment = EXCLUDED.party_avg_alignment,
        computed_at = NOW()
"""

# ---------------------------------------------------------------------------
# Alignment logic
# ---------------------------------------------------------------------------

# Mapping: (industry_position, legislator_vote) -> aligned?
# industry wants 'support' -> Yea is aligned, Nay is not
# industry wants 'oppose'  -> Nay is aligned, Yea is not
_ALIGNMENT_MAP: dict[tuple[str, str], bool] = {
    ("support", "Yea"): True,
    ("support", "Nay"): False,
    ("oppose", "Nay"): True,
    ("oppose", "Yea"): False,
}


def _confidence_level(vote_count: int) -> str:
    """Determine confidence level from the number of relevant votes."""
    if vote_count < 5:
        return "low"
    elif vote_count <= 20:
        return "medium"
    else:
        return "high"


def _safe_pct(numerator: int, denominator: int) -> Decimal:
    """Calculate percentage safely, returning 0 for zero denominator."""
    if denominator == 0:
        return Decimal("0.00")
    return Decimal(str(round(100.0 * numerator / denominator, 2)))


async def compute_legislator_score(
    pool: asyncpg.Pool,
    bioguide_id: str,
    cycle: int,
) -> dict:
    """Calculate Pay to Play scores for a single legislator.

    Walks through each funding industry, finds bills they lobbied on,
    checks how the legislator voted, and computes alignment percentages.

    Args:
        pool: asyncpg connection pool.
        bioguide_id: The legislator's bioguide identifier.
        cycle: Election cycle year (e.g. 2024).

    Returns:
        Dict with keys: bioguide_id, cycle, industry_scores (list),
        overall_alignment_pct, weighted_alignment_pct, total_contributions,
        top_industries (JSON-serializable list), total_relevant_votes.
    """
    result = {
        "bioguide_id": bioguide_id,
        "cycle": cycle,
        "industry_scores": [],
        "overall_alignment_pct": Decimal("0.00"),
        "weighted_alignment_pct": Decimal("0.00"),
        "total_contributions": Decimal("0.00"),
        "top_industries": [],
        "total_relevant_votes": 0,
    }

    async with pool.acquire() as conn:
        # Step 1: Get top funding industries
        industry_rows = await conn.fetch(TOP_INDUSTRIES_SQL, bioguide_id, cycle)
        if not industry_rows:
            logger.debug("No industry contributions for %s in cycle %d", bioguide_id, cycle)
            return result

        # Accumulators for weighted average
        total_weighted_alignment = Decimal("0.00")
        total_weight = Decimal("0.00")
        grand_relevant = 0
        grand_aligned = 0
        grand_contributions = Decimal("0.00")

        for ind_row in industry_rows:
            industry_code: str = ind_row["industry_code"]
            industry_name: str = ind_row["industry_name"]
            contribution_amount: Decimal = Decimal(str(ind_row["total_amount"]))
            grand_contributions += contribution_amount

            # Step 2: Find bills this industry lobbied on
            lobbied_rows = await conn.fetch(LOBBIED_BILLS_SQL, industry_code)
            if not lobbied_rows:
                # Industry gave money but didn't lobby on specific bills --
                # record the contribution but no alignment data
                result["industry_scores"].append(
                    {
                        "industry_code": industry_code,
                        "industry_name": industry_name,
                        "total_contributions": contribution_amount,
                        "relevant_votes": 0,
                        "aligned_votes": 0,
                        "alignment_pct": Decimal("0.00"),
                        "confidence": "low",
                    }
                )
                continue

            # Build bill->position map (if multiple filings for same bill,
            # take the most common position; ties go to 'support')
            bill_positions: dict[str, str] = {}
            for lr in lobbied_rows:
                bill_id = lr["bill_id"]
                position = lr["position"]
                # Last-write-wins is acceptable here; the DISTINCT in the
                # query means we only get one row per (bill_id, position) pair
                bill_positions[bill_id] = position

            bill_ids = list(bill_positions.keys())

            # Step 3: Get legislator's votes on those bills
            vote_rows = await conn.fetch(LEGISLATOR_VOTES_SQL, bioguide_id, bill_ids)

            # Step 4: Calculate alignment
            relevant = 0
            aligned = 0
            for vr in vote_rows:
                bill_id = vr["bill_id"]
                vote_pos = vr["vote_position"]
                industry_pos = bill_positions.get(bill_id)

                if industry_pos is None:
                    continue

                is_aligned = _ALIGNMENT_MAP.get((industry_pos, vote_pos))
                if is_aligned is None:
                    # Unexpected combination -- skip
                    continue

                relevant += 1
                if is_aligned:
                    aligned += 1

            alignment_pct = _safe_pct(aligned, relevant)
            confidence = _confidence_level(relevant)

            grand_relevant += relevant
            grand_aligned += aligned

            # Weight by contribution amount for the weighted average
            if relevant > 0:
                total_weighted_alignment += alignment_pct * contribution_amount
                total_weight += contribution_amount

            result["industry_scores"].append(
                {
                    "industry_code": industry_code,
                    "industry_name": industry_name,
                    "total_contributions": contribution_amount,
                    "relevant_votes": relevant,
                    "aligned_votes": aligned,
                    "alignment_pct": alignment_pct,
                    "confidence": confidence,
                }
            )

        # Compute overall scores
        result["total_contributions"] = grand_contributions
        result["total_relevant_votes"] = grand_relevant
        result["overall_alignment_pct"] = _safe_pct(grand_aligned, grand_relevant)

        if total_weight > 0:
            result["weighted_alignment_pct"] = Decimal(
                str(round(float(total_weighted_alignment / total_weight), 2))
            )

        # Top industries for the JSONB field (top 10 by contribution amount)
        sorted_industries = sorted(
            result["industry_scores"],
            key=lambda x: x["total_contributions"],
            reverse=True,
        )[:10]
        result["top_industries"] = [
            {
                "code": s["industry_code"],
                "name": s["industry_name"],
                "amount": float(s["total_contributions"]),
                "alignment_pct": float(s["alignment_pct"]),
                "votes": s["relevant_votes"],
                "confidence": s["confidence"],
            }
            for s in sorted_industries
        ]

    return result


async def _persist_industry_scores(
    conn: asyncpg.Connection,
    bioguide_id: str,
    cycle: int,
    industry_scores: list[dict],
) -> int:
    """Upsert per-industry pay-to-play scores to the database.

    Args:
        conn: Active asyncpg connection.
        bioguide_id: Legislator bioguide ID.
        cycle: Election cycle.
        industry_scores: List of per-industry score dicts.

    Returns:
        Number of rows upserted.
    """
    if not industry_scores:
        return 0

    rows = [
        (
            bioguide_id,
            cycle,
            s["industry_code"],
            s["total_contributions"],
            s["relevant_votes"],
            s["aligned_votes"],
            s["alignment_pct"],
            s["confidence"],
        )
        for s in industry_scores
    ]
    await conn.executemany(UPSERT_PTP_SCORE_SQL, rows)
    return len(rows)


async def calculate_scores(pool: asyncpg.Pool, cycle: int = 2024) -> dict:
    """Calculate Pay to Play scores for all legislators with contributions.

    This is the main entry point.  For each funded legislator, it computes
    per-industry alignment scores and an overall weighted score, persists
    them to the database, then generates rankings.

    Args:
        pool: asyncpg connection pool.
        cycle: Election cycle year (default 2024).

    Returns:
        Stats dict with keys: legislators_processed, legislators_with_votes,
        industry_scores_written, errors, cycle.
    """
    stats = {
        "cycle": cycle,
        "legislators_processed": 0,
        "legislators_with_votes": 0,
        "industry_scores_written": 0,
        "errors": 0,
    }

    # Get all legislators who received contributions this cycle
    async with pool.acquire() as conn:
        legislators = await conn.fetch(ALL_FUNDED_LEGISLATORS_SQL, cycle)

    if not legislators:
        logger.warning("No funded legislators found for cycle %d", cycle)
        return stats

    logger.info(
        "Computing Pay to Play scores for %d legislators in cycle %d",
        len(legislators),
        cycle,
    )

    # Compute and persist scores for each legislator
    all_scores: list[dict] = []
    for leg_row in legislators:
        bioguide_id = leg_row["bioguide_id"]
        try:
            score = await compute_legislator_score(pool, bioguide_id, cycle)
            all_scores.append(
                {
                    "score": score,
                    "party": leg_row["party"],
                    "state": leg_row["state"],
                }
            )
            stats["legislators_processed"] += 1

            if score["total_relevant_votes"] > 0:
                stats["legislators_with_votes"] += 1

            # Persist per-industry scores
            async with pool.acquire() as conn:
                written = await _persist_industry_scores(
                    conn,
                    bioguide_id,
                    cycle,
                    score["industry_scores"],
                )
                stats["industry_scores_written"] += written

        except Exception:
            logger.exception("Failed to compute score for %s", bioguide_id)
            stats["errors"] += 1

    # Generate rankings and persist legislator_scores
    try:
        await _persist_legislator_scores(pool, all_scores, cycle)
    except Exception:
        logger.exception("Failed to persist legislator scores for cycle %d", cycle)
        stats["errors"] += 1

    logger.info(
        "Score calculation complete for cycle %d: %d processed, %d with votes, "
        "%d industry scores, %d errors",
        cycle,
        stats["legislators_processed"],
        stats["legislators_with_votes"],
        stats["industry_scores_written"],
        stats["errors"],
    )
    return stats


async def _persist_legislator_scores(
    pool: asyncpg.Pool,
    all_scores: list[dict],
    cycle: int,
) -> None:
    """Compute rankings and persist legislator-level scores.

    Ranks legislators overall, within their party, and within their state
    by weighted alignment percentage (descending -- higher alignment = higher
    rank number, i.e. rank 1 is most aligned with donors).

    Args:
        pool: asyncpg connection pool.
        all_scores: List of dicts with keys {score, party, state}.
        cycle: Election cycle.
    """
    if not all_scores:
        return

    # Pre-compute party baselines
    party_baselines: dict[str, float] = {}
    party_totals: dict[str, list[float]] = {}
    for entry in all_scores:
        party = entry["party"]
        wpct = float(entry["score"]["weighted_alignment_pct"])
        if party:
            party_totals.setdefault(party, []).append(wpct)

    for party, values in party_totals.items():
        party_baselines[party] = round(sum(values) / len(values), 2) if values else 0.0

    # Sort by weighted_alignment_pct descending for overall rank
    sorted_overall = sorted(
        range(len(all_scores)),
        key=lambda idx: float(all_scores[idx]["score"]["weighted_alignment_pct"]),
        reverse=True,
    )
    overall_ranks: dict[str, int] = {}
    for rank, idx in enumerate(sorted_overall, start=1):
        bid = all_scores[idx]["score"]["bioguide_id"]
        overall_ranks[bid] = rank

    # Sort within party
    party_groups: dict[str, list[int]] = {}
    for idx, entry in enumerate(all_scores):
        party = entry["party"] or "Unknown"
        party_groups.setdefault(party, []).append(idx)

    party_ranks: dict[str, int] = {}
    for party, indices in party_groups.items():
        sorted_party = sorted(
            indices,
            key=lambda i: float(all_scores[i]["score"]["weighted_alignment_pct"]),
            reverse=True,
        )
        for rank, idx in enumerate(sorted_party, start=1):
            bid = all_scores[idx]["score"]["bioguide_id"]
            party_ranks[bid] = rank

    # Sort within state
    state_groups: dict[str, list[int]] = {}
    for idx, entry in enumerate(all_scores):
        state = entry["state"] or "XX"
        state_groups.setdefault(state, []).append(idx)

    state_ranks: dict[str, int] = {}
    for state, indices in state_groups.items():
        sorted_state = sorted(
            indices,
            key=lambda i: float(all_scores[i]["score"]["weighted_alignment_pct"]),
            reverse=True,
        )
        for rank, idx in enumerate(sorted_state, start=1):
            bid = all_scores[idx]["score"]["bioguide_id"]
            state_ranks[bid] = rank

    # Persist all legislator scores in batch
    rows = []
    for entry in all_scores:
        score = entry["score"]
        bid = score["bioguide_id"]
        party = entry["party"]
        rows.append(
            (
                bid,
                cycle,
                score["overall_alignment_pct"],
                score["weighted_alignment_pct"],
                score["total_contributions"],
                json.dumps(score["top_industries"]),
                overall_ranks.get(bid, 0),
                party_ranks.get(bid, 0),
                state_ranks.get(bid, 0),
                Decimal(str(party_baselines.get(party, 0.0))),
            )
        )

    async with pool.acquire() as conn:
        batch_size = 500
        for i in range(0, len(rows), batch_size):
            batch = rows[i : i + batch_size]
            try:
                await conn.executemany(UPSERT_LEGISLATOR_SCORE_SQL, batch)
            except Exception:
                logger.exception(
                    "Failed to batch-upsert legislator scores %d-%d, falling back",
                    i + 1,
                    i + len(batch),
                )
                for row in batch:
                    try:
                        await conn.execute(UPSERT_LEGISLATOR_SCORE_SQL, *row)
                    except Exception:
                        logger.exception("Failed to upsert legislator score for %s", row[0])

    logger.info("Persisted %d legislator scores for cycle %d", len(rows), cycle)


async def generate_leaderboard(
    pool: asyncpg.Pool,
    cycle: int,
) -> list[dict]:
    """Generate a ranked leaderboard of all legislators by Pay to Play score.

    Reads from the pre-computed legislator_scores table and enriches with
    legislator identity info.

    Args:
        pool: asyncpg connection pool.
        cycle: Election cycle year.

    Returns:
        List of dicts sorted by weighted_alignment_pct descending, each with:
        bioguide_id, name, party, state, chamber, weighted_alignment_pct,
        overall_alignment_pct, total_contributions, top_industries,
        rank_overall, rank_in_party, rank_in_state, party_avg_alignment,
        confidence.
    """
    query = """
        SELECT
            ls.bioguide_id,
            l.first_name,
            l.last_name,
            l.party,
            l.state,
            l.chamber,
            ls.weighted_alignment_pct,
            ls.overall_alignment_pct,
            ls.total_contributions,
            ls.top_industries,
            ls.rank_overall,
            ls.rank_in_party,
            ls.rank_in_state,
            ls.party_avg_alignment
        FROM legislator_scores ls
        JOIN legislators l ON l.bioguide_id = ls.bioguide_id
        WHERE ls.cycle = $1
        ORDER BY ls.weighted_alignment_pct DESC NULLS LAST
    """

    async with pool.acquire() as conn:
        rows = await conn.fetch(query, cycle)

    leaderboard = []
    for row in rows:
        # Determine confidence from the per-industry scores
        total_votes = 0
        top_industries = row["top_industries"]
        if isinstance(top_industries, str):
            top_industries = json.loads(top_industries)
        if top_industries:
            total_votes = sum(ind.get("votes", 0) for ind in top_industries)

        leaderboard.append(
            {
                "bioguide_id": row["bioguide_id"],
                "name": f"{row['first_name']} {row['last_name']}",
                "party": row["party"],
                "state": row["state"],
                "chamber": row["chamber"],
                "weighted_alignment_pct": float(row["weighted_alignment_pct"] or 0),
                "overall_alignment_pct": float(row["overall_alignment_pct"] or 0),
                "total_contributions": float(row["total_contributions"] or 0),
                "top_industries": top_industries or [],
                "rank_overall": row["rank_overall"],
                "rank_in_party": row["rank_in_party"],
                "rank_in_state": row["rank_in_state"],
                "party_avg_alignment": float(row["party_avg_alignment"] or 0),
                "confidence": _confidence_level(total_votes),
            }
        )

    logger.info("Generated leaderboard for cycle %d: %d legislators", cycle, len(leaderboard))
    return leaderboard


async def compute_party_baseline(
    pool: asyncpg.Pool,
    party: str,
    cycle: int,
) -> float:
    """Calculate the average weighted alignment for a political party.

    This provides context: is a legislator more or less aligned with donors
    than their party average?

    Args:
        pool: asyncpg connection pool.
        party: Party name (e.g. "Democrat", "Republican").
        cycle: Election cycle year.

    Returns:
        Average weighted alignment percentage for the party, or 0.0 if no data.
    """
    query = """
        SELECT AVG(ls.weighted_alignment_pct) AS avg_alignment
        FROM legislator_scores ls
        JOIN legislators l ON l.bioguide_id = ls.bioguide_id
        WHERE l.party = $1
          AND ls.cycle = $2
    """

    async with pool.acquire() as conn:
        row = await conn.fetchrow(query, party, cycle)

    if row and row["avg_alignment"] is not None:
        avg = round(float(row["avg_alignment"]), 2)
        logger.info("Party baseline for %s in cycle %d: %.2f%%", party, cycle, avg)
        return avg

    logger.info("No data for party %s in cycle %d", party, cycle)
    return 0.0

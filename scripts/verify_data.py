#!/usr/bin/env python3
"""Data verification script for SPONSORED.

Picks known legislators and traces the full data chain:
  money -> industry -> bill -> vote -> alignment

Outputs a human-readable report to verify data linkage is correct.
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncpg
from app.config import DATABASE_URL

# Well-known legislators to verify
VERIFY_LEGISLATORS = [
    ("M000355", "Mitch McConnell"),
    ("P000197", "Nancy Pelosi"),
    ("S000033", "Bernie Sanders"),
    ("C001098", "Ted Cruz"),
    ("W000817", "Elizabeth Warren"),
]


async def verify():
    pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=3)

    print("=" * 70)
    print("SPONSORED Data Verification Report")
    print("=" * 70)

    # Overall stats
    stats = await pool.fetchrow("""
        SELECT
            (SELECT COUNT(*) FROM legislators) as legislators,
            (SELECT COUNT(*) FROM legislators WHERE in_office) as in_office,
            (SELECT COUNT(*) FROM contributions) as contributions,
            (SELECT COUNT(*) FROM industries) as industries,
            (SELECT COUNT(*) FROM bills) as bills,
            (SELECT COUNT(*) FROM roll_call_votes) as votes,
            (SELECT COUNT(*) FROM member_votes) as member_votes,
            (SELECT COUNT(*) FROM lobbying_filings) as lobbying,
            (SELECT COUNT(*) FROM lobbying_bills) as lobby_bills,
            (SELECT COUNT(*) FROM pay_to_play_scores) as ptp_scores,
            (SELECT COUNT(*) FROM legislator_scores) as leg_scores
    """)

    print("\nDatabase Statistics:")
    print(f"  Legislators:      {stats['legislators']:>10,}")
    print(f"  In Office:        {stats['in_office']:>10,}")
    print(f"  Contributions:    {stats['contributions']:>10,}")
    print(f"  Industries:       {stats['industries']:>10,}")
    print(f"  Bills:            {stats['bills']:>10,}")
    print(f"  Roll Call Votes:  {stats['votes']:>10,}")
    print(f"  Member Votes:     {stats['member_votes']:>10,}")
    print(f"  Lobbying Filings: {stats['lobbying']:>10,}")
    print(f"  Lobbying Bills:   {stats['lobby_bills']:>10,}")
    print(f"  PtP Scores:       {stats['ptp_scores']:>10,}")
    print(f"  Legislator Scores:{stats['leg_scores']:>10,}")

    # Check each verification legislator
    for bioguide_id, expected_name in VERIFY_LEGISLATORS:
        print(f"\n{'=' * 70}")
        await verify_legislator(pool, bioguide_id, expected_name)

    # Data quality checks
    print(f"\n{'=' * 70}")
    print("\nData Quality Checks:")

    # Check for orphaned contributions (no matching legislator)
    orphaned = await pool.fetchval("""
        SELECT COUNT(*) FROM contributions c
        WHERE c.recipient_bioguide_id IS NOT NULL
        AND NOT EXISTS (
            SELECT 1 FROM legislators l
            WHERE l.bioguide_id = c.recipient_bioguide_id
        )
    """)
    status = "PASS" if orphaned == 0 else f"WARN ({orphaned:,} orphaned)"
    print(f"  Contribution->Legislator linkage:  {status}")

    # Check for votes without bills
    orphaned_votes = await pool.fetchval("""
        SELECT COUNT(*) FROM roll_call_votes v
        WHERE v.bill_id IS NOT NULL
        AND NOT EXISTS (
            SELECT 1 FROM bills b WHERE b.bill_id = v.bill_id
        )
    """)
    status = "PASS" if orphaned_votes == 0 else f"WARN ({orphaned_votes:,} orphaned)"
    print(f"  Vote->Bill linkage:                {status}")

    # Check for member_votes without legislators
    orphaned_mv = await pool.fetchval("""
        SELECT COUNT(*) FROM member_votes mv
        WHERE NOT EXISTS (
            SELECT 1 FROM legislators l
            WHERE l.bioguide_id = mv.bioguide_id
        )
    """)
    status = "PASS" if orphaned_mv == 0 else f"WARN ({orphaned_mv:,} orphaned)"
    print(f"  MemberVote->Legislator linkage:    {status}")

    # Check industry code coverage
    uncoded = await pool.fetchval("""
        SELECT COUNT(*) FROM contributions
        WHERE crp_industry_code IS NOT NULL
        AND NOT EXISTS (
            SELECT 1 FROM industries i
            WHERE i.code = contributions.crp_industry_code
        )
    """)
    status = "PASS" if uncoded == 0 else f"WARN ({uncoded:,} unknown codes)"
    print(f"  Contribution->Industry linkage:    {status}")

    await pool.close()
    print(f"\n{'=' * 70}")
    print("Verification complete.")


async def verify_legislator(
    pool: asyncpg.Pool, bioguide_id: str, expected_name: str
):
    """Verify data chain for a single legislator."""
    leg = await pool.fetchrow(
        "SELECT * FROM legislators WHERE bioguide_id = $1",
        bioguide_id,
    )

    if not leg:
        print(f"\n{expected_name} ({bioguide_id}): NOT FOUND in database")
        return

    name = f"{leg['first_name']} {leg['last_name']}"
    print(f"\n{name} ({bioguide_id})")
    print(f"  Party: {leg['party']}, State: {leg['state']}, "
          f"Chamber: {leg['chamber']}, In Office: {leg['in_office']}")
    print(f"  OpenSecrets ID: {leg['opensecrets_id']}")
    print(f"  FEC IDs: {leg['fec_ids']}")

    # Contributions
    contrib_stats = await pool.fetchrow("""
        SELECT
            COUNT(*) as count,
            COALESCE(SUM(amount), 0) as total,
            COUNT(DISTINCT crp_industry_code) as industries
        FROM contributions
        WHERE recipient_bioguide_id = $1
    """, bioguide_id)

    print(f"\n  Contributions: {contrib_stats['count']:,} records, "
          f"${contrib_stats['total']:,.2f} total, "
          f"{contrib_stats['industries']} industries")

    # Top industries
    top_industries = await pool.fetch("""
        SELECT i.name, SUM(c.amount) as total
        FROM contributions c
        JOIN industries i ON c.crp_industry_code = i.code
        WHERE c.recipient_bioguide_id = $1
        GROUP BY i.code, i.name
        ORDER BY total DESC
        LIMIT 5
    """, bioguide_id)

    if top_industries:
        print("  Top Industries:")
        for ind in top_industries:
            print(f"    - {ind['name']}: ${ind['total']:,.2f}")

    # Votes
    vote_count = await pool.fetchval("""
        SELECT COUNT(*) FROM member_votes
        WHERE bioguide_id = $1
    """, bioguide_id)
    print(f"\n  Votes recorded: {vote_count:,}")

    # Pay to Play score
    score = await pool.fetchrow("""
        SELECT * FROM legislator_scores
        WHERE bioguide_id = $1
        ORDER BY cycle DESC LIMIT 1
    """, bioguide_id)

    if score:
        print(f"\n  Pay to Play Score (cycle {score['cycle']}):")
        print(f"    Overall alignment: {score['overall_alignment_pct']}%")
        print(f"    Weighted alignment: {score['weighted_alignment_pct']}%")
        print(f"    Total contributions: ${score['total_contributions']:,.2f}")
        print(f"    Rank overall: #{score['rank_overall']}")
        print(f"    Rank in party: #{score['rank_in_party']}")
    else:
        print("\n  Pay to Play Score: NOT COMPUTED")


if __name__ == "__main__":
    asyncio.run(verify())

#!/usr/bin/env python3
"""Fetch member vote positions for existing roll call votes.

The vote sync discovered 251 roll calls but never populated
member_votes (individual Yea/Nay positions). This script fetches
positions from Senate XML and House GitHub JSON.
"""

import asyncio
import logging
import sys
import xml.etree.ElementTree as ET

import asyncpg
import httpx

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

DB_URL = "postgresql://sponsored:sponsored_pwd_change_me@localhost:5433/sponsored"

SENATE_XML = (
    "https://www.senate.gov/legislative/LIS/roll_call_votes"
    "/vote{congress}{session}/vote_{congress}_{session}_{vote_number}.xml"
)
# New format uses single-digit session: vote1191 not vote11901
SENATE_XML_NEW = (
    "https://www.senate.gov/legislative/LIS/roll_call_votes"
    "/vote{congress}{session}/vote_{congress}_{session}_{vote_number}.xml"
)

HOUSE_JSON = (
    "https://raw.githubusercontent.com/unitedstates/congress/main"
    "/data/{congress}/votes/{year}/h{vote_number}/data.json"
)

HOUSE_CLERK_XML = "https://clerk.house.gov/evs/{year}/roll{vote_number}.xml"


async def main():
    conn = await asyncpg.connect(DB_URL)

    # Get known bioguide IDs
    known_bios = set(
        r["bioguide_id"]
        for r in await conn.fetch("SELECT bioguide_id FROM legislators")
    )
    logger.info("Known legislators: %d", len(known_bios))

    # Get all roll call votes that have NO member positions yet
    votes = await conn.fetch("""
        SELECT v.vote_id, v.chamber, v.congress, v.session, v.vote_number, v.date
        FROM roll_call_votes v
        LEFT JOIN member_votes mv ON v.vote_id = mv.vote_id
        WHERE mv.vote_id IS NULL
        ORDER BY v.date DESC NULLS LAST
    """)
    logger.info("Votes needing positions: %d", len(votes))

    stats = {"senate_ok": 0, "house_ok": 0, "positions": 0, "errors": 0}

    async with httpx.AsyncClient(timeout=20) as client:
        for vote in votes:
            vid = vote["vote_id"]
            chamber = vote["chamber"]
            congress = vote["congress"] or 119
            session_num = vote["session"] or "1"
            vote_number = vote["vote_number"]
            vote_date = vote["date"]

            if not vote_number:
                continue

            try:
                if chamber == "senate":
                    positions = await _fetch_senate(
                        client, congress, int(session_num), vote_number
                    )
                    if positions:
                        stats["senate_ok"] += 1
                else:
                    year = vote_date.year if vote_date else 2025
                    positions = await _fetch_house(
                        client, congress, year, vote_number
                    )
                    if positions:
                        stats["house_ok"] += 1

                if positions:
                    count = await _save_positions(conn, vid, positions, known_bios)
                    stats["positions"] += count

            except Exception as e:
                logger.debug("Error fetching %s: %s", vid, e)
                stats["errors"] += 1

            # Rate limit: ~2 requests per second
            await asyncio.sleep(0.5)

            if (stats["senate_ok"] + stats["house_ok"]) % 20 == 0:
                logger.info("Progress: %s", stats)

    await conn.close()
    logger.info("DONE: %s", stats)


async def _fetch_senate(
    client: httpx.AsyncClient, congress: int, session: int, vote_number: int
) -> list[dict] | None:
    # Try new format first (single digit session: vote1191)
    url = SENATE_XML.format(
        congress=congress,
        session=session,
        vote_number=str(vote_number).zfill(5),
    )
    try:
        resp = await client.get(url)
        if resp.status_code != 200:
            return None
        root = ET.fromstring(resp.text)
        members_el = root.find("members")
        if members_el is None:
            return None

        positions = []
        for m in members_el.findall("member"):
            bio = (m.findtext("bioguide_id") or "").strip()
            vote_cast = (m.findtext("vote_cast") or "").strip()
            if bio and vote_cast:
                pos_map = {
                    "Yea": "Yea", "Nay": "Nay",
                    "Not Voting": "Not Voting", "Present": "Present",
                    "Guilty": "Yea", "Not Guilty": "Nay",
                }
                positions.append({
                    "bioguide_id": bio,
                    "position": pos_map.get(vote_cast, "Not Voting"),
                })
        return positions
    except Exception:
        return None


async def _fetch_house(
    client: httpx.AsyncClient, congress: int, year: int, vote_number: int
) -> list[dict] | None:
    # Try House Clerk XML first (always available)
    url = HOUSE_CLERK_XML.format(year=year, vote_number=str(vote_number).zfill(3))
    try:
        resp = await client.get(url, follow_redirects=True)
        if resp.status_code == 200 and "xml" in resp.headers.get("content-type", ""):
            return _parse_house_clerk_xml(resp.text)
    except Exception:
        pass

    # Fallback: GitHub JSON
    url = HOUSE_JSON.format(congress=congress, year=year, vote_number=vote_number)
    try:
        resp = await client.get(url)
        if resp.status_code != 200:
            return None
        data = resp.json()
        votes_map = data.get("votes", {})
        positions = []
        for pos_name in ("Yea", "Nay", "Not Voting", "Present"):
            for entry in votes_map.get(pos_name, []):
                if isinstance(entry, str):
                    positions.append({"bioguide_id": entry, "position": pos_name})
                elif isinstance(entry, dict):
                    bid = entry.get("id") or entry.get("bioguide_id", "")
                    if bid:
                        positions.append({"bioguide_id": bid, "position": pos_name})
        return positions
    except Exception:
        return None


def _parse_house_clerk_xml(xml_text: str) -> list[dict]:
    """Parse House Clerk roll call XML for member positions."""
    root = ET.fromstring(xml_text)
    positions = []
    vote_data = root.find("vote-data")
    if vote_data is None:
        return []
    for recorded_vote in vote_data.findall("recorded-vote"):
        legislator = recorded_vote.find("legislator")
        vote_el = recorded_vote.find("vote")
        if legislator is not None and vote_el is not None:
            bio_id = legislator.get("name-id", "").strip()
            vote_cast = (vote_el.text or "").strip()
            if bio_id and vote_cast:
                pos_map = {
                    "Yea": "Yea", "Aye": "Yea",
                    "Nay": "Nay", "No": "Nay",
                    "Not Voting": "Not Voting",
                    "Present": "Present",
                }
                positions.append({
                    "bioguide_id": bio_id,
                    "position": pos_map.get(vote_cast, "Not Voting"),
                })
    return positions


async def _save_positions(
    conn: asyncpg.Connection, vote_id: str, positions: list[dict], known: set
) -> int:
    rows = [
        (vote_id, p["bioguide_id"], p["position"])
        for p in positions
        if p["bioguide_id"] in known
    ]
    if not rows:
        return 0
    await conn.executemany(
        """
        INSERT INTO member_votes (vote_id, bioguide_id, position)
        VALUES ($1, $2, $3)
        ON CONFLICT (vote_id, bioguide_id) DO UPDATE SET position = EXCLUDED.position
        """,
        rows,
    )
    return len(rows)


if __name__ == "__main__":
    asyncio.run(main())

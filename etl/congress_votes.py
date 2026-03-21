"""Congress votes sync ETL -- bills and roll call votes from Congress.gov API.

Fetches bill metadata, subjects, and roll call vote records from the
Congress.gov API (v3), Senate XML vote pages, and the unitedstates/congress
GitHub scraper JSON format.  Writes to the bills, roll_call_votes, and
member_votes tables.
"""

from __future__ import annotations

import asyncio
import logging
import xml.etree.ElementTree as ET
from datetime import date, datetime
from typing import Any

import asyncpg
import httpx

from app.config import CONGRESS_API_KEY, CONGRESS_BASE_URL

logger = logging.getLogger(__name__)

# Congress.gov allows 250 per page max.
PAGE_LIMIT = 250

# Backoff settings for rate-limit retries.
MAX_RETRIES = 5
INITIAL_BACKOFF = 1.0  # seconds

# Senate roll-call XML base
SENATE_VOTE_XML_URL = (
    "https://www.senate.gov/legislative/LIS/roll_call_votes"
    "/vote{congress}{session}/vote_{congress}_{session}_{vote_number}.xml"
)


# ------------------------------------------------------------------
# HTTP helpers
# ------------------------------------------------------------------


def _auth_params() -> dict[str, str]:
    """Return auth query params for Congress.gov API."""
    return {"api_key": CONGRESS_API_KEY, "format": "json"}


async def _get_with_backoff(
    client: httpx.AsyncClient,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    retries: int = MAX_RETRIES,
) -> dict | str:
    """GET with exponential backoff on 429 / 5xx.

    Returns parsed JSON dict for JSON responses, raw text for XML.
    """
    merged = {**_auth_params(), **(params or {})}
    backoff = INITIAL_BACKOFF

    for attempt in range(retries + 1):
        try:
            resp = await client.get(url, params=merged, timeout=30.0)
        except (httpx.ConnectError, httpx.ReadTimeout) as exc:
            if attempt == retries:
                raise
            logger.warning(
                "Request to %s failed (%s), retry %d/%d",
                url, exc, attempt + 1, retries,
            )
            await asyncio.sleep(backoff)
            backoff *= 2
            continue

        if resp.status_code == 200:
            content_type = resp.headers.get("content-type", "")
            if "json" in content_type or url.endswith("json"):
                return resp.json()
            return resp.text

        if resp.status_code in (429, 500, 502, 503, 504):
            if attempt == retries:
                resp.raise_for_status()
            retry_after = resp.headers.get("Retry-After")
            wait = float(retry_after) if retry_after else backoff
            logger.warning(
                "HTTP %d from %s, retry in %.1fs (%d/%d)",
                resp.status_code, url, wait, attempt + 1, retries,
            )
            await asyncio.sleep(wait)
            backoff *= 2
            continue

        # Non-retryable error
        resp.raise_for_status()

    # Should never reach here, but just in case.
    raise RuntimeError(f"Exhausted retries for {url}")


async def _paginate_all(
    client: httpx.AsyncClient,
    url: str,
    result_key: str,
    *,
    params: dict[str, Any] | None = None,
    limit: int = PAGE_LIMIT,
) -> list[dict]:
    """Paginate through a Congress.gov list endpoint.

    Congress.gov uses offset-based pagination with ?offset=N&limit=M.
    The response body has a ``pagination`` dict with ``count`` (total).
    """
    items: list[dict] = []
    offset = 0
    extra = {**(params or {}), "limit": limit}

    while True:
        extra["offset"] = offset
        data = await _get_with_backoff(client, url, params=extra)
        batch = data.get(result_key, [])
        if not batch:
            break
        items.extend(batch)
        pagination = data.get("pagination", {})
        total = pagination.get("count")
        offset += len(batch)
        logger.debug(
            "Paginated %s: fetched %d / %s", url, offset, total or "?"
        )
        if total is not None and offset >= total:
            break

    return items


# ------------------------------------------------------------------
# Bill sync
# ------------------------------------------------------------------


def _make_bill_id(bill_type: str, number: int, congress: int) -> str:
    """Build canonical bill_id like 'hr1234-119'."""
    return f"{bill_type.lower()}{number}-{congress}"


def _parse_date(val: str | None) -> date | None:
    """Parse an ISO-ish date string from Congress.gov."""
    if not val:
        return None
    # Congress.gov sometimes returns "2025-01-03T00:00:00Z" or "2025-01-03"
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(val[:len("2025-01-03T00:00:00Z")], fmt).date()
        except ValueError:
            continue
    return None


async def fetch_bill_subjects(
    client: httpx.AsyncClient,
    congress: int,
    bill_type: str,
    number: int,
) -> list[str]:
    """Get subject tags for a specific bill from Congress.gov.

    Returns a list of subject name strings.
    """
    url = (
        f"{CONGRESS_BASE_URL}/bill/{congress}"
        f"/{bill_type.lower()}/{number}/subjects"
    )
    try:
        data = await _get_with_backoff(client, url)
    except httpx.HTTPStatusError as exc:
        logger.warning("Failed to fetch subjects for %s%d-%d: %s",
                        bill_type, number, congress, exc)
        return []

    subjects_section = data.get("subjects", {})
    legislative_subjects = subjects_section.get("legislativeSubjects", [])
    return [s["name"] for s in legislative_subjects if "name" in s]


async def _fetch_bill_detail(
    client: httpx.AsyncClient,
    congress: int,
    bill_type: str,
    number: int,
) -> dict | None:
    """Fetch full bill detail including policy area."""
    url = (
        f"{CONGRESS_BASE_URL}/bill/{congress}"
        f"/{bill_type.lower()}/{number}"
    )
    try:
        data = await _get_with_backoff(client, url)
        return data.get("bill", data)
    except httpx.HTTPStatusError as exc:
        logger.warning("Failed to fetch detail for %s%d-%d: %s",
                        bill_type, number, congress, exc)
        return None


async def _upsert_bill(conn: asyncpg.Connection, bill: dict) -> None:
    """Upsert a single bill row."""
    await conn.execute(
        """
        INSERT INTO bills (
            bill_id, congress, bill_type, number, title, short_title,
            subjects, policy_area, latest_action, latest_action_date,
            sponsor_bioguide_id, introduced_date, updated_at
        ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,NOW())
        ON CONFLICT (bill_id) DO UPDATE SET
            title = EXCLUDED.title,
            short_title = EXCLUDED.short_title,
            subjects = EXCLUDED.subjects,
            policy_area = EXCLUDED.policy_area,
            latest_action = EXCLUDED.latest_action,
            latest_action_date = EXCLUDED.latest_action_date,
            sponsor_bioguide_id = EXCLUDED.sponsor_bioguide_id,
            updated_at = NOW()
        """,
        bill["bill_id"],
        bill["congress"],
        bill["bill_type"],
        bill["number"],
        bill["title"],
        bill.get("short_title"),
        bill.get("subjects", []),
        bill.get("policy_area"),
        bill.get("latest_action"),
        bill.get("latest_action_date"),
        bill.get("sponsor_bioguide_id"),
        bill.get("introduced_date"),
    )


async def sync_bills(
    pool: asyncpg.Pool,
    congress: int = 119,
) -> dict:
    """Sync all bills for a congress from Congress.gov.

    Returns a stats dict with counts of bills processed, inserted, etc.
    """
    stats: dict[str, int] = {
        "bills_fetched": 0,
        "bills_upserted": 0,
        "errors": 0,
    }

    async with httpx.AsyncClient() as client:
        url = f"{CONGRESS_BASE_URL}/bill/{congress}"
        bill_summaries = await _paginate_all(client, url, "bills")
        stats["bills_fetched"] = len(bill_summaries)
        logger.info("Fetched %d bill summaries for congress %d",
                     len(bill_summaries), congress)

        async with pool.acquire() as conn:
            for summary in bill_summaries:
                try:
                    bill_type = summary.get("type", "").lower()
                    number = summary.get("number")
                    if not bill_type or number is None:
                        stats["errors"] += 1
                        continue
                    number = int(number)
                    bill_id = _make_bill_id(bill_type, number, congress)

                    # Fetch full detail for policy area and sponsor
                    detail = await _fetch_bill_detail(
                        client, congress, bill_type, number
                    )

                    # Fetch subjects
                    subjects = await fetch_bill_subjects(
                        client, congress, bill_type, number
                    )

                    # Extract latest action
                    latest_action_data = (detail or {}).get("latestAction", {})
                    latest_action_text = latest_action_data.get("text")
                    latest_action_date = _parse_date(
                        latest_action_data.get("actionDate")
                    )

                    # Extract sponsor bioguide ID
                    sponsors = (detail or {}).get("sponsors", [])
                    sponsor_bioguide = None
                    if sponsors:
                        sponsor_bioguide = sponsors[0].get("bioguideId")

                    # Extract policy area
                    policy_area_data = (detail or {}).get("policyArea", {})
                    policy_area = policy_area_data.get("name") if policy_area_data else None

                    # Extract title -- prefer short title
                    title = summary.get("title") or (detail or {}).get("title")
                    short_title = (detail or {}).get("shortTitle")

                    introduced = _parse_date(
                        summary.get("introducedDate")
                        or (detail or {}).get("introducedDate")
                    )

                    row = {
                        "bill_id": bill_id,
                        "congress": congress,
                        "bill_type": bill_type,
                        "number": number,
                        "title": title,
                        "short_title": short_title,
                        "subjects": subjects,
                        "policy_area": policy_area,
                        "latest_action": latest_action_text,
                        "latest_action_date": latest_action_date,
                        "sponsor_bioguide_id": sponsor_bioguide,
                        "introduced_date": introduced,
                    }

                    await _upsert_bill(conn, row)
                    stats["bills_upserted"] += 1

                except Exception:
                    logger.exception("Error syncing bill %s", summary)
                    stats["errors"] += 1

    logger.info("sync_bills complete: %s", stats)
    return stats


# ------------------------------------------------------------------
# Vote sync -- Senate XML parsing
# ------------------------------------------------------------------


async def parse_senate_vote_xml(xml_text: str) -> dict:
    """Parse Senate roll-call vote XML into structured data.

    Expected XML structure (abbreviated):
    <roll_call_vote>
      <congress>119</congress>
      <session>1</session>
      <vote_number>123</vote_number>
      <vote_date>January 3, 2025, ...</vote_date>
      <vote_question_text>On the Nomination</vote_question_text>
      <vote_result_text>Confirmed</vote_result_text>
      <vote_title>some description</vote_title>
      <document>
        <document_type>PN</document_type>
        <document_congress>119</document_congress>
        <document_number>1</document_number>
      </document>
      <count>
        <yeas>55</yeas>
        <nays>42</nays>
        <absent>3</absent>
      </count>
      <members>
        <member>
          <member_full>Smith, John</member_full>
          <lis_member_id>S001</lis_member_id>
          <bioguide_id>S000001</bioguide_id>
          <party>R</party>
          <state>TX</state>
          <vote_cast>Yea</vote_cast>
        </member>
        ...
      </members>
    </roll_call_vote>

    Returns a dict with keys: congress, session, vote_number, date,
    question, result, description, yes_count, no_count, not_voting_count,
    members (list of {bioguide_id, position}).
    """
    root = ET.fromstring(xml_text)

    congress = int(root.findtext("congress", "0"))
    session = root.findtext("session", "1")
    vote_number = int(root.findtext("vote_number", "0"))

    # Parse date -- Senate XML uses verbose format like "January 3, 2025, 02:15 PM"
    raw_date = root.findtext("vote_date", "")
    vote_date = _parse_senate_date(raw_date)

    question = root.findtext("vote_question_text", "")
    result = root.findtext("vote_result_text", "")
    description = root.findtext("vote_title", "")

    count_el = root.find("count")
    yes_count = int(count_el.findtext("yeas", "0")) if count_el is not None else 0
    no_count = int(count_el.findtext("nays", "0")) if count_el is not None else 0
    absent = int(count_el.findtext("absent", "0")) if count_el is not None else 0

    # Map Senate vote_cast values to canonical positions
    position_map = {
        "Yea": "Yea",
        "Nay": "Nay",
        "Not Voting": "Not Voting",
        "Present": "Present",
        # Senate XML sometimes uses "Guilty"/"Not Guilty" for impeachment
        "Guilty": "Yea",
        "Not Guilty": "Nay",
    }

    members_list: list[dict[str, str]] = []
    members_el = root.find("members")
    if members_el is not None:
        for member_el in members_el.findall("member"):
            bioguide = member_el.findtext("bioguide_id", "").strip()
            vote_cast = member_el.findtext("vote_cast", "").strip()
            if bioguide and vote_cast:
                position = position_map.get(vote_cast, "Not Voting")
                members_list.append({
                    "bioguide_id": bioguide,
                    "position": position,
                })

    # Also try to extract a linked bill from the <document> element
    bill_id = None
    doc_el = root.find("document")
    if doc_el is not None:
        doc_type = (doc_el.findtext("document_type", "") or "").strip().lower()
        doc_number = doc_el.findtext("document_number", "")
        doc_congress = doc_el.findtext("document_congress", "")
        if doc_type and doc_number and doc_congress:
            # Map Senate document types to bill type prefixes
            type_map = {"hr": "hr", "s": "s", "hjres": "hjres",
                        "sjres": "sjres", "hconres": "hconres",
                        "sconres": "sconres", "hres": "hres", "sres": "sres"}
            if doc_type in type_map:
                try:
                    bill_id = _make_bill_id(
                        doc_type, int(doc_number), int(doc_congress)
                    )
                except (ValueError, TypeError):
                    pass

    return {
        "congress": congress,
        "session": str(session),
        "vote_number": vote_number,
        "date": vote_date,
        "question": question,
        "result": result,
        "description": description,
        "yes_count": yes_count,
        "no_count": no_count,
        "not_voting_count": absent,
        "members": members_list,
        "bill_id": bill_id,
    }


def _parse_senate_date(raw: str) -> date | None:
    """Parse Senate vote date strings.

    Formats seen:
      - "January 3, 2025, 02:15 PM"
      - "January  3, 2025"
      - "01/03/2025"
    """
    if not raw:
        return None
    raw = raw.strip()
    # Try common formats
    for fmt in (
        "%B %d, %Y, %I:%M %p",
        "%B %d, %Y",
        "%B  %d, %Y",  # double-space
        "%m/%d/%Y",
    ):
        try:
            return datetime.strptime(raw.split(",")[0:3] and raw, fmt).date()
        except ValueError:
            continue
    # Last resort: try to pull a YYYY-MM-DD substring
    import re
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", raw)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    logger.warning("Could not parse Senate date: %r", raw)
    return None


# ------------------------------------------------------------------
# Vote sync -- House JSON (unitedstates/congress format)
# ------------------------------------------------------------------


def _parse_house_vote_json(data: dict) -> dict:
    """Parse a House vote in unitedstates/congress JSON format.

    Expected input:
    {
      "vote_id": "h123-119.2025",
      "chamber": "house",
      "congress": 119,
      "session": "2025",
      "number": 123,
      "question": "On Passage",
      "result": "Passed",
      "date": "2025-01-15",
      "bill": {"type": "hr", "number": 1234, "congress": 119},
      "votes": {
        "Yea": ["A000055", "B001230"],
        "Nay": ["C001078"],
        "Not Voting": ["D000096"],
        "Present": []
      }
    }
    """
    votes_map = data.get("votes", {})

    members: list[dict[str, str]] = []
    for position in ("Yea", "Nay", "Not Voting", "Present"):
        for bioguide in votes_map.get(position, []):
            if isinstance(bioguide, str):
                members.append({
                    "bioguide_id": bioguide,
                    "position": position,
                })
            elif isinstance(bioguide, dict):
                # Some formats nest: {"id": "A000055", "display_name": "..."}
                bid = bioguide.get("id") or bioguide.get("bioguide_id", "")
                if bid:
                    members.append({"bioguide_id": bid, "position": position})

    yes_count = len(votes_map.get("Yea", []))
    no_count = len(votes_map.get("Nay", []))
    not_voting_count = len(votes_map.get("Not Voting", []))

    bill_id = None
    bill_info = data.get("bill")
    if bill_info:
        try:
            bill_id = _make_bill_id(
                bill_info["type"],
                int(bill_info["number"]),
                int(bill_info.get("congress", data.get("congress", 0))),
            )
        except (KeyError, ValueError, TypeError):
            pass

    vote_date = _parse_date(data.get("date"))

    return {
        "vote_id": data.get("vote_id", ""),
        "bill_id": bill_id,
        "chamber": "house",
        "congress": data.get("congress"),
        "session": str(data.get("session", "")),
        "vote_number": data.get("number"),
        "date": vote_date,
        "question": data.get("question", ""),
        "result": data.get("result", ""),
        "description": data.get("description", ""),
        "yes_count": yes_count,
        "no_count": no_count,
        "not_voting_count": not_voting_count,
        "members": members,
    }


# ------------------------------------------------------------------
# Extracting vote references from bill actions
# ------------------------------------------------------------------


async def _fetch_bill_actions(
    client: httpx.AsyncClient,
    congress: int,
    bill_type: str,
    number: int,
) -> list[dict]:
    """Fetch the actions list for a bill.  Actions may reference roll-call votes."""
    url = (
        f"{CONGRESS_BASE_URL}/bill/{congress}"
        f"/{bill_type.lower()}/{number}/actions"
    )
    try:
        data = await _get_with_backoff(client, url)
        return data.get("actions", [])
    except httpx.HTTPStatusError:
        return []


def _extract_vote_refs(
    actions: list[dict],
    congress: int,
    bill_type: str,
    number: int,
) -> list[dict]:
    """Extract roll-call vote references from bill actions.

    Congress.gov action records may have a ``recordedVotes`` list with
    entries like:
      {
        "chamber": "House",
        "congress": 119,
        "date": "2025-02-10T...",
        "rollNumber": 45,
        "sessionNumber": 1,
        "url": "https://clerk.house.gov/..."
      }
    """
    refs: list[dict] = []
    bill_id = _make_bill_id(bill_type, number, congress)
    for action in actions:
        for rv in action.get("recordedVotes", []):
            chamber_raw = (rv.get("chamber") or "").lower()
            chamber = "house" if "house" in chamber_raw else "senate"
            prefix = "h" if chamber == "house" else "s"
            roll_number = rv.get("rollNumber")
            session_number = rv.get("sessionNumber", 1)
            vote_date = _parse_date(rv.get("date"))
            year = vote_date.year if vote_date else ""
            vote_id = f"{prefix}{roll_number}-{congress}.{year}"
            refs.append({
                "vote_id": vote_id,
                "bill_id": bill_id,
                "chamber": chamber,
                "congress": congress,
                "session": str(session_number),
                "vote_number": roll_number,
                "date": vote_date,
                "url": rv.get("url"),
            })
    return refs


# ------------------------------------------------------------------
# DB upsert helpers for votes
# ------------------------------------------------------------------


async def _upsert_vote(conn: asyncpg.Connection, vote: dict) -> None:
    """Upsert a roll_call_votes row.

    If bill_id references a bill not yet in the bills table, set it to NULL
    to avoid FK violation.
    """
    # Check FK -- only link bill_id if it exists in the bills table
    bill_id = vote.get("bill_id")
    if bill_id:
        exists = await conn.fetchval(
            "SELECT 1 FROM bills WHERE bill_id = $1", bill_id
        )
        if not exists:
            bill_id = None

    await conn.execute(
        """
        INSERT INTO roll_call_votes (
            vote_id, bill_id, chamber, congress, session, vote_number,
            date, question, result, yes_count, no_count,
            not_voting_count, description
        ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13)
        ON CONFLICT (vote_id) DO UPDATE SET
            bill_id = COALESCE(EXCLUDED.bill_id, roll_call_votes.bill_id),
            question = EXCLUDED.question,
            result = EXCLUDED.result,
            yes_count = EXCLUDED.yes_count,
            no_count = EXCLUDED.no_count,
            not_voting_count = EXCLUDED.not_voting_count,
            description = EXCLUDED.description
        """,
        vote["vote_id"],
        bill_id,
        vote["chamber"],
        vote.get("congress"),
        vote.get("session"),
        vote.get("vote_number"),
        vote.get("date"),
        vote.get("question", ""),
        vote.get("result", ""),
        vote.get("yes_count", 0),
        vote.get("no_count", 0),
        vote.get("not_voting_count", 0),
        vote.get("description", ""),
    )


async def _upsert_member_votes(
    conn: asyncpg.Connection,
    vote_id: str,
    members: list[dict[str, str]],
) -> int:
    """Bulk-upsert member vote positions.  Returns count inserted."""
    if not members:
        return 0

    # Filter to only bioguide_ids that exist in the legislators table,
    # to avoid FK violations.
    bioguide_ids = [m["bioguide_id"] for m in members]
    known = await conn.fetch(
        "SELECT bioguide_id FROM legislators WHERE bioguide_id = ANY($1::text[])",
        bioguide_ids,
    )
    known_set = {r["bioguide_id"] for r in known}

    rows: list[tuple[str, str, str]] = []
    for m in members:
        if m["bioguide_id"] in known_set:
            rows.append((vote_id, m["bioguide_id"], m["position"]))

    if not rows:
        return 0

    # Use a batch statement for efficiency
    await conn.executemany(
        """
        INSERT INTO member_votes (vote_id, bioguide_id, position)
        VALUES ($1, $2, $3)
        ON CONFLICT (vote_id, bioguide_id) DO UPDATE SET
            position = EXCLUDED.position
        """,
        rows,
    )
    return len(rows)


# ------------------------------------------------------------------
# Senate vote fetching
# ------------------------------------------------------------------


async def _fetch_senate_vote(
    client: httpx.AsyncClient,
    congress: int,
    session: int,
    vote_number: int,
) -> dict | None:
    """Fetch and parse a single Senate roll-call vote XML."""
    url = SENATE_VOTE_XML_URL.format(
        congress=congress,
        session=str(session).zfill(2),
        vote_number=str(vote_number).zfill(5),
    )
    try:
        xml_text = await _get_with_backoff(
            client, url, params={}  # No API key needed for senate.gov
        )
        if isinstance(xml_text, dict):
            # Shouldn't happen for XML but guard against it
            return None
        parsed = await parse_senate_vote_xml(xml_text)
        year = parsed["date"].year if parsed.get("date") else datetime.now().year
        parsed["vote_id"] = f"s{vote_number}-{congress}.{year}"
        parsed["chamber"] = "senate"
        return parsed
    except Exception:
        logger.debug(
            "Senate vote %d/%d/%d not found or parse error",
            congress, session, vote_number,
        )
        return None


# ------------------------------------------------------------------
# House vote fetching via unitedstates/congress JSON
# ------------------------------------------------------------------


async def _fetch_house_vote_json(
    client: httpx.AsyncClient,
    congress: int,
    year: int,
    vote_number: int,
) -> dict | None:
    """Fetch a House vote from the unitedstates/congress GitHub data.

    The scraped data lives at:
    https://raw.githubusercontent.com/unitedstates/congress/main/
      data/{congress}/votes/{year}/h{vote_number}/data.json
    """
    url = (
        f"https://raw.githubusercontent.com/unitedstates/congress/main"
        f"/data/{congress}/votes/{year}/h{vote_number}/data.json"
    )
    try:
        resp = await client.get(url, timeout=15.0)
        if resp.status_code != 200:
            return None
        data = resp.json()
        # Normalise into our format
        data.setdefault("vote_id", f"h{vote_number}-{congress}.{year}")
        data.setdefault("congress", congress)
        data.setdefault("number", vote_number)
        data.setdefault("chamber", "house")
        return _parse_house_vote_json(data)
    except Exception:
        logger.debug(
            "House vote %d/%d/%d not found or parse error",
            congress, year, vote_number,
        )
        return None


# ------------------------------------------------------------------
# Main sync_votes -- discovers votes via bill actions, then fetches
# ------------------------------------------------------------------


async def sync_votes(
    pool: asyncpg.Pool,
    congress: int = 119,
) -> dict:
    """Sync roll-call votes and member positions for a congress.

    Strategy:
    1. Read all synced bills for this congress from the DB.
    2. For each bill, fetch actions from Congress.gov to discover
       roll-call vote references (with chamber, roll number, session).
    3. For Senate votes, fetch the XML from senate.gov.
    4. For House votes, attempt the unitedstates/congress GitHub JSON.
    5. Upsert vote records and member positions.

    Returns stats dict.
    """
    stats: dict[str, int] = {
        "vote_refs_found": 0,
        "senate_votes_synced": 0,
        "house_votes_synced": 0,
        "member_positions_saved": 0,
        "errors": 0,
    }

    async with httpx.AsyncClient() as client:
        # Gather all bills for this congress from DB
        async with pool.acquire() as conn:
            bills = await conn.fetch(
                "SELECT bill_id, bill_type, number FROM bills WHERE congress = $1",
                congress,
            )

        logger.info("Discovering votes from %d bills in congress %d",
                     len(bills), congress)

        # Collect all vote references from bill actions
        all_vote_refs: dict[str, dict] = {}  # keyed by vote_id to deduplicate
        for bill_row in bills:
            bill_type = bill_row["bill_type"]
            number = bill_row["number"]
            actions = await _fetch_bill_actions(
                client, congress, bill_type, number
            )
            refs = _extract_vote_refs(actions, congress, bill_type, number)
            for ref in refs:
                vid = ref["vote_id"]
                if vid not in all_vote_refs:
                    all_vote_refs[vid] = ref

        stats["vote_refs_found"] = len(all_vote_refs)
        logger.info("Found %d unique vote references", len(all_vote_refs))

        # Fetch and persist each vote
        async with pool.acquire() as conn:
            for vote_ref in all_vote_refs.values():
                try:
                    chamber = vote_ref["chamber"]
                    roll_num = vote_ref["vote_number"]
                    session_num = int(vote_ref.get("session") or 1)
                    vote_year = (
                        vote_ref["date"].year
                        if vote_ref.get("date")
                        else datetime.now().year
                    )

                    parsed: dict | None = None

                    if chamber == "senate":
                        parsed = await _fetch_senate_vote(
                            client, congress, session_num, roll_num
                        )
                        if parsed:
                            # Carry over the bill_id from the ref
                            parsed.setdefault("bill_id", vote_ref.get("bill_id"))
                            stats["senate_votes_synced"] += 1
                    else:
                        parsed = await _fetch_house_vote_json(
                            client, congress, vote_year, roll_num
                        )
                        if parsed:
                            parsed.setdefault("bill_id", vote_ref.get("bill_id"))
                            stats["house_votes_synced"] += 1

                    if parsed:
                        await _upsert_vote(conn, parsed)
                        member_count = await _upsert_member_votes(
                            conn,
                            parsed["vote_id"],
                            parsed.get("members", []),
                        )
                        stats["member_positions_saved"] += member_count
                    else:
                        # Even if we can't fetch the full vote, record the
                        # skeleton from the action reference
                        skeleton = {
                            "vote_id": vote_ref["vote_id"],
                            "bill_id": vote_ref.get("bill_id"),
                            "chamber": chamber,
                            "congress": congress,
                            "session": vote_ref.get("session"),
                            "vote_number": roll_num,
                            "date": vote_ref.get("date"),
                            "question": "",
                            "result": "",
                            "yes_count": 0,
                            "no_count": 0,
                            "not_voting_count": 0,
                            "description": "",
                        }
                        await _upsert_vote(conn, skeleton)

                except Exception:
                    logger.exception(
                        "Error syncing vote %s", vote_ref.get("vote_id")
                    )
                    stats["errors"] += 1

    logger.info("sync_votes complete: %s", stats)
    return stats


# ------------------------------------------------------------------
# Bulk ingest helpers (for loading pre-scraped JSON files)
# ------------------------------------------------------------------


async def ingest_house_votes_json(
    pool: asyncpg.Pool,
    vote_data_list: list[dict],
) -> dict:
    """Ingest a batch of House votes from unitedstates/congress JSON format.

    Each item in vote_data_list should match the schema described in
    _parse_house_vote_json.

    Returns stats dict.
    """
    stats = {"votes_upserted": 0, "member_positions_saved": 0, "errors": 0}
    async with pool.acquire() as conn:
        for raw in vote_data_list:
            try:
                parsed = _parse_house_vote_json(raw)
                await _upsert_vote(conn, parsed)
                member_count = await _upsert_member_votes(
                    conn, parsed["vote_id"], parsed.get("members", [])
                )
                stats["votes_upserted"] += 1
                stats["member_positions_saved"] += member_count
            except Exception:
                logger.exception("Error ingesting house vote %s",
                                 raw.get("vote_id"))
                stats["errors"] += 1
    return stats


# ------------------------------------------------------------------
# ETL tracking
# ------------------------------------------------------------------


async def _record_etl_run(
    pool: asyncpg.Pool,
    source: str,
    status: str,
    records: int,
    error: str | None = None,
) -> None:
    """Insert an etl_runs tracking row."""
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO etl_runs (source, completed_at, status, records_processed, error_message)
            VALUES ($1, NOW(), $2, $3, $4)
            """,
            source,
            status,
            records,
            error,
        )


# ------------------------------------------------------------------
# Full sync orchestration
# ------------------------------------------------------------------


async def run_full_sync(
    pool: asyncpg.Pool,
    congress: int = 119,
) -> dict:
    """Orchestrate a full Congress votes sync.

    Runs bill sync first (to populate the bills table), then vote sync
    (which discovers votes from bill actions and fetches member positions).

    Returns combined stats dict.
    """
    combined: dict[str, Any] = {
        "congress": congress,
        "bills": {},
        "votes": {},
        "status": "completed",
    }

    try:
        logger.info("Starting full Congress sync for congress %d", congress)

        bill_stats = await sync_bills(pool, congress)
        combined["bills"] = bill_stats

        vote_stats = await sync_votes(pool, congress)
        combined["votes"] = vote_stats

        total_records = (
            bill_stats.get("bills_upserted", 0)
            + vote_stats.get("senate_votes_synced", 0)
            + vote_stats.get("house_votes_synced", 0)
            + vote_stats.get("member_positions_saved", 0)
        )
        await _record_etl_run(
            pool, "congress_votes", "completed", total_records
        )

    except Exception as exc:
        logger.exception("Full Congress sync failed")
        combined["status"] = "failed"
        combined["error"] = str(exc)
        await _record_etl_run(
            pool, "congress_votes", "failed", 0, str(exc)
        )

    logger.info("run_full_sync finished: status=%s", combined["status"])
    return combined

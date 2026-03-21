"""Identity resolver ETL -- syncs congress-legislators YAML into the legislators table.

Downloads current and historical legislator records from the unitedstates/congress-legislators
GitHub repository, parses them, and upserts into PostgreSQL via asyncpg.
"""

import datetime
import logging
from typing import Any

import asyncpg
import httpx
import yaml

from app.config import LEGISLATORS_HISTORICAL_URL, LEGISLATORS_YAML_URL

logger = logging.getLogger(__name__)

PHOTO_URL_TEMPLATE = (
    "https://bioguide.congress.gov/bioguide/photo/{first_letter}/{bioguide_id}.jpg"
)

UPSERT_SQL = """
    INSERT INTO legislators (
        bioguide_id, opensecrets_id, fec_ids, govtrack_id, votesmart_id,
        first_name, last_name, party, state, district, chamber,
        in_office, photo_url, birthday, gender,
        wikipedia_id, ballotpedia_id, updated_at
    ) VALUES (
        $1, $2, $3, $4, $5,
        $6, $7, $8, $9, $10, $11,
        $12, $13, $14, $15,
        $16, $17, NOW()
    )
    ON CONFLICT (bioguide_id) DO UPDATE SET
        opensecrets_id = EXCLUDED.opensecrets_id,
        fec_ids = EXCLUDED.fec_ids,
        govtrack_id = EXCLUDED.govtrack_id,
        votesmart_id = EXCLUDED.votesmart_id,
        first_name = EXCLUDED.first_name,
        last_name = EXCLUDED.last_name,
        party = EXCLUDED.party,
        state = EXCLUDED.state,
        district = EXCLUDED.district,
        chamber = EXCLUDED.chamber,
        in_office = EXCLUDED.in_office,
        photo_url = EXCLUDED.photo_url,
        birthday = EXCLUDED.birthday,
        gender = EXCLUDED.gender,
        wikipedia_id = EXCLUDED.wikipedia_id,
        ballotpedia_id = EXCLUDED.ballotpedia_id,
        updated_at = NOW()
"""


async def download_yaml(url: str) -> list[dict]:
    """Download and parse a YAML file from a URL.

    Args:
        url: URL to download the YAML file from.

    Returns:
        List of legislator record dicts parsed from the YAML.

    Raises:
        httpx.HTTPStatusError: If the download fails with a non-2xx status.
    """
    logger.info("Downloading YAML from %s", url)
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(url)
        response.raise_for_status()

    records = yaml.safe_load(response.text)
    if not isinstance(records, list):
        logger.error("Expected list from YAML, got %s", type(records).__name__)
        return []

    logger.info("Downloaded %d records from %s", len(records), url)
    return records


def parse_legislator(record: dict, is_current: bool) -> dict:
    """Parse a single YAML legislator record into a dict matching DB columns.

    Args:
        record: Raw dict from the congress-legislators YAML.
        is_current: True if from the current legislators file, False if historical.

    Returns:
        Dict with keys matching the legislators table columns.
    """
    ids: dict[str, Any] = record.get("id", {})
    name: dict[str, str] = record.get("name", {})
    bio: dict[str, str] = record.get("bio", {})
    terms: list[dict] = record.get("terms", [])

    bioguide_id: str = ids.get("bioguide", "")
    if not bioguide_id:
        raise ValueError(f"Record missing bioguide_id: {record}")

    # Extract IDs -- handle missing fields gracefully
    opensecrets_id: str | None = ids.get("opensecrets")
    fec_ids: list[str] = ids.get("fec", []) or []
    govtrack_id: int | None = ids.get("govtrack")
    votesmart_id: int | None = ids.get("votesmart")
    wikipedia_id: str | None = ids.get("wikipedia")
    ballotpedia_id: str | None = ids.get("ballotpedia")

    # Name
    first_name: str = name.get("first", "")
    last_name: str = name.get("last", "")

    # Bio
    birthday_str: str | None = bio.get("birthday")
    birthday: datetime.date | None = None
    if birthday_str:
        try:
            birthday = datetime.date.fromisoformat(birthday_str)
        except ValueError:
            logger.warning(
                "Invalid birthday format for %s: %s", bioguide_id, birthday_str
            )
    gender: str | None = bio.get("gender")

    # Most recent term determines party, state, district, chamber
    party: str | None = None
    state: str | None = None
    district: str | None = None
    chamber: str | None = None

    if terms:
        latest_term = terms[-1]
        party = latest_term.get("party")
        state = latest_term.get("state")

        # District can be an int (0 for at-large) or missing for senators
        raw_district = latest_term.get("district")
        district = str(raw_district) if raw_district is not None else None

        # Term type: "rep" -> house, "sen" -> senate
        term_type = latest_term.get("type", "")
        if term_type == "rep":
            chamber = "house"
        elif term_type == "sen":
            chamber = "senate"

    # Photo URL from bioguide
    photo_url = PHOTO_URL_TEMPLATE.format(
        first_letter=bioguide_id[0], bioguide_id=bioguide_id
    )

    return {
        "bioguide_id": bioguide_id,
        "opensecrets_id": opensecrets_id,
        "fec_ids": fec_ids,
        "govtrack_id": govtrack_id,
        "votesmart_id": votesmart_id,
        "first_name": first_name,
        "last_name": last_name,
        "party": party,
        "state": state,
        "district": district,
        "chamber": chamber,
        "in_office": is_current,
        "photo_url": photo_url,
        "birthday": birthday,
        "gender": gender,
        "wikipedia_id": wikipedia_id,
        "ballotpedia_id": ballotpedia_id,
    }


async def sync_legislators(pool: asyncpg.Pool) -> dict:
    """Download current and historical legislators, parse, and upsert into DB.

    Current legislators are processed first (in_office=True), then historical
    (in_office=False). If a bioguide_id appears in both files, the current
    record wins because it's processed first and the historical upsert will
    overwrite -- so we process historical first, then current to ensure
    current legislators end up with in_office=True.

    Args:
        pool: asyncpg connection pool.

    Returns:
        Stats dict with keys: current_count, historical_count, upserted,
        skipped, errors.
    """
    stats = {
        "current_count": 0,
        "historical_count": 0,
        "upserted": 0,
        "skipped": 0,
        "errors": 0,
    }

    # Download both files
    try:
        current_records = await download_yaml(LEGISLATORS_YAML_URL)
        stats["current_count"] = len(current_records)
    except Exception:
        logger.exception("Failed to download current legislators YAML")
        current_records = []

    try:
        historical_records = await download_yaml(LEGISLATORS_HISTORICAL_URL)
        stats["historical_count"] = len(historical_records)
    except Exception:
        logger.exception("Failed to download historical legislators YAML")
        historical_records = []

    if not current_records and not historical_records:
        logger.error("No legislator records downloaded, aborting sync")
        return stats

    # Parse all records -- historical first so current overwrites with in_office=True
    parsed: list[dict] = []

    for record in historical_records:
        try:
            parsed.append(parse_legislator(record, is_current=False))
        except (ValueError, KeyError) as exc:
            logger.warning("Skipping malformed historical record: %s", exc)
            stats["skipped"] += 1

    for record in current_records:
        try:
            parsed.append(parse_legislator(record, is_current=True))
        except (ValueError, KeyError) as exc:
            logger.warning("Skipping malformed current record: %s", exc)
            stats["skipped"] += 1

    logger.info(
        "Parsed %d legislators (%d current, %d historical)",
        len(parsed),
        stats["current_count"],
        stats["historical_count"],
    )

    # Deduplicate: if a bioguide_id appears in both files, keep the current one
    # Since historical is appended first and current second, later entries win
    seen: dict[str, dict] = {}
    for rec in parsed:
        seen[rec["bioguide_id"]] = rec
    deduplicated = list(seen.values())

    logger.info(
        "Deduplicated to %d unique legislators (%d duplicates removed)",
        len(deduplicated),
        len(parsed) - len(deduplicated),
    )

    # Batch upsert using executemany for efficiency
    batch_size = 500
    async with pool.acquire() as conn:
        for i in range(0, len(deduplicated), batch_size):
            batch = deduplicated[i : i + batch_size]
            rows = [
                (
                    rec["bioguide_id"],
                    rec["opensecrets_id"],
                    rec["fec_ids"],
                    rec["govtrack_id"],
                    rec["votesmart_id"],
                    rec["first_name"],
                    rec["last_name"],
                    rec["party"],
                    rec["state"],
                    rec["district"],
                    rec["chamber"],
                    rec["in_office"],
                    rec["photo_url"],
                    rec["birthday"],
                    rec["gender"],
                    rec["wikipedia_id"],
                    rec["ballotpedia_id"],
                )
                for rec in batch
            ]

            try:
                await conn.executemany(UPSERT_SQL, rows)
                stats["upserted"] += len(batch)
                logger.info(
                    "Upserted batch %d-%d (%d/%d)",
                    i + 1,
                    i + len(batch),
                    stats["upserted"],
                    len(deduplicated),
                )
            except Exception:
                logger.exception(
                    "Failed to upsert batch %d-%d, falling back to individual inserts",
                    i + 1,
                    i + len(batch),
                )
                # Fall back to individual inserts so one bad record doesn't
                # block the entire batch
                for row in rows:
                    try:
                        await conn.execute(UPSERT_SQL, *row)
                        stats["upserted"] += 1
                    except Exception:
                        logger.exception(
                            "Failed to upsert legislator %s", row[0]
                        )
                        stats["errors"] += 1

    logger.info(
        "Legislator sync complete: %d upserted, %d skipped, %d errors",
        stats["upserted"],
        stats["skipped"],
        stats["errors"],
    )
    return stats

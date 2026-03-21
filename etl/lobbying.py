"""Lobbying data ETL -- loads OpenSecrets lobbying bulk data.

OpenSecrets Lobbying tables:
- Lobbying registrations + expenditures by client, firm, issue
- LobbyBill: Specific bills that were lobbied on

This provides the critical link between industry money and specific legislation.
"""

import csv
import logging
from io import StringIO
from pathlib import Path

import asyncpg

logger = logging.getLogger(__name__)


async def load_lobbying_filings(
    pool: asyncpg.Pool, file_path: str
) -> dict:
    """Load lobbying filings from OpenSecrets bulk CSV.

    Expected CSV columns: Uniqid, Registrant, Isfirm, Client,
    Ultorg, Amount, Catcode, Source, Self, IncludeNSFS, Use,
    Ind, Year, Type, TypeLong, Affiliate
    """
    stats = {"inserted": 0, "skipped": 0, "errors": 0}
    path = Path(file_path)

    if not path.exists():
        logger.warning("Lobbying file not found: %s", file_path)
        return stats

    async with pool.acquire() as conn:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            batch = []

            for row in reader:
                try:
                    amount = parse_amount(row.get("Amount", "0"))
                    year = int(row.get("Year", 0)) if row.get("Year") else None
                    catcode = row.get("Catcode", "").strip() or None

                    record = (
                        row.get("Registrant", "").strip(),
                        row.get("Client", "").strip() or row.get("Ultorg", "").strip(),
                        catcode,
                        amount,
                        year,
                        row.get("TypeLong", "").strip() or None,
                    )
                    batch.append(record)

                    if len(batch) >= 1000:
                        inserted = await _insert_filings_batch(conn, batch)
                        stats["inserted"] += inserted
                        batch = []

                except Exception as e:
                    stats["errors"] += 1
                    if stats["errors"] <= 10:
                        logger.warning("Error parsing lobbying row: %s", e)

            # Insert remaining
            if batch:
                inserted = await _insert_filings_batch(conn, batch)
                stats["inserted"] += inserted

    logger.info(
        "Lobbying filings loaded: %d inserted, %d errors",
        stats["inserted"],
        stats["errors"],
    )
    return stats


async def _insert_filings_batch(
    conn: asyncpg.Connection, batch: list[tuple]
) -> int:
    """Insert a batch of lobbying filings."""
    result = await conn.executemany(
        """
        INSERT INTO lobbying_filings (
            registrant_name, client_name, crp_industry_code,
            amount, year, filing_type
        ) VALUES ($1, $2, $3, $4, $5, $6)
        """,
        batch,
    )
    return len(batch)


async def load_lobbying_bills(
    pool: asyncpg.Pool, file_path: str
) -> dict:
    """Load bill-level lobbying data from OpenSecrets LobbyBill CSV.

    Expected CSV columns: B_ID, SI_ID, CongNo, Bill_Name
    The SI_ID links to the lobbying filing via a separate issue table.

    For our purposes, we extract bill references and try to determine
    support/oppose from the specific_issues text.
    """
    stats = {"inserted": 0, "skipped": 0, "errors": 0}
    path = Path(file_path)

    if not path.exists():
        logger.warning("LobbyBill file not found: %s", file_path)
        return stats

    async with pool.acquire() as conn:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            batch = []

            for row in reader:
                try:
                    congress = int(row.get("CongNo", 0)) if row.get("CongNo") else None
                    bill_name = row.get("Bill_Name", "").strip()

                    if not bill_name or not congress:
                        stats["skipped"] += 1
                        continue

                    # Parse bill reference (e.g., "H.R.1234" -> "hr1234-119")
                    bill_id = parse_bill_reference(bill_name, congress)
                    if not bill_id:
                        stats["skipped"] += 1
                        continue

                    # Position is hard to determine from LobbyBill alone
                    # Default to 'unknown', can be enriched later
                    position = "unknown"

                    record = (bill_id, congress, position)
                    batch.append(record)

                    if len(batch) >= 1000:
                        inserted = await _insert_bills_batch(conn, batch)
                        stats["inserted"] += inserted
                        batch = []

                except Exception as e:
                    stats["errors"] += 1
                    if stats["errors"] <= 10:
                        logger.warning("Error parsing lobby bill row: %s", e)

            if batch:
                inserted = await _insert_bills_batch(conn, batch)
                stats["inserted"] += inserted

    logger.info(
        "Lobbying bills loaded: %d inserted, %d skipped, %d errors",
        stats["inserted"],
        stats["skipped"],
        stats["errors"],
    )
    return stats


async def _insert_bills_batch(
    conn: asyncpg.Connection, batch: list[tuple]
) -> int:
    """Insert a batch of lobbying bill records.

    Note: filing_id is set to NULL here since we don't have the
    cross-reference in the LobbyBill table directly. A post-processing
    step can link filings to bills via the issue table.
    """
    await conn.executemany(
        """
        INSERT INTO lobbying_bills (bill_id, congress, position)
        VALUES ($1, $2, $3)
        ON CONFLICT DO NOTHING
        """,
        batch,
    )
    return len(batch)


def parse_bill_reference(bill_name: str, congress: int) -> str | None:
    """Parse bill reference string into our bill_id format.

    Examples:
        "H.R.1234" -> "hr1234-119"
        "S.567" -> "s567-119"
        "H.J.RES.100" -> "hjres100-119"
        "S.RES.42" -> "sres42-119"
    """
    import re

    bill_name = bill_name.strip().upper()

    patterns = [
        (r"H\.?R\.?\s*(\d+)", "hr"),
        (r"S\.?\s*(\d+)", "s"),
        (r"H\.?J\.?RES\.?\s*(\d+)", "hjres"),
        (r"S\.?J\.?RES\.?\s*(\d+)", "sjres"),
        (r"H\.?CON\.?RES\.?\s*(\d+)", "hconres"),
        (r"S\.?CON\.?RES\.?\s*(\d+)", "sconres"),
        (r"H\.?RES\.?\s*(\d+)", "hres"),
        (r"S\.?RES\.?\s*(\d+)", "sres"),
    ]

    for pattern, prefix in patterns:
        match = re.match(pattern, bill_name)
        if match:
            number = match.group(1)
            return f"{prefix}{number}-{congress}"

    return None


def parse_amount(amount_str: str) -> float:
    """Parse dollar amount string, handling commas and currency symbols."""
    if not amount_str:
        return 0.0
    cleaned = amount_str.replace("$", "").replace(",", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return 0.0

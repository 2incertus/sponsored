#!/usr/bin/env python3
"""Import FEC bulk data (PAC-to-candidate contributions) into SPONSORED database.

Reads the pipe-delimited itpas2.txt file and matches CAND_ID to legislators
via the fec_ids array column.

Usage:
    python3 scripts/import_fec_bulk.py /path/to/itpas2.txt
"""

import asyncio
import csv
import logging
import sys
from datetime import datetime
from pathlib import Path

import asyncpg

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)

DB_URL = "postgresql://sponsored:sponsored_pwd_change_me@localhost:5433/sponsored"

# PAS2 field indices (pipe-delimited)
CMTE_ID = 0       # donor PAC committee ID
AMNDT_IND = 1
RPT_TP = 2
TRANSACTION_PGI = 3
IMAGE_NUM = 4
TRANSACTION_TP = 5
ENTITY_TP = 6
NAME = 7          # recipient committee name
CITY = 8
STATE = 9
ZIP_CODE = 10
EMPLOYER = 11
OCCUPATION = 12
TRANSACTION_DT = 13
TRANSACTION_AMT = 14
OTHER_ID = 15     # other committee (sometimes donor)
CAND_ID = 16
TRAN_ID = 17
FILE_NUM = 18
MEMO_CD = 19
MEMO_TEXT = 20
SUB_ID = 21


def parse_fec_date(raw: str) -> datetime | None:
    """Parse FEC date format MMDDYYYY."""
    if not raw or len(raw) < 8:
        return None
    try:
        return datetime.strptime(raw[:8], "%m%d%Y")
    except ValueError:
        return None


async def main():
    if len(sys.argv) < 2:
        print("Usage: python3 import_fec_bulk.py <itpas2.txt>")
        sys.exit(1)

    filepath = Path(sys.argv[1])
    if not filepath.exists():
        print(f"File not found: {filepath}")
        sys.exit(1)

    conn = await asyncpg.connect(DB_URL)

    # Build FEC ID -> bioguide_id lookup
    rows = await conn.fetch(
        "SELECT bioguide_id, fec_ids FROM legislators WHERE fec_ids IS NOT NULL"
    )
    fec_to_bioguide = {}
    for row in rows:
        for fec_id in row["fec_ids"]:
            fec_to_bioguide[fec_id] = row["bioguide_id"]

    logger.info("Loaded %d FEC ID -> bioguide mappings", len(fec_to_bioguide))

    # Read and import
    stats = {"total": 0, "matched": 0, "inserted": 0, "skipped": 0, "errors": 0}
    batch = []
    batch_size = 1000

    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            stats["total"] += 1
            fields = line.strip().split("|")

            if len(fields) < 17:
                stats["skipped"] += 1
                continue

            cand_id = fields[CAND_ID].strip()
            bioguide_id = fec_to_bioguide.get(cand_id)

            if not bioguide_id:
                stats["skipped"] += 1
                continue

            stats["matched"] += 1

            try:
                amount = float(fields[TRANSACTION_AMT])
            except (ValueError, IndexError):
                stats["errors"] += 1
                continue

            dt = parse_fec_date(fields[TRANSACTION_DT])
            pac_name = fields[NAME].strip() if len(fields) > NAME else ""
            cmte_id = fields[CMTE_ID].strip()
            tran_id = fields[TRAN_ID].strip() if len(fields) > TRAN_ID else ""
            sub_id = fields[SUB_ID].strip() if len(fields) > SUB_ID else ""
            txn_id = tran_id or sub_id or f"{cmte_id}-{cand_id}-{fields[TRANSACTION_DT]}-{amount}"

            batch.append((
                bioguide_id,      # recipient_bioguide_id
                pac_name,         # contributor_name (PAC name)
                cmte_id,          # contributor_employer (PAC committee ID)
                "",               # contributor_occupation
                amount,           # amount
                dt,               # date
                cand_id,          # recipient_fec_id
                cmte_id,          # committee_id
                "PAC",            # contribution_type
                2024,             # cycle
                txn_id,           # transaction_id
                False,            # is_individual
            ))

            if len(batch) >= batch_size:
                inserted = await _insert_batch(conn, batch)
                stats["inserted"] += inserted
                batch = []

                if stats["total"] % 50000 == 0:
                    logger.info(
                        "Progress: %d total, %d matched, %d inserted",
                        stats["total"], stats["matched"], stats["inserted"],
                    )

    # Final batch
    if batch:
        inserted = await _insert_batch(conn, batch)
        stats["inserted"] += inserted

    await conn.close()
    logger.info("Import complete: %s", stats)


async def _insert_batch(conn: asyncpg.Connection, batch: list) -> int:
    """Insert a batch of contributions using executemany."""
    try:
        await conn.executemany(
            """
            INSERT INTO contributions (
                recipient_bioguide_id, contributor_name, contributor_employer,
                contributor_occupation, amount, date,
                recipient_fec_id, committee_id,
                contribution_type, cycle, transaction_id, is_individual
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
            ON CONFLICT (transaction_id, cycle) DO NOTHING
            """,
            batch,
        )
        return len(batch)
    except Exception as e:
        logger.warning("Batch insert error: %s -- falling back to row-by-row", e)
        inserted = 0
        for row in batch:
            try:
                await conn.execute(
                    """
                    INSERT INTO contributions (
                        recipient_bioguide_id, contributor_name, contributor_employer,
                        contributor_occupation, amount, date,
                        recipient_fec_id, committee_id,
                        contribution_type, cycle, transaction_id, is_individual
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                    ON CONFLICT (transaction_id, cycle) DO NOTHING
                    """,
                    *row,
                )
                inserted += 1
            except Exception:
                pass
        return inserted


if __name__ == "__main__":
    asyncio.run(main())

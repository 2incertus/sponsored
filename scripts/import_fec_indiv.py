#!/usr/bin/env python3
"""Import FEC individual contributions (itcont.txt) into SPONSORED database.

Maps contributor employers to legislators via candidate-committee linkage.
This is the data that shows which companies/employers fund each politician.

Usage:
    python3 scripts/import_fec_indiv.py /path/to/itcont.txt [/path/to/ccl.txt]
"""

import asyncio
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

# itcont.txt field indices (pipe-delimited)
CMTE_ID = 0       # recipient committee
AMNDT_IND = 1
RPT_TP = 2
TRANSACTION_PGI = 3
IMAGE_NUM = 4
TRANSACTION_TP = 5
ENTITY_TP = 6
NAME = 7          # contributor name
CITY = 8
STATE = 9
ZIP_CODE = 10
EMPLOYER = 11
OCCUPATION = 12
TRANSACTION_DT = 13
TRANSACTION_AMT = 14
OTHER_ID = 15
TRAN_ID = 16
FILE_NUM = 17
MEMO_CD = 18
MEMO_TEXT = 19
SUB_ID = 20


def parse_fec_date(raw: str) -> datetime | None:
    if not raw or len(raw) < 8:
        return None
    try:
        return datetime.strptime(raw[:8], "%m%d%Y")
    except ValueError:
        return None


async def main():
    if len(sys.argv) < 2:
        print("Usage: python3 import_fec_indiv.py <itcont.txt> [ccl.txt]")
        sys.exit(1)

    filepath = Path(sys.argv[1])
    ccl_path = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    conn = await asyncpg.connect(DB_URL)

    # Build committee -> candidate -> bioguide lookup
    # Step 1: FEC candidate ID -> bioguide_id
    rows = await conn.fetch(
        "SELECT bioguide_id, fec_ids FROM legislators WHERE fec_ids IS NOT NULL"
    )
    fec_to_bioguide = {}
    for row in rows:
        for fec_id in row["fec_ids"]:
            fec_to_bioguide[fec_id] = row["bioguide_id"]

    logger.info("Loaded %d FEC candidate -> bioguide mappings", len(fec_to_bioguide))

    # Step 2: Committee -> candidate linkage from ccl.txt or DB
    cmte_to_cand = {}
    if ccl_path and ccl_path.exists():
        # CCL format: CAND_ID|CAND_ELECTION_YR|FEC_ELECTION_YR|CMTE_ID|CMTE_TP|CMTE_DSGN|LINKAGE_ID
        with open(ccl_path, "r", errors="replace") as f:
            for line in f:
                parts = line.strip().split("|")
                if len(parts) >= 4:
                    cand_id = parts[0].strip()
                    cmte_id = parts[3].strip()
                    if cand_id and cmte_id:
                        cmte_to_cand[cmte_id] = cand_id
        logger.info("Loaded %d committee -> candidate links from ccl.txt", len(cmte_to_cand))
    else:
        # Try to build from contributions we already have
        existing = await conn.fetch(
            "SELECT DISTINCT committee_id, recipient_fec_id FROM contributions WHERE committee_id IS NOT NULL AND recipient_fec_id IS NOT NULL"
        )
        for row in existing:
            cmte_to_cand[row["committee_id"]] = row["recipient_fec_id"]
        logger.info("Built %d committee -> candidate links from existing data", len(cmte_to_cand))

    # Combined lookup: committee_id -> bioguide_id
    cmte_to_bioguide = {}
    for cmte_id, cand_id in cmte_to_cand.items():
        bioguide = fec_to_bioguide.get(cand_id)
        if bioguide:
            cmte_to_bioguide[cmte_id] = bioguide

    logger.info(
        "Final lookup: %d committees map to known legislators", len(cmte_to_bioguide)
    )

    # Import
    stats = {"total": 0, "matched": 0, "inserted": 0, "skipped": 0, "errors": 0}
    batch = []
    batch_size = 2000

    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            stats["total"] += 1
            fields = line.strip().split("|")

            if len(fields) < 15:
                stats["skipped"] += 1
                continue

            cmte_id = fields[CMTE_ID].strip()
            bioguide_id = cmte_to_bioguide.get(cmte_id)

            if not bioguide_id:
                stats["skipped"] += 1
                continue

            stats["matched"] += 1

            try:
                amount = float(fields[TRANSACTION_AMT])
            except (ValueError, IndexError):
                stats["errors"] += 1
                continue

            # Skip refunds (negative) and tiny amounts
            if amount <= 0:
                stats["skipped"] += 1
                continue

            dt = parse_fec_date(fields[TRANSACTION_DT])
            name = fields[NAME].strip() if len(fields) > NAME else ""
            employer = fields[EMPLOYER].strip() if len(fields) > EMPLOYER else ""
            occupation = fields[OCCUPATION].strip() if len(fields) > OCCUPATION else ""
            state = fields[STATE].strip() if len(fields) > STATE else ""
            zip_code = fields[ZIP_CODE].strip()[:5] if len(fields) > ZIP_CODE else ""
            tran_id = fields[TRAN_ID].strip() if len(fields) > TRAN_ID else ""
            sub_id = fields[SUB_ID].strip() if len(fields) > SUB_ID else ""
            txn_id = tran_id or sub_id or f"indiv-{cmte_id}-{name}-{amount}-{fields[TRANSACTION_DT]}"

            batch.append((
                bioguide_id,     # recipient_bioguide_id
                name,            # contributor_name
                employer,        # contributor_employer
                occupation,      # contributor_occupation
                amount,          # amount
                dt,              # date
                None,            # recipient_fec_id (set from cmte lookup)
                cmte_id,         # committee_id
                "Individual",    # contribution_type
                2024,            # cycle
                txn_id,          # transaction_id
                True,            # is_individual
                state,           # state
                zip_code,        # zip_code
            ))

            if len(batch) >= batch_size:
                inserted = await _insert_batch(conn, batch)
                stats["inserted"] += inserted
                batch = []

                if stats["matched"] % 100000 == 0:
                    logger.info(
                        "Progress: %d total, %d matched, %d inserted, %d skipped",
                        stats["total"],
                        stats["matched"],
                        stats["inserted"],
                        stats["skipped"],
                    )

    if batch:
        inserted = await _insert_batch(conn, batch)
        stats["inserted"] += inserted

    await conn.close()
    logger.info("Import complete: %s", stats)


async def _insert_batch(conn: asyncpg.Connection, batch: list) -> int:
    try:
        await conn.executemany(
            """
            INSERT INTO contributions (
                recipient_bioguide_id, contributor_name, contributor_employer,
                contributor_occupation, amount, date,
                recipient_fec_id, committee_id,
                contribution_type, cycle, transaction_id, is_individual,
                state, zip_code
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
            ON CONFLICT (transaction_id, cycle) DO NOTHING
            """,
            batch,
        )
        return len(batch)
    except Exception as e:
        logger.warning("Batch error: %s -- row-by-row fallback", str(e)[:100])
        inserted = 0
        for row in batch:
            try:
                await conn.execute(
                    """
                    INSERT INTO contributions (
                        recipient_bioguide_id, contributor_name, contributor_employer,
                        contributor_occupation, amount, date,
                        recipient_fec_id, committee_id,
                        contribution_type, cycle, transaction_id, is_individual,
                        state, zip_code
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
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

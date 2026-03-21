#!/usr/bin/env python3
"""Manual ETL runner for SPONSORED.

Usage:
    python scripts/run_etl.py [command]

Commands:
    all         Run full ETL pipeline
    identity    Sync legislators from congress-legislators
    industry    Load CRP industry categories
    fec         Sync FEC contribution data
    votes       Sync Congress votes
    lobbying    Load lobbying data
    alignment   Calculate Pay to Play scores
    verify      Run data verification
"""

import asyncio
import logging
import sys
import time
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("etl-runner")


async def run_identity(pool):
    from etl.identity import sync_legislators
    return await sync_legislators(pool)


async def run_industry(pool):
    from etl.industry import download_and_load
    return await download_and_load(pool)


async def run_fec(pool):
    from etl.fec_sync import run_full_sync
    from app.config import SYNC_CYCLES
    return await run_full_sync(pool, SYNC_CYCLES)


async def run_votes(pool):
    from etl.congress_votes import run_full_sync
    return await run_full_sync(pool)


async def run_lobbying(pool, data_dir="/data"):
    from etl.lobbying import load_lobbying_filings, load_lobbying_bills

    results = {}
    lobbying_file = Path(data_dir) / "opensecrets" / "lobbying.csv"
    if lobbying_file.exists():
        results["filings"] = await load_lobbying_filings(pool, str(lobbying_file))

    lobby_bill_file = Path(data_dir) / "opensecrets" / "lobbybill.csv"
    if lobby_bill_file.exists():
        results["bills"] = await load_lobbying_bills(pool, str(lobby_bill_file))

    if not results:
        logger.warning(
            "No lobbying data files found in %s/opensecrets/. "
            "Download from OpenSecrets bulk data.",
            data_dir,
        )

    return results


async def run_alignment(pool):
    from etl.alignment import calculate_scores
    from app.config import CURRENT_CYCLE
    return await calculate_scores(pool, cycle=CURRENT_CYCLE)


async def run_verify():
    from scripts.verify_data import verify
    await verify()


async def main(command: str):
    import asyncpg
    from app.config import DATABASE_URL

    if command == "verify":
        await run_verify()
        return

    pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)

    # Initialize schema
    from app.db import init_db, _pool
    import app.db
    app.db._pool = pool
    await init_db()

    commands = {
        "identity": run_identity,
        "industry": run_industry,
        "fec": run_fec,
        "votes": run_votes,
        "alignment": run_alignment,
    }

    if command == "all":
        order = ["identity", "industry", "fec", "votes", "lobbying", "alignment"]
        for cmd in order:
            logger.info("Running: %s", cmd)
            start = time.time()
            try:
                if cmd == "lobbying":
                    result = await run_lobbying(pool)
                else:
                    result = await commands[cmd](pool)
                elapsed = time.time() - start
                logger.info("%s completed in %.1fs: %s", cmd, elapsed, result)
            except Exception:
                logger.exception("%s failed", cmd)

    elif command == "lobbying":
        result = await run_lobbying(pool)
        logger.info("Result: %s", result)

    elif command in commands:
        start = time.time()
        result = await commands[command](pool)
        elapsed = time.time() - start
        logger.info("Result (%s, %.1fs): %s", command, elapsed, result)

    else:
        print(f"Unknown command: {command}")
        print(__doc__)
        sys.exit(1)

    await pool.close()


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "all"
    asyncio.run(main(command))

"""SPONSORED -- Campaign Finance Transparency API."""

import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import LOG_LEVEL
from app.db import close_pool, init_db

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("sponsored")

scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown."""
    await init_db()
    logger.info("Database initialized")

    # Schedule nightly ETL at 3 AM
    scheduler.add_job(
        run_nightly_sync,
        "cron",
        hour=3,
        minute=0,
        id="nightly_sync",
        replace_existing=True,
    )
    # Schedule alignment recalculation at 5 AM (after ETL)
    scheduler.add_job(
        run_alignment_calc,
        "cron",
        hour=5,
        minute=0,
        id="alignment_calc",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("SPONSORED service started")

    yield

    scheduler.shutdown()
    await close_pool()
    logger.info("SPONSORED service stopped")


app = FastAPI(
    title="SPONSORED",
    description="Campaign finance transparency API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://sponsored.library.icu",
        "http://localhost:8941",
        "http://localhost:3000",
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# Import and include API routers
from app.api.legislators import router as legislators_router  # noqa: E402
from app.api.scores import router as scores_router  # noqa: E402

app.include_router(legislators_router, prefix="/api")
app.include_router(scores_router, prefix="/api")


@app.post("/api/sync/congress")
async def trigger_congress_sync():
    """Manually trigger Congress votes sync."""
    import asyncio

    from app.db import get_pool

    pool = await get_pool()

    async def _run():
        try:
            from etl.congress_votes import run_full_sync

            result = await run_full_sync(pool)
            logger.info("Manual Congress sync: %s", result)
        except Exception:
            logger.exception("Manual Congress sync failed")

    asyncio.create_task(_run())
    return {"status": "sync started", "note": "check logs for progress"}


@app.post("/api/sync/fec")
async def trigger_fec_sync():
    """Manually trigger FEC contributions sync."""
    import asyncio

    from app.db import get_pool

    pool = await get_pool()

    async def _run():
        try:
            from etl.fec_sync import run_full_sync

            result = await run_full_sync(pool)
            logger.info("Manual FEC sync: %s", result)
        except Exception:
            logger.exception("Manual FEC sync failed")

    asyncio.create_task(_run())
    return {"status": "sync started", "note": "check logs for progress"}


@app.post("/api/sync/all")
async def trigger_full_sync():
    """Manually trigger full nightly sync."""
    import asyncio

    asyncio.create_task(run_nightly_sync())
    return {"status": "full sync started", "note": "check logs for progress"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    from app.db import fetchval

    try:
        result = await fetchval("SELECT 1")
        db_ok = result == 1
    except Exception:
        db_ok = False

    return {
        "status": "ok" if db_ok else "degraded",
        "service": "sponsored",
        "database": "connected" if db_ok else "disconnected",
    }


@app.get("/api/stats")
async def stats():
    """Return data statistics."""
    from app.db import fetchrow

    row = await fetchrow("""
        SELECT
            (SELECT COUNT(*) FROM legislators) as legislators,
            (SELECT COUNT(*) FROM legislators WHERE in_office) as in_office,
            (SELECT COUNT(*) FROM contributions) as contributions,
            (SELECT COUNT(*) FROM bills) as bills,
            (SELECT COUNT(*) FROM roll_call_votes) as votes,
            (SELECT COUNT(*) FROM member_votes) as member_votes,
            (SELECT COUNT(*) FROM industries) as industries,
            (SELECT COUNT(*) FROM lobbying_filings) as lobbying_filings,
            (SELECT COUNT(*) FROM legislator_scores) as scored_legislators
    """)
    return dict(row) if row else {}


async def run_nightly_sync():
    """Run nightly data sync."""
    from app.db import get_pool

    logger.info("Starting nightly sync")
    pool = await get_pool()

    try:
        from etl.identity import sync_legislators

        result = await sync_legislators(pool)
        logger.info("Legislators sync: %s", result)
    except Exception:
        logger.exception("Legislators sync failed")

    try:
        from etl.fec_sync import run_full_sync as fec_sync

        result = await fec_sync(pool)
        logger.info("FEC sync: %s", result)
    except Exception:
        logger.exception("FEC sync failed")

    try:
        from etl.congress_votes import run_full_sync as votes_sync

        result = await votes_sync(pool)
        logger.info("Votes sync: %s", result)
    except Exception:
        logger.exception("Votes sync failed")

    logger.info("Nightly sync complete")


async def run_alignment_calc():
    """Recalculate alignment scores."""
    from app.config import CURRENT_CYCLE
    from app.db import get_pool

    logger.info("Starting alignment calculation")
    pool = await get_pool()

    try:
        from etl.alignment import calculate_scores

        result = await calculate_scores(pool, cycle=CURRENT_CYCLE)
        logger.info("Alignment calculation: %s", result)
    except Exception:
        logger.exception("Alignment calculation failed")

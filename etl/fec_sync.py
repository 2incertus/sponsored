"""OpenFEC API sync ETL module for campaign finance data.

Syncs Schedule A (contributions) and Schedule E (independent expenditures)
from the OpenFEC API using keyset pagination and rate limiting.
"""

import asyncio
import logging
import time
from collections.abc import AsyncGenerator
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

import asyncpg
import httpx

from app.config import FEC_API_KEY, FEC_BASE_URL, FEC_RATE_LIMIT, SYNC_CYCLES

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Rate limiter
# ---------------------------------------------------------------------------

class RateLimiter:
    """Sliding-window rate limiter for the OpenFEC API.

    Tracks request timestamps within the current hour window. When the limit
    is approached, sleeps until enough capacity is available.
    """

    def __init__(self, max_requests: int = FEC_RATE_LIMIT, window_seconds: int = 3600):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._semaphore = asyncio.Semaphore(max_requests)
        self._timestamps: list[float] = []
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Wait until a request slot is available within the rate window."""
        async with self._lock:
            now = time.monotonic()
            # Prune timestamps outside the window
            cutoff = now - self.window_seconds
            self._timestamps = [t for t in self._timestamps if t > cutoff]

            if len(self._timestamps) >= self.max_requests:
                # Sleep until the oldest request in the window expires
                sleep_for = self._timestamps[0] - cutoff
                if sleep_for > 0:
                    logger.warning(
                        "Rate limit approaching (%d/%d in window). "
                        "Sleeping %.1f seconds.",
                        len(self._timestamps),
                        self.max_requests,
                        sleep_for,
                    )
                    await asyncio.sleep(sleep_for)
                # Re-prune after sleeping
                now = time.monotonic()
                cutoff = now - self.window_seconds
                self._timestamps = [t for t in self._timestamps if t > cutoff]

            self._timestamps.append(now)

    @property
    def requests_remaining(self) -> int:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        active = sum(1 for t in self._timestamps if t > cutoff)
        return max(0, self.max_requests - active)


# Module-level rate limiter shared across all sync calls within a process.
_rate_limiter = RateLimiter()

# ---------------------------------------------------------------------------
# FEC ID -> bioguide_id lookup cache
# ---------------------------------------------------------------------------

async def _build_fec_to_bioguide(pool: asyncpg.Pool) -> dict[str, str]:
    """Build a dict mapping each FEC candidate ID to its bioguide_id.

    The legislators table stores fec_ids as a TEXT[] array, so we unnest
    the array to create one mapping entry per FEC ID.
    """
    rows = await pool.fetch(
        "SELECT bioguide_id, unnest(fec_ids) AS fec_id "
        "FROM legislators WHERE fec_ids IS NOT NULL"
    )
    lookup: dict[str, str] = {}
    for row in rows:
        fec_id = row["fec_id"]
        if fec_id:
            lookup[fec_id] = row["bioguide_id"]
    logger.info("Built FEC-to-bioguide lookup with %d entries", len(lookup))
    return lookup

# ---------------------------------------------------------------------------
# Incremental sync helpers
# ---------------------------------------------------------------------------

async def _get_last_sync_date(pool: asyncpg.Pool, source: str) -> date | None:
    """Return the completion timestamp of the most recent successful ETL run
    for the given source, or None if no prior run exists."""
    row = await pool.fetchrow(
        "SELECT completed_at FROM etl_runs "
        "WHERE source = $1 AND status = 'completed' "
        "ORDER BY completed_at DESC LIMIT 1",
        source,
    )
    if row and row["completed_at"]:
        return row["completed_at"].date()
    return None


async def _record_etl_start(pool: asyncpg.Pool, source: str) -> int:
    """Insert a new etl_runs row with status='running'. Return the row id."""
    return await pool.fetchval(
        "INSERT INTO etl_runs (source, status) "
        "VALUES ($1, 'running') RETURNING id",
        source,
    )


async def _record_etl_finish(
    pool: asyncpg.Pool,
    run_id: int,
    status: str,
    records: int,
    error: str | None = None,
) -> None:
    """Mark an ETL run as completed or failed."""
    await pool.execute(
        "UPDATE etl_runs SET completed_at = NOW(), status = $1, "
        "records_processed = $2, error_message = $3 WHERE id = $4",
        status,
        records,
        error,
        run_id,
    )

# ---------------------------------------------------------------------------
# Generic paginated fetcher (keyset pagination)
# ---------------------------------------------------------------------------

MAX_RETRIES = 3
RETRY_BACKOFF = [2.0, 5.0, 15.0]


async def fetch_paginated(
    client: httpx.AsyncClient,
    url: str,
    params: dict[str, Any],
) -> AsyncGenerator[dict, None]:
    """Fetch all pages from an OpenFEC endpoint using keyset pagination.

    OpenFEC responses include a ``pagination.last_indexes`` dict whose
    key/value pairs must be forwarded as query params to fetch the next page.
    When ``last_indexes`` is empty or the results list is empty, iteration
    stops.

    Yields one result dict at a time (each item from the ``results`` list).
    """
    page_params = dict(params)
    page_params.setdefault("per_page", 100)
    page_params.setdefault("api_key", FEC_API_KEY)
    pages_fetched = 0

    while True:
        await _rate_limiter.acquire()

        response: httpx.Response | None = None
        for attempt in range(MAX_RETRIES):
            try:
                response = await client.get(url, params=page_params, timeout=30.0)
                if response.status_code == 429:
                    wait = RETRY_BACKOFF[min(attempt, len(RETRY_BACKOFF) - 1)]
                    logger.warning("429 rate limited. Retrying in %.0fs.", wait)
                    await asyncio.sleep(wait)
                    await _rate_limiter.acquire()
                    continue
                if response.status_code >= 500:
                    wait = RETRY_BACKOFF[min(attempt, len(RETRY_BACKOFF) - 1)]
                    logger.warning(
                        "Server error %d from %s. Retrying in %.0fs.",
                        response.status_code,
                        url,
                        wait,
                    )
                    await asyncio.sleep(wait)
                    continue
                response.raise_for_status()
                break
            except httpx.TimeoutException:
                wait = RETRY_BACKOFF[min(attempt, len(RETRY_BACKOFF) - 1)]
                logger.warning("Timeout fetching %s. Retrying in %.0fs.", url, wait)
                await asyncio.sleep(wait)
            except httpx.HTTPStatusError:
                # Already logged above for 429/5xx; re-raise others
                raise
        else:
            # Exhausted retries
            logger.error("Failed to fetch %s after %d retries", url, MAX_RETRIES)
            return

        if response is None:
            return

        data = response.json()
        results = data.get("results", [])
        if not results:
            return

        for item in results:
            yield item

        pages_fetched += 1
        if pages_fetched % 50 == 0:
            logger.info(
                "Fetched %d pages from %s (%d requests remaining in window)",
                pages_fetched,
                url,
                _rate_limiter.requests_remaining,
            )

        # Keyset pagination: forward last_indexes as params for next page
        pagination = data.get("pagination", {})
        last_indexes = pagination.get("last_indexes") or {}
        if not last_indexes:
            return

        for key, value in last_indexes.items():
            page_params[key] = value

# ---------------------------------------------------------------------------
# Contribution type mapping
# ---------------------------------------------------------------------------

def _classify_contribution(record: dict) -> str:
    """Determine the contribution_type string from an API record."""
    entity_type = (record.get("entity_type") or "").upper()
    is_individual = record.get("is_individual", False)

    if is_individual:
        return "individual"
    if entity_type == "COM":
        return "pac"
    if entity_type == "PTY":
        return "party"
    return "other"


def _safe_decimal(value: Any) -> Decimal | None:
    """Safely convert a value to Decimal, returning None on failure."""
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None


def _safe_date(value: Any) -> date | None:
    """Parse a date string (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS) into a date."""
    if not value:
        return None
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None

# ---------------------------------------------------------------------------
# Schedule A: Contributions sync
# ---------------------------------------------------------------------------

_UPSERT_CONTRIBUTION = """
    INSERT INTO contributions (
        contributor_name, contributor_employer, contributor_occupation,
        amount, date, recipient_fec_id, recipient_bioguide_id,
        committee_id, contribution_type, cycle, transaction_id,
        is_individual, state, zip_code
    ) VALUES (
        $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14
    )
    ON CONFLICT DO NOTHING
"""

# We use a unique constraint on transaction_id + cycle for deduplication.
# The schema doesn't define one, so we first ensure it exists.
_ENSURE_TXN_UNIQUE = """
    DO $$ BEGIN
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint
            WHERE conname = 'uq_contributions_txn_cycle'
        ) THEN
            ALTER TABLE contributions
            ADD CONSTRAINT uq_contributions_txn_cycle
            UNIQUE (transaction_id, cycle);
        END IF;
    END $$;
"""


async def sync_contributions(
    pool: asyncpg.Pool,
    cycle: int = 2024,
) -> dict[str, Any]:
    """Sync Schedule A (itemized receipt) data for a given election cycle.

    Returns a stats dict with keys: cycle, records_inserted, records_skipped,
    pages_fetched, errors, duration_seconds.
    """
    source = f"fec_schedule_a_{cycle}"
    run_id = await _record_etl_start(pool, source)
    start = time.monotonic()

    # Ensure dedup constraint exists
    await pool.execute(_ENSURE_TXN_UNIQUE)

    # Build FEC -> bioguide lookup
    fec_to_bioguide = await _build_fec_to_bioguide(pool)

    # Determine incremental start date
    last_sync = await _get_last_sync_date(pool, source)
    logger.info(
        "Starting Schedule A sync for cycle %d (last sync: %s)",
        cycle,
        last_sync or "never",
    )

    url = f"{FEC_BASE_URL}/schedules/schedule_a/"
    params: dict[str, Any] = {
        "two_year_transaction_period": cycle,
        "sort": "contribution_receipt_date",
        "sort_hide_null": "true",
        "per_page": 100,
    }
    if last_sync:
        params["min_date"] = last_sync.isoformat()

    inserted = 0
    skipped = 0
    errors = 0

    try:
        async with httpx.AsyncClient(http2=True) as client:
            async for record in fetch_paginated(client, url, params):
                try:
                    txn_id = record.get("transaction_id") or record.get("sub_id")
                    if not txn_id:
                        skipped += 1
                        continue

                    amount = _safe_decimal(record.get("contribution_receipt_amount"))
                    if amount is None:
                        skipped += 1
                        continue

                    receipt_date = _safe_date(
                        record.get("contribution_receipt_date")
                    )
                    candidate_id = record.get("candidate_id") or ""
                    committee_id = record.get("committee_id") or ""
                    bioguide_id = fec_to_bioguide.get(candidate_id)
                    is_individual = bool(record.get("is_individual", False))
                    contribution_type = _classify_contribution(record)
                    contributor_state = record.get("contributor_state") or ""
                    zip_code = (record.get("contributor_zip") or "")[:5]

                    await pool.execute(
                        _UPSERT_CONTRIBUTION,
                        record.get("contributor_name"),
                        record.get("contributor_employer"),
                        record.get("contributor_occupation"),
                        amount,
                        receipt_date,
                        candidate_id or None,
                        bioguide_id,
                        committee_id or None,
                        contribution_type,
                        cycle,
                        str(txn_id),
                        is_individual,
                        contributor_state or None,
                        zip_code or None,
                    )
                    inserted += 1

                    if inserted % 5000 == 0:
                        logger.info(
                            "Schedule A cycle %d: %d inserted, %d skipped",
                            cycle,
                            inserted,
                            skipped,
                        )
                except Exception:
                    errors += 1
                    if errors <= 10:
                        logger.exception("Error processing Schedule A record")
                    elif errors == 11:
                        logger.error("Suppressing further record-level errors")

        await _record_etl_finish(pool, run_id, "completed", inserted)
    except Exception as exc:
        await _record_etl_finish(pool, run_id, "failed", inserted, str(exc))
        logger.exception("Schedule A sync failed for cycle %d", cycle)
        raise

    duration = time.monotonic() - start
    stats = {
        "cycle": cycle,
        "records_inserted": inserted,
        "records_skipped": skipped,
        "errors": errors,
        "duration_seconds": round(duration, 1),
    }
    logger.info("Schedule A sync complete: %s", stats)
    return stats

# ---------------------------------------------------------------------------
# Schedule E: Independent expenditures sync
# ---------------------------------------------------------------------------

_UPSERT_INDEPENDENT_EXPENDITURE = """
    INSERT INTO independent_expenditures (
        committee_id, committee_name, candidate_id, candidate_name,
        payee_name, expenditure_description, expenditure_amount,
        expenditure_date, support_oppose_indicator, cycle,
        transaction_id, state, bioguide_id
    ) VALUES (
        $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13
    )
    ON CONFLICT DO NOTHING
"""

_ENSURE_IE_TABLE = """
    CREATE TABLE IF NOT EXISTS independent_expenditures (
        id BIGSERIAL PRIMARY KEY,
        committee_id TEXT,
        committee_name TEXT,
        candidate_id TEXT,
        candidate_name TEXT,
        payee_name TEXT,
        expenditure_description TEXT,
        expenditure_amount DECIMAL(12, 2) NOT NULL,
        expenditure_date DATE,
        support_oppose_indicator TEXT CHECK (
            support_oppose_indicator IN ('S', 'O')
        ),
        cycle INTEGER,
        transaction_id TEXT,
        state TEXT,
        bioguide_id TEXT REFERENCES legislators(bioguide_id),
        CONSTRAINT uq_ie_txn_cycle UNIQUE (transaction_id, cycle)
    );
    CREATE INDEX IF NOT EXISTS idx_ie_candidate ON independent_expenditures(candidate_id);
    CREATE INDEX IF NOT EXISTS idx_ie_cycle ON independent_expenditures(cycle);
    CREATE INDEX IF NOT EXISTS idx_ie_date ON independent_expenditures(expenditure_date);
    CREATE INDEX IF NOT EXISTS idx_ie_bioguide ON independent_expenditures(bioguide_id);
    CREATE INDEX IF NOT EXISTS idx_ie_support_oppose
        ON independent_expenditures(support_oppose_indicator);
"""


async def sync_independent_expenditures(
    pool: asyncpg.Pool,
    cycle: int = 2024,
) -> dict[str, Any]:
    """Sync Schedule E (independent expenditure) data for a given cycle.

    Returns a stats dict with keys: cycle, records_inserted, records_skipped,
    errors, duration_seconds.
    """
    source = f"fec_schedule_e_{cycle}"
    run_id = await _record_etl_start(pool, source)
    start = time.monotonic()

    # Ensure the independent_expenditures table exists
    await pool.execute(_ENSURE_IE_TABLE)

    fec_to_bioguide = await _build_fec_to_bioguide(pool)

    last_sync = await _get_last_sync_date(pool, source)
    logger.info(
        "Starting Schedule E sync for cycle %d (last sync: %s)",
        cycle,
        last_sync or "never",
    )

    url = f"{FEC_BASE_URL}/schedules/schedule_e/"
    params: dict[str, Any] = {
        "cycle": cycle,
        "sort": "expenditure_date",
        "sort_hide_null": "true",
        "per_page": 100,
    }
    if last_sync:
        params["min_date"] = last_sync.isoformat()

    inserted = 0
    skipped = 0
    errors = 0

    try:
        async with httpx.AsyncClient(http2=True) as client:
            async for record in fetch_paginated(client, url, params):
                try:
                    txn_id = record.get("transaction_id") or record.get("sub_id")
                    if not txn_id:
                        skipped += 1
                        continue

                    amount = _safe_decimal(record.get("expenditure_amount"))
                    if amount is None:
                        skipped += 1
                        continue

                    exp_date = _safe_date(record.get("expenditure_date"))
                    candidate_id = record.get("candidate_id") or ""
                    bioguide_id = fec_to_bioguide.get(candidate_id)

                    # support_oppose_indicator: 'S' = support, 'O' = oppose
                    so_indicator = (
                        record.get("support_oppose_indicator") or ""
                    ).upper()
                    if so_indicator not in ("S", "O"):
                        so_indicator = None

                    await pool.execute(
                        _UPSERT_INDEPENDENT_EXPENDITURE,
                        record.get("committee_id"),
                        record.get("committee", {}).get("name")
                        if isinstance(record.get("committee"), dict)
                        else record.get("committee_name"),
                        candidate_id or None,
                        record.get("candidate_name"),
                        record.get("payee_name"),
                        record.get("expenditure_description"),
                        amount,
                        exp_date,
                        so_indicator,
                        cycle,
                        str(txn_id),
                        record.get("candidate_office_state"),
                        bioguide_id,
                    )
                    inserted += 1

                    if inserted % 5000 == 0:
                        logger.info(
                            "Schedule E cycle %d: %d inserted, %d skipped",
                            cycle,
                            inserted,
                            skipped,
                        )
                except Exception:
                    errors += 1
                    if errors <= 10:
                        logger.exception("Error processing Schedule E record")
                    elif errors == 11:
                        logger.error("Suppressing further record-level errors")

        await _record_etl_finish(pool, run_id, "completed", inserted)
    except Exception as exc:
        await _record_etl_finish(pool, run_id, "failed", inserted, str(exc))
        logger.exception("Schedule E sync failed for cycle %d", cycle)
        raise

    duration = time.monotonic() - start
    stats = {
        "cycle": cycle,
        "records_inserted": inserted,
        "records_skipped": skipped,
        "errors": errors,
        "duration_seconds": round(duration, 1),
    }
    logger.info("Schedule E sync complete: %s", stats)
    return stats

# ---------------------------------------------------------------------------
# Full sync orchestrator
# ---------------------------------------------------------------------------

async def run_full_sync(
    pool: asyncpg.Pool,
    cycles: list[int] | None = None,
) -> dict[str, Any]:
    """Orchestrate a full sync across multiple election cycles.

    Runs Schedule A and Schedule E syncs sequentially per cycle to stay
    within rate limits. Returns an aggregate stats dict.

    Args:
        pool: asyncpg connection pool.
        cycles: Election cycles to sync. Defaults to SYNC_CYCLES from config.

    Returns:
        Dict with per-cycle stats and totals.
    """
    if cycles is None:
        cycles = list(SYNC_CYCLES)

    logger.info("Starting full FEC sync for cycles: %s", cycles)
    start = time.monotonic()

    all_stats: dict[str, Any] = {
        "cycles": {},
        "totals": {
            "contributions_inserted": 0,
            "expenditures_inserted": 0,
            "errors": 0,
        },
    }

    for cycle in cycles:
        cycle_stats: dict[str, Any] = {}

        try:
            contrib_stats = await sync_contributions(pool, cycle)
            cycle_stats["schedule_a"] = contrib_stats
            all_stats["totals"]["contributions_inserted"] += contrib_stats[
                "records_inserted"
            ]
            all_stats["totals"]["errors"] += contrib_stats["errors"]
        except Exception:
            logger.exception("Schedule A sync failed for cycle %d", cycle)
            cycle_stats["schedule_a"] = {"error": "failed"}
            all_stats["totals"]["errors"] += 1

        try:
            ie_stats = await sync_independent_expenditures(pool, cycle)
            cycle_stats["schedule_e"] = ie_stats
            all_stats["totals"]["expenditures_inserted"] += ie_stats[
                "records_inserted"
            ]
            all_stats["totals"]["errors"] += ie_stats["errors"]
        except Exception:
            logger.exception("Schedule E sync failed for cycle %d", cycle)
            cycle_stats["schedule_e"] = {"error": "failed"}
            all_stats["totals"]["errors"] += 1

        all_stats["cycles"][cycle] = cycle_stats

    duration = time.monotonic() - start
    all_stats["totals"]["duration_seconds"] = round(duration, 1)
    logger.info("Full FEC sync complete: %s", all_stats["totals"])
    return all_stats

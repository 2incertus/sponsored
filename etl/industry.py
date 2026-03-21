"""Industry taxonomy ETL -- loads OpenSecrets CRP category codes into the industries table.

Parses the CRP_Categories.txt pipe-delimited file and builds the sector/industry
hierarchy used to classify contributions by industry.  Includes a SEED_INDUSTRIES
constant so the system can bootstrap without the full bulk file.
"""

import logging
from pathlib import Path

import asyncpg

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Seed data -- top-level sectors and major industries so the system works
# without the bulk CRP_Categories.txt download (which requires an OpenSecrets
# account).  ~13 sectors + ~80 major industry groups.
# ---------------------------------------------------------------------------
SEED_INDUSTRIES: list[dict] = [
    # ---- Sector A: Agribusiness ----
    {
        "code": "A",
        "name": "Agribusiness",
        "sector": "A",
        "sector_name": "Agribusiness",
        "parent_industry": None,
    },
    {
        "code": "A01",
        "name": "Crop Production & Basic Processing",
        "sector": "A",
        "sector_name": "Agribusiness",
        "parent_industry": "A",
    },
    {
        "code": "A02",
        "name": "Tobacco",
        "sector": "A",
        "sector_name": "Agribusiness",
        "parent_industry": "A",
    },
    {
        "code": "A04",
        "name": "Dairy",
        "sector": "A",
        "sector_name": "Agribusiness",
        "parent_industry": "A",
    },
    {
        "code": "A05",
        "name": "Poultry & Eggs",
        "sector": "A",
        "sector_name": "Agribusiness",
        "parent_industry": "A",
    },
    {
        "code": "A06",
        "name": "Livestock",
        "sector": "A",
        "sector_name": "Agribusiness",
        "parent_industry": "A",
    },
    {
        "code": "A07",
        "name": "Agricultural Services/Products",
        "sector": "A",
        "sector_name": "Agribusiness",
        "parent_industry": "A",
    },
    {
        "code": "A08",
        "name": "Food Processing & Sales",
        "sector": "A",
        "sector_name": "Agribusiness",
        "parent_industry": "A",
    },
    {
        "code": "A09",
        "name": "Forestry & Forest Products",
        "sector": "A",
        "sector_name": "Agribusiness",
        "parent_industry": "A",
    },
    # ---- Sector B: Communications/Electronics ----
    {
        "code": "B",
        "name": "Communications/Electronics",
        "sector": "B",
        "sector_name": "Communications/Electronics",
        "parent_industry": None,
    },
    {
        "code": "B01",
        "name": "Printing & Publishing",
        "sector": "B",
        "sector_name": "Communications/Electronics",
        "parent_industry": "B",
    },
    {
        "code": "B02",
        "name": "TV/Movies/Music",
        "sector": "B",
        "sector_name": "Communications/Electronics",
        "parent_industry": "B",
    },
    {
        "code": "B08",
        "name": "Telecom Services & Equipment",
        "sector": "B",
        "sector_name": "Communications/Electronics",
        "parent_industry": "B",
    },
    {
        "code": "B09",
        "name": "Electronics Mfg & Services",
        "sector": "B",
        "sector_name": "Communications/Electronics",
        "parent_industry": "B",
    },
    {
        "code": "B12",
        "name": "Computer Software",
        "sector": "B",
        "sector_name": "Communications/Electronics",
        "parent_industry": "B",
    },
    {
        "code": "B13",
        "name": "Internet",
        "sector": "B",
        "sector_name": "Communications/Electronics",
        "parent_industry": "B",
    },
    # ---- Sector C: Construction ----
    {
        "code": "C",
        "name": "Construction",
        "sector": "C",
        "sector_name": "Construction",
        "parent_industry": None,
    },
    {
        "code": "C01",
        "name": "General Contractors",
        "sector": "C",
        "sector_name": "Construction",
        "parent_industry": "C",
    },
    {
        "code": "C02",
        "name": "Home Builders",
        "sector": "C",
        "sector_name": "Construction",
        "parent_industry": "C",
    },
    {
        "code": "C03",
        "name": "Special Trade Contractors",
        "sector": "C",
        "sector_name": "Construction",
        "parent_industry": "C",
    },
    {
        "code": "C04",
        "name": "Construction Services",
        "sector": "C",
        "sector_name": "Construction",
        "parent_industry": "C",
    },
    {
        "code": "C05",
        "name": "Building Materials & Equipment",
        "sector": "C",
        "sector_name": "Construction",
        "parent_industry": "C",
    },
    # ---- Sector D: Defense ----
    {
        "code": "D",
        "name": "Defense",
        "sector": "D",
        "sector_name": "Defense",
        "parent_industry": None,
    },
    {
        "code": "D01",
        "name": "Defense Aerospace",
        "sector": "D",
        "sector_name": "Defense",
        "parent_industry": "D",
    },
    {
        "code": "D02",
        "name": "Defense Electronics",
        "sector": "D",
        "sector_name": "Defense",
        "parent_industry": "D",
    },
    {
        "code": "D03",
        "name": "Misc Defense",
        "sector": "D",
        "sector_name": "Defense",
        "parent_industry": "D",
    },
    # ---- Sector E: Energy & Natural Resources ----
    {
        "code": "E",
        "name": "Energy & Natural Resources",
        "sector": "E",
        "sector_name": "Energy & Natural Resources",
        "parent_industry": None,
    },
    {
        "code": "E01",
        "name": "Oil & Gas",
        "sector": "E",
        "sector_name": "Energy & Natural Resources",
        "parent_industry": "E",
    },
    {
        "code": "E07",
        "name": "Mining",
        "sector": "E",
        "sector_name": "Energy & Natural Resources",
        "parent_industry": "E",
    },
    {
        "code": "E08",
        "name": "Electric Utilities",
        "sector": "E",
        "sector_name": "Energy & Natural Resources",
        "parent_industry": "E",
    },
    {
        "code": "E10",
        "name": "Waste Management",
        "sector": "E",
        "sector_name": "Energy & Natural Resources",
        "parent_industry": "E",
    },
    {
        "code": "E11",
        "name": "Alternative Energy Production & Services",
        "sector": "E",
        "sector_name": "Energy & Natural Resources",
        "parent_industry": "E",
    },
    {
        "code": "E12",
        "name": "Coal Mining",
        "sector": "E",
        "sector_name": "Energy & Natural Resources",
        "parent_industry": "E",
    },
    {
        "code": "E19",
        "name": "Environmental Services/Equipment",
        "sector": "E",
        "sector_name": "Energy & Natural Resources",
        "parent_industry": "E",
    },
    # ---- Sector F: Finance, Insurance & Real Estate ----
    {
        "code": "F",
        "name": "Finance, Insurance & Real Estate",
        "sector": "F",
        "sector_name": "Finance, Insurance & Real Estate",
        "parent_industry": None,
    },
    {
        "code": "F01",
        "name": "Commercial Banks",
        "sector": "F",
        "sector_name": "Finance, Insurance & Real Estate",
        "parent_industry": "F",
    },
    {
        "code": "F02",
        "name": "Savings & Loans",
        "sector": "F",
        "sector_name": "Finance, Insurance & Real Estate",
        "parent_industry": "F",
    },
    {
        "code": "F03",
        "name": "Credit Unions",
        "sector": "F",
        "sector_name": "Finance, Insurance & Real Estate",
        "parent_industry": "F",
    },
    {
        "code": "F04",
        "name": "Finance/Credit Companies",
        "sector": "F",
        "sector_name": "Finance, Insurance & Real Estate",
        "parent_industry": "F",
    },
    {
        "code": "F05",
        "name": "Securities & Investment",
        "sector": "F",
        "sector_name": "Finance, Insurance & Real Estate",
        "parent_industry": "F",
    },
    {
        "code": "F06",
        "name": "Insurance",
        "sector": "F",
        "sector_name": "Finance, Insurance & Real Estate",
        "parent_industry": "F",
    },
    {
        "code": "F07",
        "name": "Real Estate",
        "sector": "F",
        "sector_name": "Finance, Insurance & Real Estate",
        "parent_industry": "F",
    },
    {
        "code": "F08",
        "name": "Accountants",
        "sector": "F",
        "sector_name": "Finance, Insurance & Real Estate",
        "parent_industry": "F",
    },
    {
        "code": "F09",
        "name": "Misc Finance",
        "sector": "F",
        "sector_name": "Finance, Insurance & Real Estate",
        "parent_industry": "F",
    },
    # ---- Sector H: Health ----
    {
        "code": "H",
        "name": "Health",
        "sector": "H",
        "sector_name": "Health",
        "parent_industry": None,
    },
    {
        "code": "H01",
        "name": "Health Professionals",
        "sector": "H",
        "sector_name": "Health",
        "parent_industry": "H",
    },
    {
        "code": "H02",
        "name": "Hospitals/Nursing Homes",
        "sector": "H",
        "sector_name": "Health",
        "parent_industry": "H",
    },
    {
        "code": "H03",
        "name": "Health Services/HMOs",
        "sector": "H",
        "sector_name": "Health",
        "parent_industry": "H",
    },
    {
        "code": "H04",
        "name": "Pharmaceuticals/Health Products",
        "sector": "H",
        "sector_name": "Health",
        "parent_industry": "H",
    },
    {
        "code": "H05",
        "name": "Misc Health",
        "sector": "H",
        "sector_name": "Health",
        "parent_industry": "H",
    },
    # ---- Sector K: Lawyers & Lobbyists ----
    {
        "code": "K",
        "name": "Lawyers & Lobbyists",
        "sector": "K",
        "sector_name": "Lawyers & Lobbyists",
        "parent_industry": None,
    },
    {
        "code": "K01",
        "name": "Lawyers/Law Firms",
        "sector": "K",
        "sector_name": "Lawyers & Lobbyists",
        "parent_industry": "K",
    },
    {
        "code": "K02",
        "name": "Lobbyists",
        "sector": "K",
        "sector_name": "Lawyers & Lobbyists",
        "parent_industry": "K",
    },
    # ---- Sector M: Transportation ----
    {
        "code": "M",
        "name": "Transportation",
        "sector": "M",
        "sector_name": "Transportation",
        "parent_industry": None,
    },
    {
        "code": "M01",
        "name": "Air Transport",
        "sector": "M",
        "sector_name": "Transportation",
        "parent_industry": "M",
    },
    {
        "code": "M02",
        "name": "Automotive",
        "sector": "M",
        "sector_name": "Transportation",
        "parent_industry": "M",
    },
    {
        "code": "M03",
        "name": "Trucking",
        "sector": "M",
        "sector_name": "Transportation",
        "parent_industry": "M",
    },
    {
        "code": "M04",
        "name": "Railroads",
        "sector": "M",
        "sector_name": "Transportation",
        "parent_industry": "M",
    },
    {
        "code": "M05",
        "name": "Sea Transport",
        "sector": "M",
        "sector_name": "Transportation",
        "parent_industry": "M",
    },
    {
        "code": "M06",
        "name": "Misc Transport",
        "sector": "M",
        "sector_name": "Transportation",
        "parent_industry": "M",
    },
    # ---- Sector N: Misc Business ----
    {
        "code": "N",
        "name": "Misc Business",
        "sector": "N",
        "sector_name": "Misc Business",
        "parent_industry": None,
    },
    {
        "code": "N01",
        "name": "Business Associations",
        "sector": "N",
        "sector_name": "Misc Business",
        "parent_industry": "N",
    },
    {
        "code": "N02",
        "name": "Food & Beverage",
        "sector": "N",
        "sector_name": "Misc Business",
        "parent_industry": "N",
    },
    {
        "code": "N03",
        "name": "Beer, Wine & Liquor",
        "sector": "N",
        "sector_name": "Misc Business",
        "parent_industry": "N",
    },
    {
        "code": "N04",
        "name": "Retail Sales",
        "sector": "N",
        "sector_name": "Misc Business",
        "parent_industry": "N",
    },
    {
        "code": "N05",
        "name": "Misc Services",
        "sector": "N",
        "sector_name": "Misc Business",
        "parent_industry": "N",
    },
    {
        "code": "N07",
        "name": "Recreation/Live Entertainment",
        "sector": "N",
        "sector_name": "Misc Business",
        "parent_industry": "N",
    },
    {
        "code": "N08",
        "name": "Casinos/Gambling",
        "sector": "N",
        "sector_name": "Misc Business",
        "parent_industry": "N",
    },
    {
        "code": "N12",
        "name": "Misc Manufacturing & Distributing",
        "sector": "N",
        "sector_name": "Misc Business",
        "parent_industry": "N",
    },
    {
        "code": "N13",
        "name": "Steel Production",
        "sector": "N",
        "sector_name": "Misc Business",
        "parent_industry": "N",
    },
    {
        "code": "N14",
        "name": "Textiles",
        "sector": "N",
        "sector_name": "Misc Business",
        "parent_industry": "N",
    },
    {
        "code": "N15",
        "name": "Chemical & Related Manufacturing",
        "sector": "N",
        "sector_name": "Misc Business",
        "parent_industry": "N",
    },
    # ---- Sector Q: Ideology/Single-Issue ----
    {
        "code": "Q",
        "name": "Ideology/Single-Issue",
        "sector": "Q",
        "sector_name": "Ideology/Single-Issue",
        "parent_industry": None,
    },
    {
        "code": "Q01",
        "name": "Republican/Conservative",
        "sector": "Q",
        "sector_name": "Ideology/Single-Issue",
        "parent_industry": "Q",
    },
    {
        "code": "Q02",
        "name": "Democrat/Liberal",
        "sector": "Q",
        "sector_name": "Ideology/Single-Issue",
        "parent_industry": "Q",
    },
    {
        "code": "Q03",
        "name": "Leadership PACs",
        "sector": "Q",
        "sector_name": "Ideology/Single-Issue",
        "parent_industry": "Q",
    },
    {
        "code": "Q04",
        "name": "Pro-Israel",
        "sector": "Q",
        "sector_name": "Ideology/Single-Issue",
        "parent_industry": "Q",
    },
    {
        "code": "Q05",
        "name": "Gun Rights",
        "sector": "Q",
        "sector_name": "Ideology/Single-Issue",
        "parent_industry": "Q",
    },
    {
        "code": "Q06",
        "name": "Gun Control",
        "sector": "Q",
        "sector_name": "Ideology/Single-Issue",
        "parent_industry": "Q",
    },
    {
        "code": "Q07",
        "name": "Abortion Policy/Pro-Choice",
        "sector": "Q",
        "sector_name": "Ideology/Single-Issue",
        "parent_industry": "Q",
    },
    {
        "code": "Q08",
        "name": "Abortion Policy/Pro-Life",
        "sector": "Q",
        "sector_name": "Ideology/Single-Issue",
        "parent_industry": "Q",
    },
    {
        "code": "Q09",
        "name": "Environment",
        "sector": "Q",
        "sector_name": "Ideology/Single-Issue",
        "parent_industry": "Q",
    },
    {
        "code": "Q10",
        "name": "Human Rights",
        "sector": "Q",
        "sector_name": "Ideology/Single-Issue",
        "parent_industry": "Q",
    },
    # ---- Sector W: Labor ----
    {"code": "W", "name": "Labor", "sector": "W", "sector_name": "Labor", "parent_industry": None},
    {
        "code": "W01",
        "name": "Building Trade Unions",
        "sector": "W",
        "sector_name": "Labor",
        "parent_industry": "W",
    },
    {
        "code": "W02",
        "name": "Industrial Unions",
        "sector": "W",
        "sector_name": "Labor",
        "parent_industry": "W",
    },
    {
        "code": "W03",
        "name": "Transportation Unions",
        "sector": "W",
        "sector_name": "Labor",
        "parent_industry": "W",
    },
    {
        "code": "W04",
        "name": "Public Sector Unions",
        "sector": "W",
        "sector_name": "Labor",
        "parent_industry": "W",
    },
    {
        "code": "W05",
        "name": "Misc Unions",
        "sector": "W",
        "sector_name": "Labor",
        "parent_industry": "W",
    },
    # ---- Sector Y: Other/Unknown ----
    {
        "code": "Y",
        "name": "Other/Unknown",
        "sector": "Y",
        "sector_name": "Other/Unknown",
        "parent_industry": None,
    },
    {
        "code": "Y01",
        "name": "Non-Profit Institutions",
        "sector": "Y",
        "sector_name": "Other/Unknown",
        "parent_industry": "Y",
    },
    {
        "code": "Y02",
        "name": "Retired",
        "sector": "Y",
        "sector_name": "Other/Unknown",
        "parent_industry": "Y",
    },
    {
        "code": "Y03",
        "name": "Civil Servants/Public Officials",
        "sector": "Y",
        "sector_name": "Other/Unknown",
        "parent_industry": "Y",
    },
    {
        "code": "Y04",
        "name": "Education",
        "sector": "Y",
        "sector_name": "Other/Unknown",
        "parent_industry": "Y",
    },
    {
        "code": "Y05",
        "name": "Clergy & Religious Organizations",
        "sector": "Y",
        "sector_name": "Other/Unknown",
        "parent_industry": "Y",
    },
    {
        "code": "Y99",
        "name": "Unknown",
        "sector": "Y",
        "sector_name": "Other/Unknown",
        "parent_industry": "Y",
    },
]

UPSERT_SQL = """
    INSERT INTO industries (code, name, sector, sector_name, parent_industry)
    VALUES ($1, $2, $3, $4, $5)
    ON CONFLICT (code) DO UPDATE SET
        name = EXCLUDED.name,
        sector = EXCLUDED.sector,
        sector_name = EXCLUDED.sector_name,
        parent_industry = EXCLUDED.parent_industry
"""


def parse_crp_line(line: str) -> dict | None:
    """Parse a single pipe-delimited line from CRP_Categories.txt.

    Expected format:
        Catcode|Catname|Catorder|Industry|Sector|SectorLong

    Args:
        line: A single line from the CRP_Categories.txt file.

    Returns:
        Dict with keys {code, name, sector, sector_name, parent_industry},
        or None if the line is a header, empty, or malformed.
    """
    line = line.strip()
    if not line:
        return None

    parts = line.split("|")
    if len(parts) < 6:
        logger.warning("Malformed CRP line (expected 6 fields, got %d): %s", len(parts), line)
        return None

    catcode, catname, _catorder, industry, sector, sector_long = (
        parts[0].strip(),
        parts[1].strip(),
        parts[2].strip(),
        parts[3].strip(),
        parts[4].strip(),
        parts[5].strip(),
    )

    # Skip the header row
    if catcode.lower() == "catcode":
        return None

    if not catcode or not catname:
        return None

    # parent_industry is the Industry field -- but only if it differs from
    # the catcode itself (sectors point to themselves)
    parent = industry if industry != catcode else None

    return {
        "code": catcode,
        "name": catname,
        "sector": sector,
        "sector_name": sector_long,
        "parent_industry": parent,
    }


def build_industry_hierarchy(records: list[dict]) -> list[dict]:
    """Build parent-child relationships and ensure sector-level entries exist.

    For every unique sector referenced in the records that doesn't already
    have its own row, a synthetic sector-level record is created.  This
    guarantees the hierarchy is navigable from any catcode up to its sector.

    Args:
        records: List of parsed CRP category dicts.

    Returns:
        Augmented list with sector-level entries prepended where missing.
    """
    by_code: dict[str, dict] = {r["code"]: r for r in records}

    # Collect all referenced sectors and parent industries
    missing_sectors: list[dict] = []
    for rec in records:
        sector_code = rec.get("sector")
        sector_name = rec.get("sector_name")
        if sector_code and sector_code not in by_code:
            # Create a sector-level entry
            sector_entry = {
                "code": sector_code,
                "name": sector_name or sector_code,
                "sector": sector_code,
                "sector_name": sector_name,
                "parent_industry": None,
            }
            by_code[sector_code] = sector_entry
            missing_sectors.append(sector_entry)

    # Also ensure parent_industry codes exist as rows
    missing_parents: list[dict] = []
    for rec in records:
        parent = rec.get("parent_industry")
        if parent and parent not in by_code:
            # Create a parent industry-level entry (we only know the code)
            parent_entry = {
                "code": parent,
                "name": parent,
                "sector": rec.get("sector"),
                "sector_name": rec.get("sector_name"),
                "parent_industry": rec.get("sector"),
            }
            by_code[parent] = parent_entry
            missing_parents.append(parent_entry)

    if missing_sectors:
        logger.info("Created %d synthetic sector entries", len(missing_sectors))
    if missing_parents:
        logger.info("Created %d synthetic parent-industry entries", len(missing_parents))

    # Return with synthetic entries first (so parents exist before children
    # in insertion order, though upsert makes this non-critical)
    return missing_sectors + missing_parents + records


async def load_crp_categories(pool: asyncpg.Pool, file_path: str) -> dict:
    """Parse the CRP_Categories.txt file and insert into the industries table.

    Args:
        pool: asyncpg connection pool.
        file_path: Path to the CRP_Categories.txt file.

    Returns:
        Stats dict with keys: parsed, inserted, skipped, errors.
    """
    stats = {"parsed": 0, "inserted": 0, "skipped": 0, "errors": 0}

    path = Path(file_path)
    if not path.exists():
        logger.error("CRP categories file not found: %s", file_path)
        return stats

    raw_text = path.read_text(encoding="utf-8", errors="replace")
    lines = raw_text.splitlines()
    logger.info("Read %d lines from %s", len(lines), file_path)

    # Parse all lines
    records: list[dict] = []
    for line in lines:
        parsed = parse_crp_line(line)
        if parsed is not None:
            records.append(parsed)
            stats["parsed"] += 1
        else:
            stats["skipped"] += 1

    logger.info("Parsed %d category records", stats["parsed"])

    # Build hierarchy (fills in missing sector-level entries)
    records = build_industry_hierarchy(records)

    # Batch upsert
    batch_size = 500
    async with pool.acquire() as conn:
        for i in range(0, len(records), batch_size):
            batch = records[i : i + batch_size]
            rows = [
                (
                    rec["code"],
                    rec["name"],
                    rec["sector"],
                    rec["sector_name"],
                    rec["parent_industry"],
                )
                for rec in batch
            ]
            try:
                await conn.executemany(UPSERT_SQL, rows)
                stats["inserted"] += len(batch)
            except Exception:
                logger.exception(
                    "Failed to upsert batch %d-%d, falling back to individual inserts",
                    i + 1,
                    i + len(batch),
                )
                for row in rows:
                    try:
                        await conn.execute(UPSERT_SQL, *row)
                        stats["inserted"] += 1
                    except Exception:
                        logger.exception("Failed to upsert industry %s", row[0])
                        stats["errors"] += 1

    logger.info(
        "Industry load complete: %d parsed, %d inserted, %d skipped, %d errors",
        stats["parsed"],
        stats["inserted"],
        stats["skipped"],
        stats["errors"],
    )
    return stats


async def download_and_load(pool: asyncpg.Pool) -> dict:
    """Load industries from the bundled seed data.

    The full CRP_Categories.txt requires an OpenSecrets account to download,
    so this function loads the hardcoded SEED_INDUSTRIES constant which covers
    the 13 sectors and ~80 major industry groups.  If a CRP_Categories.txt
    file is found at the conventional data path, it will be loaded instead.

    Args:
        pool: asyncpg connection pool.

    Returns:
        Stats dict with keys: source, parsed, inserted, errors.
    """
    stats: dict = {"source": "seed", "parsed": 0, "inserted": 0, "errors": 0}

    # Check for a local CRP file first
    from app.config import DATA_DIR

    crp_path = Path(DATA_DIR) / "CRP_Categories.txt"
    if crp_path.exists():
        logger.info("Found local CRP_Categories.txt at %s, loading from file", crp_path)
        file_stats = await load_crp_categories(pool, str(crp_path))
        return {
            "source": "crp_file",
            "parsed": file_stats["parsed"],
            "inserted": file_stats["inserted"],
            "errors": file_stats["errors"],
        }

    # Fall back to seed data
    logger.info("No CRP_Categories.txt found, loading %d seed industries", len(SEED_INDUSTRIES))

    records = build_industry_hierarchy(SEED_INDUSTRIES)

    async with pool.acquire() as conn:
        rows = [
            (
                rec["code"],
                rec["name"],
                rec["sector"],
                rec["sector_name"],
                rec["parent_industry"],
            )
            for rec in records
        ]
        try:
            await conn.executemany(UPSERT_SQL, rows)
            stats["inserted"] = len(rows)
            stats["parsed"] = len(rows)
        except Exception:
            logger.exception(
                "Failed to batch-insert seed industries, falling back to individual inserts"
            )
            for row in rows:
                try:
                    await conn.execute(UPSERT_SQL, *row)
                    stats["inserted"] += 1
                    stats["parsed"] += 1
                except Exception:
                    logger.exception("Failed to upsert seed industry %s", row[0])
                    stats["errors"] += 1

    logger.info(
        "Seed industry load complete: %d inserted, %d errors",
        stats["inserted"],
        stats["errors"],
    )
    return stats

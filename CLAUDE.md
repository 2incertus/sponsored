# SPONSORED -- Campaign Finance Transparency

## Overview

Public-good transparency tool that connects campaign finance data with voting records to calculate "Pay to Play" alignment scores for every member of Congress. Open source, no ads, no paywall.

## Architecture

```
PostgreSQL 16 (sponsored-db:5432)
    ^
    |
FastAPI (sponsored:8940)
    ^
    |
ETL Pipeline (Python scripts, scheduled via APScheduler)
    |
    +-- etl/identity.py      -- congress-legislators YAML -> legislators table
    +-- etl/industry.py      -- CRP categories -> industries table
    +-- etl/fec_sync.py      -- OpenFEC API -> contributions table
    +-- etl/congress_votes.py -- Congress.gov API -> bills, votes tables
    +-- etl/alignment.py     -- Compute Pay to Play scores
```

## Key Paths

- Schema: `db/schema.sql`
- App: `app/main.py` (FastAPI entry point)
- API routes: `app/api/legislators.py`, `app/api/scores.py`
- ETL modules: `etl/`
- Tests: `tests/`
- Config: `~/config/sponsored.env`
- Data: `/srv/appdata/sponsored/`

## Data Sources

1. **OpenFEC API** (api.open.fec.gov) -- campaign contributions
2. **OpenSecrets** -- industry-coded contribution data
3. **Congress.gov API** -- bills and voting records
4. **unitedstates/congress-legislators** -- ID crosswalk (BioGuide, FEC, CRP)

## Commands

```bash
# Deploy
docker compose -f ~/docker/sponsored/docker-compose.yml up -d --build

# Run tests
cd ~/docker/sponsored && python -m pytest tests/ -v

# Check logs
docker logs sponsored -f

# Database access
docker exec -it sponsored-db psql -U sponsored -d sponsored
```

## API Endpoints

- GET /health -- health check
- GET /api/stats -- data statistics
- GET /api/legislators -- search/list legislators
- GET /api/legislators/{bioguide_id} -- full profile with scores
- GET /api/legislators/{bioguide_id}/contributions -- itemized contributions
- GET /api/leaderboard -- ranked by Pay to Play score
- GET /api/industries -- browse industry taxonomy
- GET /api/industries/{code}/recipients -- top recipients from an industry
- GET /api/price-per-voter -- per-capita industry spending
- GET /api/receipt/{bioguide_id} -- shareable receipt card data

## Pay to Play Score

Measures statistical correlation between funding sources and voting record:
1. Identify top funding industries (CRP codes)
2. Find bills those industries lobbied on
3. Compare legislator's vote to industry's preferred outcome
4. alignment_pct = aligned_votes / relevant_votes * 100
5. Weight by contribution amount for weighted_alignment_pct

## Testing

```bash
# All tests
python -m pytest tests/ -v

# Specific module
python -m pytest tests/test_identity.py -v

# With coverage
python -m pytest tests/ -v --cov=app --cov=etl
```

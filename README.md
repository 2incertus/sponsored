# SPONSORED -- Who Bought Your Politicians?

A public-good transparency tool that makes campaign finance data visceral, shareable, and impossible to ignore.

Takes publicly available campaign finance records, lobbying disclosures, and voting records and stitches them together into a single, brutally honest view of who is funding elected officials and how that money correlates with their votes.

**Open source. No ads. No paywall. No monetization.**

## Features

- **NASCAR Sponsor Cards** -- D3.js treemap visualization showing proportionally-sized industry patches for every member of Congress
- **Pay to Play Score** -- Statistical correlation between funding sources and voting records
- **The Receipt** -- Shareable card showing itemized campaign contributions
- **Compare Mode** -- Side-by-side NASCAR cards with shared donor analysis
- **Auto-generated OG Images** -- Social preview cards for viral sharing
- **Leaderboard** -- All 535 members of Congress ranked by donor-vote alignment
- **Quiz Mode** -- "Guess Who Bought Them" interactive game

## Architecture

```
PostgreSQL 16 (sponsored-db:5432)
    ^
    |
FastAPI (sponsored:8940)
    ^
    |
ETL Pipeline (Python, scheduled)
    |
    +-- identity.py      -- congress-legislators YAML -> legislators
    +-- industry.py      -- CRP categories -> industries
    +-- fec_sync.py      -- OpenFEC API -> contributions
    +-- congress_votes.py -- Congress.gov API -> bills & votes
    +-- alignment.py     -- Compute Pay to Play scores
    ^
    |
Next.js 16 Frontend (sponsored-web:8941)
    |
    +-- NASCAR Card (D3.js treemap)
    +-- Money Flow (D3 Sankey)
    +-- Receipt Card
    +-- OG Image API
```

## Data Sources

| Source | Type | License |
|--------|------|---------|
| OpenFEC API | Campaign contributions | Public domain |
| Congress.gov API | Bills & voting records | Public domain |
| unitedstates/congress | Bulk vote scrapers | CC0 |
| unitedstates/congress-legislators | ID crosswalk | CC0 |
| OpenSecrets | Industry-coded contributions | CC BY-NC-SA 3.0 |

## Quick Start

```bash
# Deploy
docker compose up -d --build

# Run tests
python -m pytest tests/ -v

# Trigger data sync
curl -X POST http://localhost:8940/api/sync/all
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check |
| GET | /api/stats | Data statistics |
| GET | /api/legislators | Search/list legislators |
| GET | /api/legislators/{id} | Full profile with scores |
| GET | /api/leaderboard | Ranked by Pay to Play score |
| GET | /api/receipt/{id} | Shareable receipt card data |
| GET | /api/industries | Browse industry taxonomy |
| GET | /api/price-per-voter | Per-capita industry spending |
| POST | /api/sync/congress | Trigger Congress data sync |
| POST | /api/sync/fec | Trigger FEC data sync |
| POST | /api/sync/all | Trigger full sync |

## Pay to Play Score

Measures statistical correlation between funding sources and voting record:

1. Identify politician's top funding industries (CRP codes)
2. Find bills those industries lobbied on
3. Compare legislator's vote to industry's preferred outcome
4. `alignment_pct = aligned_votes / relevant_votes * 100`
5. Weight by contribution amount for `weighted_alignment_pct`

**Disclaimer:** The Pay to Play Score measures statistical correlation, not causation. A high score does not prove that a legislator's votes were influenced by campaign contributions.

## License

MIT

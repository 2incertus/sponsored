# SPONSORED

> Who bought your politicians? Public campaign finance, lobbying and voting records for every sitting member of Congress, stitched into one page per member.

<p align="center">
  <a href="#what-it-is">What it is</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#the-data-so-far">The data so far</a> ·
  <a href="#run-it">Run it</a> ·
  <a href="#api">API</a> ·
  <a href="#straight-talk">Straight talk</a>
</p>

<p align="center">
  <img src="docs/readme/01-tour.gif" alt="SPONSORED home page, then the Auction Block leaderboard of all 539 sitting members" width="720" />
</p>

---

## What it is

The money behind US politics is public. It is just spread across the FEC, Congress.gov, Senate lobbying disclosures and a few volunteer-maintained datasets, each with its own IDs. SPONSORED pulls those sources into one Postgres database, joins them on a single member ID (the Bioguide ID), and puts the result on pages built to be looked at and shared: a leaderboard, a receipt, a NASCAR-style suit with sponsor logos stitched onto the member.

Open source. No ads. No paywall. No monetization.

## Features

- **The Auction Block.** Every sitting member of Congress in one ranked table, with photo, party, seat, Pay to Play score and total raised. Filters by party, state and chamber, plus name search.
- **The Receipt.** A shareable per-member card that itemizes who paid, with "Share on X" and "Copy link".
- **NASCAR suit.** A member's official photo with the logos of their top donor employers layered on like sponsor patches (logos resolved from employer names in `frontend/src/lib/logos.ts`).
- **Money flow.** A D3 Sankey component from industries to the member (`frontend/src/components/money-flow.tsx`). It is built but not mounted on any page yet.
- **Compare mode.** Two members side by side as NASCAR cards, with shared donors.
- **Pay to Play score.** How often a member votes the way their top funding industries lobbied (method below).
- **Auto-generated OG images.** `/api/og` renders a social preview card per member.
- **Nightly ETL.** APScheduler inside the API container pulls legislators, bills, roll-call votes and FEC filings every night and recomputes scores after.

Several of these depend on data that is not loaded on my instance yet. See [Straight talk](#straight-talk) for exactly which.

## Screenshots

All captures are from my running instance on 2026-12-01, real data, nothing staged.

### Desktop

| Home | The Auction Block |
|---|---|
| ![Home page with live counts: 539 members, 20,228 bills](docs/readme/01-home-desktop.png) | ![Leaderboard of sitting members with party, seat, score and total raised](docs/readme/02-leaderboard-desktop.png) |

| The Receipt |
|---|
| ![Campaign finance receipt card for one member](docs/readme/03-receipt-desktop.png) |

The "$0M tracked" on the home page and the mostly empty score and total columns are honest: FEC money is loaded but almost none of it is linked to a member yet. The receipt above is one of the four members that do have linked contributions.

### Mobile (iPhone 13)

| Home | The Auction Block |
|---|---|
| <img src="docs/readme/01-home-mobile.png" alt="Home page on a phone" width="320" /> | <img src="docs/readme/02-leaderboard-mobile.png" alt="Leaderboard as cards on a phone" width="320" /> |

## How it works

```mermaid
flowchart LR
  subgraph Sources
    CL[unitedstates/congress-legislators<br/>YAML]
    CG[Congress.gov API<br/>bills, roll calls]
    FEC[OpenFEC API<br/>Schedule A and E]
    OS[OpenSecrets bulk CSV<br/>industries, lobbying]
  end
  subgraph API container
    ETL[etl/*.py<br/>APScheduler nightly]
    FA[FastAPI :8940]
  end
  DB[(PostgreSQL 16)]
  WEB[Next.js 16 :8941<br/>D3, framer-motion]
  CL --> ETL
  CG --> ETL
  FEC --> ETL
  OS --> ETL
  ETL --> DB
  DB --> FA
  FA --> WEB
```

Everything keys on the Bioguide ID. `etl/identity.py` loads current and historical members from congress-legislators, which also carries each member's FEC candidate IDs and OpenSecrets CRP ID. That crosswalk is what lets an FEC contribution, a roll-call vote and a lobbying filing land on the same person.

The nightly schedule, in container time:

```mermaid
sequenceDiagram
  participant S as APScheduler
  participant E as ETL modules
  participant D as Postgres
  S->>E: 03:00 run_nightly_sync
  E->>D: identity.py, legislators upsert
  E->>D: congress_votes.py, bills and roll calls
  E->>D: fec_sync.py, Schedule A contributions and Schedule E independent expenditures (2026 and 2024 cycles)
  E->>D: etl_runs row per source
  S->>E: 05:00 run_alignment_calc
  E->>D: alignment.py, pay_to_play_scores and legislator_scores
```

`fec_sync.py` uses keyset pagination and a client-side rate limiter (1,000 requests per hour, the OpenFEC limit for a personal key). `scripts/` holds one-off loaders for the bulk paths the API cannot cover: FEC bulk and individual-contribution files, OpenSecrets lobbying CSVs, employer-to-industry mapping and a `verify_data.py` sanity pass.

### Pay to Play score

Measures statistical correlation between funding sources and voting record:

1. Identify the member's top funding industries (CRP codes).
2. Find bills those industries lobbied on.
3. Compare the member's vote to the industry's preferred outcome.
4. `alignment_pct = aligned_votes / relevant_votes * 100`
5. Weight by contribution amount for `weighted_alignment_pct`.

**Disclaimer:** the Pay to Play score measures correlation, not causation. A high score does not prove that a member's votes were influenced by contributions.

## The data so far

Snapshot of the live database on 2026-12-01 (read-only queries against Postgres and `GET /api/stats`):

| Table | Rows |
|---|---|
| Legislators (current and historical) | 12,771 |
| Sitting members | 539 (House 439, Senate 100) |
| Bills and resolutions, 119th Congress | 20,228 |
| Roll-call votes | 786 (House 571, Senate 215) |
| FEC contributions (Schedule A) | 50,085 |
| Contributions linked to a sitting member | 4 |
| Member votes, industries, lobbying filings, scores | 0 |

Bills are the most complete source right now, so that is what the charts show.

<p align="center">
  <img src="docs/readme/bills-by-month.png" alt="Bar chart of 119th Congress bills and resolutions introduced per month, House and Senate stacked, January 2025 to November 2026" width="820" />
</p>

<p align="center">
  <img src="docs/readme/policy-areas.png" alt="Horizontal bar chart of the 15 most common Congress.gov policy areas, Health first with 2,368" width="820" />
</p>

November 2026 is a partial month. Commerce ties Environmental Protection at 571 and is cut by the top-15 limit.

## Run it

You need Docker, an OpenFEC API key and a Congress.gov API key (both free; `DEMO_KEY` works for a smoke test but is throttled hard).

```bash
# 1. Env file (docker-compose.yml points at ../../config/sponsored.env; adjust the path to taste)
cat > sponsored.env <<'EOF'
POSTGRES_PASSWORD=change-me
DATABASE_URL=postgresql://sponsored:change-me@sponsored-db:5432/sponsored
FEC_API_KEY=your-openfec-key
CONGRESS_API_KEY=your-congress-gov-key
EOF

# 2. The compose file joins an external network called compose_default
docker network create compose_default

# 3. Build and start Postgres, the API and the web app
docker compose up -d --build

# 4. First load (the nightly job does this on its own after that)
curl -X POST http://localhost:8940/api/sync/all
```

Then open http://localhost:8941. The schema in `db/schema.sql` is applied on first Postgres start.

### Configuration

| Variable | Where | Default | What it does |
|---|---|---|---|
| `DATABASE_URL` | API | `postgresql://sponsored:...@localhost:5433/sponsored` | Postgres DSN |
| `POSTGRES_PASSWORD` | db | none | Postgres superuser password |
| `FEC_API_KEY` | API | `DEMO_KEY` | OpenFEC key |
| `CONGRESS_API_KEY` | API | `DEMO_KEY` | Congress.gov key |
| `DATA_DIR` | API | `/data` | Bulk files for `scripts/` (OpenSecrets CSVs, FEC bulk) |
| `LOG_LEVEL` | API | `INFO` | Python log level |
| `NEXT_PUBLIC_API_URL` | web | `http://localhost:8940` | API base the browser and SSR call |
| `INTERNAL_API_URL` | web | falls back to `NEXT_PUBLIC_API_URL` | API base for the OG image route |
| `NEXT_PUBLIC_SITE_URL` | web | set in `layout.tsx` | Canonical URL for metadata |

Cycles synced are set in `app/config.py` (`SYNC_CYCLES = [2026, 2024]`).

### Tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest tests/ -v
```

`pytest --collect-only` finds **75 tests** in 8 files (counted 2026-12-01). CI (`.github/workflows/ci.yml`) runs them against a Postgres 16 service container. `tests/test_live_site.py` is different from the rest: it probes a deployed instance and is written to find failure boundaries, so expect it to fail where the data is incomplete.

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/api/stats` | Row counts per table |
| GET | `/api/legislators` | Search and list members (`search`, `party`, `state`, `chamber`, `in_office`, paging) |
| GET | `/api/legislators/{bioguide_id}` | Full profile with scores |
| GET | `/api/legislators/{bioguide_id}/contributions` | Itemized contributions |
| GET | `/api/leaderboard` | Ranked by Pay to Play score (`sort=alignment_desc`, `alignment_asc`, `contributions_desc`) |
| GET | `/api/receipt/{bioguide_id}` | Receipt card data |
| GET | `/api/industries` | Industry taxonomy |
| GET | `/api/industries/{code}/recipients` | Top recipients from an industry |
| GET | `/api/price-per-voter` | Per-capita industry spending |
| POST | `/api/sync/congress` | Trigger Congress sync |
| POST | `/api/sync/fec` | Trigger FEC sync |
| POST | `/api/sync/all` | Trigger full sync |

The sync endpoints have no auth. Do not expose port 8940 publicly without putting something in front of them.

## Data sources

| Source | Type | License |
|--------|------|---------|
| OpenFEC API | Campaign contributions, independent expenditures | Public domain |
| Congress.gov API | Bills and roll-call votes | Public domain |
| unitedstates/congress | Bulk vote scrapers | CC0 |
| unitedstates/congress-legislators | Member ID crosswalk | CC0 |
| OpenSecrets | Industry codes, lobbying | CC BY-NC-SA 3.0 |

OpenSecrets data is non-commercial. That matches this project, but check the license before reusing it elsewhere.

## Repo layout

```
app/                FastAPI app: main.py (routes, scheduler), api/ (legislators, scores), db.py, config.py
etl/                identity, industry, fec_sync, congress_votes, lobbying, alignment
scripts/            run_etl.py CLI plus bulk importers and verify_data.py
db/schema.sql       11 tables: legislators, contributions, bills, roll_call_votes, member_votes, scores, ...
frontend/           Next.js 16 app router: /, /leaderboard, /legislator/[id], /compare, /quiz, /receipt/[id], /api/og
tests/              pytest suite (75 tests)
docs/               design spec, research notes, site catalog, README media
```

## Straight talk

- **The money is not wired up yet on my instance.** 50,085 FEC contributions are loaded, but only 4 are linked to a sitting member, so the home page reads "$0M tracked", most leaderboard totals show `--`, and the NASCAR suit has nothing to draw for almost everyone. The linking step (FEC committee to candidate to Bioguide ID) is where it stops.
- **No industries, no lobbying, no member votes, no scores.** Those tables are empty because the OpenSecrets bulk files were never loaded and member-level vote positions were not fetched. Every Pay to Play score is currently null (`legislator_scores` and `pay_to_play_scores` are empty), so what the leaderboard shows is effectively ordered by money, not alignment.
- **Member profile pages are broken on the live instance.** `/api/legislators/{id}` returns 500 because the endpoint reads an `ideology_scores` table that is not in `db/schema.sql`. That is also why there is no screenshot of the NASCAR suit or Compare view here.
- **The quiz is placeholder content.** Its three questions are hardcoded sample data in `frontend/src/app/quiz/page.tsx`, not pulled from the database.
- **Independent expenditures need a dedupe pass.** The live `independent_expenditures` table (also not in `schema.sql`) sums to an implausible total, most likely from amended filings counted more than once. I have not used it for anything shown here.
- No auth anywhere, by design for reads, but the sync endpoints should be locked down before any public deploy.

## License

MIT

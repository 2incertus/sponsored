# SPONSORED Phase 1: Data Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the complete data pipeline that ingests campaign finance, voting records, and lobbying data from federal sources, resolves identities across systems, and computes Pay to Play alignment scores.

**Architecture:** PostgreSQL stores all data. Python ETL scripts pull from OpenFEC API, OpenSecrets bulk CSVs, and Congress.gov API. FastAPI serves the data. Identity resolution links BioGuide, FEC, and OpenSecrets IDs via congress-legislators YAML. APScheduler runs ETL jobs on schedule.

**Tech Stack:** Python 3.12, FastAPI, PostgreSQL 16, asyncpg, httpx, APScheduler, pytest, Docker

---

### Task 1: Docker Infrastructure Setup

**Files:**
- Create: `docker-compose.yml`
- Create: `Dockerfile`
- Create: `requirements.txt`
- Create: `pytest.ini`
- Create: `.dockerignore`
- Create: `~/config/sponsored.env`

- [ ] **Step 1: Create docker-compose.yml with PostgreSQL + app service**

PostgreSQL 16 Alpine + FastAPI app. Persistent data at /srv/appdata/sponsored/.

- [ ] **Step 2: Create Dockerfile**

Python 3.12-slim, install requirements, copy app + etl dirs, expose port 8940.

- [ ] **Step 3: Create requirements.txt**

fastapi, uvicorn, asyncpg, httpx, apscheduler, pyyaml, pytest, pytest-asyncio, pytest-httpx

- [ ] **Step 4: Create env file and pytest.ini**

- [ ] **Step 5: Verify compose config validates**

Run: `docker compose -f ~/docker/sponsored/docker-compose.yml config`

- [ ] **Step 6: Commit**

---

### Task 2: PostgreSQL Schema + DB Module

**Files:**
- Create: `app/__init__.py`
- Create: `app/db.py`
- Create: `app/config.py`
- Create: `db/schema.sql`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`
- Create: `tests/test_db.py`

- [ ] **Step 1: Write schema.sql with all tables**

Tables: legislators, contributions, industries, lobbying_filings, lobbying_bills, bills, roll_call_votes, member_votes, pay_to_play_scores, legislator_scores. Include indexes.

- [ ] **Step 2: Write db.py with connection pool + schema init**

asyncpg connection pool, init_db() that runs schema.sql, get_pool() helper.

- [ ] **Step 3: Write config.py**

Load from env: DATABASE_URL, FEC_API_KEY, DATA_DIR, LOG_LEVEL.

- [ ] **Step 4: Write test_db.py**

Test schema creation, table existence, basic CRUD on legislators table.

- [ ] **Step 5: Commit**

---

### Task 3: Identity Resolver (Congress-Legislators Crosswalk)

**Files:**
- Create: `etl/__init__.py`
- Create: `etl/identity.py`
- Create: `tests/test_identity.py`

- [ ] **Step 1: Write identity.py**

Download congress-legislators YAML from GitHub. Parse all legislator records. Extract: bioguide_id, opensecrets_id, fec_ids[], govtrack_id, votesmart_id, name, party, state, district, chamber. Upsert into legislators table.

- [ ] **Step 2: Write test_identity.py**

Test YAML parsing, ID extraction, upsert logic with mock data.

- [ ] **Step 3: Run and verify**

- [ ] **Step 4: Commit**

---

### Task 4: Industry Taxonomy Loader (CRP Categories)

**Files:**
- Create: `etl/industry.py`
- Create: `tests/test_industry.py`

- [ ] **Step 1: Write industry.py**

Parse CRP_Categories.txt format (pipe-delimited: code|name|industry|sector|order). Insert into industries table with sector hierarchy.

- [ ] **Step 2: Write test_industry.py**

Test parsing, hierarchy mapping, insert.

- [ ] **Step 3: Commit**

---

### Task 5: OpenFEC API Sync

**Files:**
- Create: `etl/fec_sync.py`
- Create: `tests/test_fec_sync.py`

- [ ] **Step 1: Write fec_sync.py**

Async httpx client for api.open.fec.gov. Keyset pagination. Rate limit handling (1000/hr). Endpoints: /candidates, /schedules/schedule_a (contributions), /schedules/schedule_e (independent expenditures). Map to contributions table. Incremental sync by date.

- [ ] **Step 2: Write test_fec_sync.py**

Mock API responses, test pagination, test contribution mapping, test rate limiting.

- [ ] **Step 3: Commit**

---

### Task 6: Congress Votes Sync

**Files:**
- Create: `etl/congress_votes.py`
- Create: `tests/test_votes.py`

- [ ] **Step 1: Write congress_votes.py**

Congress.gov API client (/v3/bill, /v3/member). Pull bills with subjects/policy areas. Pull roll call votes and member positions. Also support unitedstates/congress JSON format for bulk historical data. Map to bills, roll_call_votes, member_votes tables.

- [ ] **Step 2: Write test_votes.py**

Test bill parsing, vote position mapping, subject extraction.

- [ ] **Step 3: Commit**

---

### Task 7: Pay to Play Score Calculator

**Files:**
- Create: `etl/alignment.py`
- Create: `tests/test_alignment.py`

- [ ] **Step 1: Write alignment.py**

For each legislator: identify top funding industries from contributions. Find bills relevant to those industries via lobbying_bills + bill subjects. Determine industry preferred outcome (support/oppose from lobbying data). Calculate alignment = aligned_votes / relevant_votes. Weight by dollar amount. Compute confidence level. Generate pay_to_play_scores and legislator_scores.

- [ ] **Step 2: Write test_alignment.py**

Test with synthetic data: known contributions + known votes = expected alignment. Test edge cases: no relevant votes, single industry, party baseline.

- [ ] **Step 3: Commit**

---

### Task 8: FastAPI Service

**Files:**
- Create: `app/main.py`
- Create: `app/api/__init__.py`
- Create: `app/api/legislators.py`
- Create: `app/api/scores.py`
- Create: `tests/test_api.py`

- [ ] **Step 1: Write main.py with lifespan, health check, scheduler**

APScheduler for nightly ETL jobs. Lifespan manages DB pool.

- [ ] **Step 2: Write API routes**

GET /health, GET /api/legislators (search by name/state/zip), GET /api/legislators/{bioguide_id} (full profile with scores), GET /api/leaderboard (ranked by Pay to Play score), GET /api/industries (taxonomy browse).

- [ ] **Step 3: Write test_api.py**

Test all endpoints with seeded test data.

- [ ] **Step 4: Commit**

---

### Task 9: Data Verification Script

**Files:**
- Create: `scripts/verify_data.py`

- [ ] **Step 1: Write verification script**

Pick 5 known legislators. Trace: money -> industry -> bill -> vote. Verify linkage is correct. Output human-readable report.

- [ ] **Step 2: Commit**

---

## Dependency Order

1. Task 1 (Docker) -- no deps
2. Task 2 (Schema + DB) -- needs Task 1
3. Task 3 (Identity) -- needs Task 2
4. Task 4 (Industry) -- needs Task 2
5. Task 5 (FEC Sync) -- needs Task 2, 3
6. Task 6 (Congress Votes) -- needs Task 2, 3
7. Task 7 (Alignment) -- needs Task 5, 6
8. Task 8 (FastAPI) -- needs Task 2
9. Task 9 (Verification) -- needs all above

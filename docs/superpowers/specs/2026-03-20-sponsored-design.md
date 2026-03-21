# SPONSORED -- Who Bought Your Politicians?

> A public-good transparency tool that makes campaign finance data visceral, shareable, and impossible to ignore.

## Project Vision

Takes publicly available campaign finance records, lobbying disclosures, and voting records -- data across a dozen government databases -- and stitches them together into a single, brutally honest view of who is funding elected officials and how that money correlates with their votes.

The NASCAR visualization is the hook. The data pipeline is the engine. The viral shareability is the distribution strategy.

**Open source. No ads. No paywall. No monetization.**

## Engagement Tiers

### Tier 1: Viral Entry Points
- **"Guess Who Bought Them"** quiz mode -- show politician, guess top donor industry
- **"The Receipt"** -- shareable card with zip code lookup showing your reps' donor line items
- **"Price Per Voter"** -- industry contributions divided by district population

### Tier 2: Engagement Loops
- **"The Auction Block"** leaderboard -- all Congress members ranked by Pay to Play Score
- **"Dead On or Dead Wrong"** prediction game -- predict votes based on donor interests
- **"Follow the Money"** investigation mode -- company/org/industry/bill exploration

### Tier 3: Community
- **Watchdog Alerts** -- push notifications for new filings, upcoming votes
- **Wall of Shame/Fame** -- community-nominated highlights

## Data Architecture

### Data Sources
1. **OpenFEC API** (api.open.fec.gov) -- real-time campaign finance
2. **OpenSecrets Bulk Data** -- enriched/industry-coded contributions
3. **FEC Bulk Downloads** -- historical individual contributions
4. **Congress.gov API** -- official voting records
5. **unitedstates/congress** (GitHub) -- bulk vote scrapers
6. **unitedstates/congress-legislators** (GitHub) -- ID crosswalk
7. **VoteView** -- DW-NOMINATE ideology scores (optional)
8. **Stanford DIME** -- 850M+ records with ideology scores (optional)

### Identity Resolution
BioGuide ID <-> FEC Candidate ID <-> OpenSecrets CRP ID
Crosswalk via congress-legislators YAML + CRP_IDs.xls

### Topic Mapping
Industry Code (CRP) -> Policy Area (LoC) -> Bill -> Roll Call Vote

## Pay to Play Score Methodology

1. Identify politician's top funding industries (CRP industry codes)
2. Identify bills relevant to those industries (LobbyBill table)
3. Determine industry's preferred outcome (lobbying support/oppose indicators)
4. Calculate alignment: aligned_votes / relevant_votes x 100
5. Context: weight by dollar amount, confidence interval, party baseline comparison

## Tech Stack

- **Frontend:** Next.js 14+ (App Router), React Server Components, D3.js, Tailwind, Framer Motion
- **Backend/Data:** PostgreSQL, Python ETL scripts, Redis caching
- **Infrastructure:** Docker (homelab), GitHub Actions for ETL scheduling

## Database Schema

Core tables: legislators, contributions, industries, lobbying_filings, lobbying_bills, bills, roll_call_votes, member_votes, pay_to_play_scores, legislator_scores

## Phase Plan

1. **Data Foundation** -- PostgreSQL schema, ETL scripts, ID crosswalk, data verification
2. **Pay to Play Score Engine** -- topic mapper, alignment calculation, leaderboard
3. **Core Frontend** -- zip lookup, profile pages, NASCAR cards, leaderboards
4. **Viral Mechanics** -- OG images, quiz game, share cards
5. **Engagement Loops** -- predictions, alerts, investigation mode

## Legal Notes

- FEC data: public domain
- OpenSecrets: CC BY-NC-SA 3.0 (non-commercial, attribution required)
- Congress.gov: public domain
- unitedstates/congress: CC0
- Required disclaimer about correlation vs causation

-- SPONSORED: Campaign Finance Transparency Database Schema
-- All tables use bioguide_id as the canonical legislator identifier

-- ============================================================
-- CORE ENTITIES
-- ============================================================

CREATE TABLE IF NOT EXISTS legislators (
    bioguide_id TEXT PRIMARY KEY,
    opensecrets_id TEXT,
    fec_ids TEXT[],
    govtrack_id INTEGER,
    votesmart_id INTEGER,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    party TEXT,
    state TEXT,
    district TEXT,
    chamber TEXT CHECK (chamber IN ('house', 'senate')),
    in_office BOOLEAN DEFAULT FALSE,
    photo_url TEXT,
    birthday DATE,
    gender TEXT,
    wikipedia_id TEXT,
    ballotpedia_id TEXT,
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_legislators_opensecrets ON legislators(opensecrets_id);
CREATE INDEX IF NOT EXISTS idx_legislators_state ON legislators(state);
CREATE INDEX IF NOT EXISTS idx_legislators_party ON legislators(party);
CREATE INDEX IF NOT EXISTS idx_legislators_chamber ON legislators(chamber);
CREATE INDEX IF NOT EXISTS idx_legislators_in_office ON legislators(in_office);
CREATE INDEX IF NOT EXISTS idx_legislators_name ON legislators(last_name, first_name);

-- ============================================================
-- INDUSTRY TAXONOMY (from OpenSecrets CRP Categories)
-- ============================================================

CREATE TABLE IF NOT EXISTS industries (
    code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    sector TEXT,
    sector_name TEXT,
    parent_industry TEXT
);

CREATE INDEX IF NOT EXISTS idx_industries_sector ON industries(sector);

-- ============================================================
-- MONEY: CONTRIBUTIONS
-- ============================================================

CREATE TABLE IF NOT EXISTS contributions (
    id BIGSERIAL PRIMARY KEY,
    contributor_name TEXT,
    contributor_employer TEXT,
    contributor_occupation TEXT,
    crp_industry_code TEXT REFERENCES industries(code),
    amount DECIMAL(12, 2) NOT NULL,
    date DATE,
    recipient_fec_id TEXT,
    recipient_bioguide_id TEXT REFERENCES legislators(bioguide_id),
    committee_id TEXT,
    contribution_type TEXT,
    cycle INTEGER,
    transaction_id TEXT,
    is_individual BOOLEAN DEFAULT TRUE,
    state TEXT,
    zip_code TEXT
);

CREATE INDEX IF NOT EXISTS idx_contributions_recipient ON contributions(recipient_bioguide_id);
CREATE INDEX IF NOT EXISTS idx_contributions_industry ON contributions(crp_industry_code);
CREATE INDEX IF NOT EXISTS idx_contributions_cycle ON contributions(cycle);
CREATE INDEX IF NOT EXISTS idx_contributions_date ON contributions(date);
CREATE INDEX IF NOT EXISTS idx_contributions_fec_id ON contributions(recipient_fec_id);
CREATE INDEX IF NOT EXISTS idx_contributions_amount ON contributions(amount);
CREATE INDEX IF NOT EXISTS idx_contributions_type ON contributions(contribution_type);

-- ============================================================
-- LOBBYING
-- ============================================================

CREATE TABLE IF NOT EXISTS lobbying_filings (
    id BIGSERIAL PRIMARY KEY,
    registrant_name TEXT,
    client_name TEXT,
    crp_industry_code TEXT REFERENCES industries(code),
    amount DECIMAL(12, 2),
    year INTEGER,
    issue_codes TEXT[],
    specific_issues TEXT,
    filing_type TEXT,
    filing_date DATE
);

CREATE INDEX IF NOT EXISTS idx_lobbying_industry ON lobbying_filings(crp_industry_code);
CREATE INDEX IF NOT EXISTS idx_lobbying_year ON lobbying_filings(year);
CREATE INDEX IF NOT EXISTS idx_lobbying_client ON lobbying_filings(client_name);

CREATE TABLE IF NOT EXISTS lobbying_bills (
    id BIGSERIAL PRIMARY KEY,
    filing_id BIGINT REFERENCES lobbying_filings(id) ON DELETE CASCADE,
    bill_id TEXT,
    congress INTEGER,
    position TEXT CHECK (position IN ('support', 'oppose', 'unknown'))
);

CREATE INDEX IF NOT EXISTS idx_lobbying_bills_bill ON lobbying_bills(bill_id);
CREATE INDEX IF NOT EXISTS idx_lobbying_bills_filing ON lobbying_bills(filing_id);

-- ============================================================
-- VOTES: BILLS AND ROLL CALLS
-- ============================================================

CREATE TABLE IF NOT EXISTS bills (
    bill_id TEXT PRIMARY KEY,
    congress INTEGER NOT NULL,
    bill_type TEXT,
    number INTEGER,
    title TEXT,
    short_title TEXT,
    subjects TEXT[],
    policy_area TEXT,
    latest_action TEXT,
    latest_action_date DATE,
    sponsor_bioguide_id TEXT REFERENCES legislators(bioguide_id),
    introduced_date DATE,
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_bills_congress ON bills(congress);
CREATE INDEX IF NOT EXISTS idx_bills_policy_area ON bills(policy_area);
CREATE INDEX IF NOT EXISTS idx_bills_sponsor ON bills(sponsor_bioguide_id);

CREATE TABLE IF NOT EXISTS roll_call_votes (
    vote_id TEXT PRIMARY KEY,
    bill_id TEXT REFERENCES bills(bill_id),
    chamber TEXT CHECK (chamber IN ('house', 'senate')),
    congress INTEGER,
    session TEXT,
    vote_number INTEGER,
    date DATE,
    question TEXT,
    result TEXT,
    yes_count INTEGER,
    no_count INTEGER,
    not_voting_count INTEGER,
    description TEXT
);

CREATE INDEX IF NOT EXISTS idx_votes_bill ON roll_call_votes(bill_id);
CREATE INDEX IF NOT EXISTS idx_votes_chamber ON roll_call_votes(chamber);
CREATE INDEX IF NOT EXISTS idx_votes_date ON roll_call_votes(date);
CREATE INDEX IF NOT EXISTS idx_votes_congress ON roll_call_votes(congress);

CREATE TABLE IF NOT EXISTS member_votes (
    vote_id TEXT REFERENCES roll_call_votes(vote_id) ON DELETE CASCADE,
    bioguide_id TEXT REFERENCES legislators(bioguide_id),
    position TEXT CHECK (position IN ('Yea', 'Nay', 'Not Voting', 'Present')),
    PRIMARY KEY (vote_id, bioguide_id)
);

CREATE INDEX IF NOT EXISTS idx_member_votes_legislator ON member_votes(bioguide_id);
CREATE INDEX IF NOT EXISTS idx_member_votes_position ON member_votes(position);

-- ============================================================
-- PAY TO PLAY SCORES
-- ============================================================

CREATE TABLE IF NOT EXISTS pay_to_play_scores (
    bioguide_id TEXT REFERENCES legislators(bioguide_id),
    cycle INTEGER,
    industry_code TEXT REFERENCES industries(code),
    total_contributions DECIMAL(12, 2),
    relevant_votes INTEGER DEFAULT 0,
    aligned_votes INTEGER DEFAULT 0,
    alignment_pct DECIMAL(5, 2),
    confidence TEXT CHECK (confidence IN ('low', 'medium', 'high')),
    computed_at TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (bioguide_id, cycle, industry_code)
);

CREATE INDEX IF NOT EXISTS idx_ptp_cycle ON pay_to_play_scores(cycle);
CREATE INDEX IF NOT EXISTS idx_ptp_alignment ON pay_to_play_scores(alignment_pct DESC);

CREATE TABLE IF NOT EXISTS legislator_scores (
    bioguide_id TEXT REFERENCES legislators(bioguide_id),
    cycle INTEGER,
    overall_alignment_pct DECIMAL(5, 2),
    weighted_alignment_pct DECIMAL(5, 2),
    total_contributions DECIMAL(14, 2),
    top_industries JSONB,
    rank_overall INTEGER,
    rank_in_party INTEGER,
    rank_in_state INTEGER,
    party_avg_alignment DECIMAL(5, 2),
    computed_at TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (bioguide_id, cycle)
);

CREATE INDEX IF NOT EXISTS idx_scores_cycle ON legislator_scores(cycle);
CREATE INDEX IF NOT EXISTS idx_scores_rank ON legislator_scores(rank_overall);
CREATE INDEX IF NOT EXISTS idx_scores_alignment ON legislator_scores(weighted_alignment_pct DESC);

-- ============================================================
-- ETL TRACKING
-- ============================================================

CREATE TABLE IF NOT EXISTS etl_runs (
    id BIGSERIAL PRIMARY KEY,
    source TEXT NOT NULL,
    started_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP,
    status TEXT CHECK (status IN ('running', 'completed', 'failed')),
    records_processed INTEGER DEFAULT 0,
    error_message TEXT
);

CREATE INDEX IF NOT EXISTS idx_etl_source ON etl_runs(source);
CREATE INDEX IF NOT EXISTS idx_etl_status ON etl_runs(status);

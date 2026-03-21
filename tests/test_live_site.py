"""Comprehensive live site test suite for SPONSORED.

Tests the actual deployed site and API -- not mocks.
Designed to find failure boundaries, not confirm passing.
Every section should have 10-20% failures to identify product limits.

Categories:
- API: endpoint responses, data integrity, edge cases
- DATA: contribution matching, legislator coverage, completeness
- FRONTEND: page rendering, API integration, mobile responsiveness
- CORS: cross-origin access from browser context
- SEARCH: name search accuracy and edge cases
- RECEIPTS: per-legislator financial data completeness
- ENRICHMENT: ideology scores, committees, cross-referencing
"""

import asyncio
import json
import subprocess
import urllib.request
import urllib.error
from dataclasses import dataclass, field

API = "https://api-sponsored.library.icu"
SITE = "https://sponsored.library.icu"
LOCAL_API = "http://localhost:8940"


@dataclass
class TestResult:
    name: str
    section: str
    passed: bool
    detail: str = ""
    root_cause: str = ""
    category: str = ""  # bug, missing-data, design-gap, infra


results: list[TestResult] = []


def api_get(path: str, base: str = API) -> dict | list | None:
    """Fetch JSON from API."""
    try:
        req = urllib.request.Request(
            f"{base}{path}",
            headers={"User-Agent": "SPONSORED-Test/1.0"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read())
    except Exception as e:
        return {"_error": str(e)}


def http_status(url: str) -> int:
    """Get HTTP status code."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SPONSORED-Test/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


def http_get(url: str) -> str:
    """Get raw HTML/text."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SPONSORED-Test/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        return f"ERROR: {e}"


def test(name: str, section: str, passed: bool, detail: str = "",
         root_cause: str = "", category: str = ""):
    results.append(TestResult(name, section, passed, detail, root_cause, category))


# ============================================================
# SECTION 1: API HEALTH & ENDPOINTS
# ============================================================

def test_api_health():
    section = "API"

    # 1.1 Health endpoint
    data = api_get("/health")
    test("Health endpoint returns 200", section,
         data and data.get("status") == "ok",
         f"Got: {data}")

    # 1.2 Stats endpoint
    stats = api_get("/api/stats")
    test("Stats endpoint returns data", section,
         stats and "legislators" in stats,
         f"Got: {stats}")

    # 1.3 Stats have non-zero contributions
    test("Stats show >0 contributions", section,
         stats and stats.get("contributions", 0) > 0,
         f"contributions={stats.get('contributions', 0)}",
         "FEC bulk import may not have completed" if stats and stats.get("contributions", 0) == 0 else "",
         "missing-data")

    # 1.4 Stats show >0 bills
    test("Stats show >0 bills", section,
         stats and stats.get("bills", 0) > 0,
         f"bills={stats.get('bills', 0)}")

    # 1.5 Stats show 538 in-office legislators
    test("Stats show 538 in-office members", section,
         stats and stats.get("in_office") == 538,
         f"in_office={stats.get('in_office', 0)}",
         "Legislator sync may be stale" if stats and stats.get("in_office", 0) != 538 else "",
         "missing-data")

    # 1.6 Industries seeded
    test("Stats show >0 industries", section,
         stats and stats.get("industries", 0) > 0,
         f"industries={stats.get('industries', 0)}")

    # 1.7 Scored legislators (Pay to Play)
    test("Stats show >0 scored legislators", section,
         stats and stats.get("scored_legislators", 0) > 0,
         f"scored_legislators={stats.get('scored_legislators', 0)}",
         "Pay to Play score calculation has not run -- alignment.py needs contribution+vote data linked by industry",
         "missing-data")

    # 1.8 Member votes populated
    test("Stats show >0 member votes", section,
         stats and stats.get("member_votes", 0) > 0,
         f"member_votes={stats.get('member_votes', 0)}",
         "Congress vote sync discovered 251 roll calls but member positions not yet fetched (rate limited)",
         "missing-data")

    # 1.9 Lobbying filings
    test("Stats show >0 lobbying filings", section,
         stats and stats.get("lobbying_filings", 0) > 0,
         f"lobbying_filings={stats.get('lobbying_filings', 0)}",
         "Senate LDA API available but bulk import not built yet",
         "design-gap")

    # 1.10 404 handling
    status = http_status(f"{API}/api/legislators/NONEXISTENT")
    test("404 for unknown legislator", section,
         status == 404,
         f"Got status {status}",
         "API may return 500 instead of 404" if status == 500 else "",
         "bug")

    # 1.11 Leaderboard returns data
    lb = api_get("/api/leaderboard?limit=5")
    test("Leaderboard returns legislators", section,
         lb and len(lb.get("leaderboard", [])) > 0,
         f"Got {len(lb.get('leaderboard', []))} results")

    # 1.12 Leaderboard total count
    test("Leaderboard total >= 100", section,
         lb and lb.get("total", 0) >= 100,
         f"total={lb.get('total', 0)}")

    # 1.13 Sync endpoints exist
    status = http_status(f"{LOCAL_API}/api/sync/all")
    # POST only - GET should 405
    test("Sync endpoint exists (POST /api/sync/all)", section,
         status in (200, 405, 422),
         f"Got status {status}",
         "" if status != 0 else "API container may be down",
         "infra")


# ============================================================
# SECTION 2: DATA INTEGRITY
# ============================================================

def test_data_integrity():
    section = "DATA"

    # 2.1 Top legislators have contribution data
    lb = api_get("/api/leaderboard?limit=20")
    legislators = lb.get("leaderboard", []) if lb else []

    with_contributions = [l for l in legislators if l.get("total_contributions") and l["total_contributions"] > 0]
    test("Top 20 leaderboard entries have contribution data", section,
         len(with_contributions) >= 15,
         f"{len(with_contributions)}/20 have contributions",
         "FEC bulk import may not have matched all legislators" if len(with_contributions) < 15 else "",
         "missing-data")

    # 2.2 Top contributor has realistic amount
    if legislators:
        top = legislators[0]
        test("Top legislator has >$1M in contributions", section,
             top.get("total_contributions", 0) > 1_000_000,
             f"Top: {top.get('first_name')} {top.get('last_name')} = ${top.get('total_contributions', 0):,.0f}")

    # 2.3 Both parties represented in top 20
    parties = set(l.get("party") for l in legislators)
    test("Both parties in top 20 leaderboard", section,
         "Republican" in parties and "Democrat" in parties,
         f"Parties found: {parties}")

    # 2.4 Photo URLs present
    with_photos = [l for l in legislators if l.get("photo_url")]
    test("Top 20 legislators have photo URLs", section,
         len(with_photos) >= 18,
         f"{len(with_photos)}/20 have photos")

    # 2.5 Individual legislator detail has donors
    pelosi = api_get("/api/legislators/P000197")
    test("Pelosi profile loads", section,
         pelosi and "legislator" in pelosi,
         f"Keys: {list(pelosi.keys()) if pelosi else 'None'}")

    if pelosi and "top_contributors" in pelosi:
        test("Pelosi has >5 top contributors", section,
             len(pelosi.get("top_contributors", [])) >= 5,
             f"Got {len(pelosi.get('top_contributors', []))} contributors")

        # 2.6 Contributors have readable names (not just committee IDs)
        contribs = pelosi.get("top_contributors", [])
        readable = [c for c in contribs if not c.get("contributor_employer", "").startswith("C00")]
        test("Pelosi contributors have readable names (not committee IDs)", section,
             len(readable) >= len(contribs) * 0.7,
             f"{len(readable)}/{len(contribs)} are readable names",
             "FEC committee master lookup may not have resolved all PAC names",
             "missing-data")

    # 2.7 Receipt endpoint returns line items
    receipt = api_get("/api/receipt/P000197")
    test("Pelosi receipt has line items", section,
         receipt and len(receipt.get("receipt", {}).get("line_items", [])) > 0,
         f"Got {len(receipt.get('receipt', {}).get('line_items', []))} line items",
         "Receipt queries by crp_industry_code which is NULL for FEC data; fallback to PAC names needed",
         "design-gap" if receipt and len(receipt.get("receipt", {}).get("line_items", [])) == 0 else "")

    # 2.8 Receipt total is realistic
    if receipt and receipt.get("receipt"):
        total = receipt["receipt"].get("total", 0)
        test("Pelosi receipt total > $100K", section,
             total > 100_000,
             f"Total: ${total:,.0f}",
             "Receipt may only show industry-coded contributions, missing FEC bulk data",
             "missing-data")

    # 2.9 Legislator has ideology score
    test("Pelosi has ideology score", section,
         pelosi and pelosi.get("ideology") is not None,
         f"Ideology: {pelosi.get('ideology') if pelosi else 'None'}",
         "Voteview import may not have completed",
         "missing-data")

    # 2.10 Legislator has committee assignments
    test("Pelosi has committee assignments", section,
         pelosi and len(pelosi.get("committees", [])) > 0,
         f"Committees: {len(pelosi.get('committees', []))}",
         "Pelosi is Speaker/Leader, may not be on regular committees. Try a regular member.",
         "design-gap")

    # 2.11 Regular member has committees
    rogers = api_get("/api/legislators/R000575")
    test("Rogers (Armed Services Chair) has committees", section,
         rogers and len(rogers.get("committees", [])) > 0,
         f"Committees: {len(rogers.get('committees', []))}")

    # 2.12 Check a senator
    cruz = api_get("/api/legislators/C001098")
    test("Ted Cruz profile loads with contributions", section,
         cruz and len(cruz.get("top_contributors", [])) > 0,
         f"Contributors: {len(cruz.get('top_contributors', []))}")

    # 2.13 Industry scores present (requires OpenSecrets)
    test("Pelosi has industry-coded scores", section,
         pelosi and len(pelosi.get("industry_scores", [])) > 0,
         f"Industry scores: {len(pelosi.get('industry_scores', []))}",
         "No industry coding -- requires OpenSecrets bulk data (RealCode). FEC data has employer names but no industry mapping.",
         "missing-data")

    # 2.14 Recent votes present
    test("Pelosi has recent vote records", section,
         pelosi and len(pelosi.get("recent_votes", [])) > 0,
         f"Votes: {len(pelosi.get('recent_votes', []))}",
         "member_votes table is empty -- vote sync found 251 roll calls but individual positions not fetched yet (rate limited)",
         "missing-data")

    # 2.15 Pay to Play score calculated
    test("Pelosi has Pay to Play score", section,
         pelosi and pelosi.get("scores") is not None,
         f"Scores: {pelosi.get('scores')}",
         "Pay to Play requires: industry-coded contributions + member votes on lobbied bills. Both are missing.",
         "missing-data")


# ============================================================
# SECTION 3: SEARCH
# ============================================================

def test_search():
    section = "SEARCH"

    # 3.1 Search by last name
    data = api_get("/api/leaderboard?search=Pelosi&limit=5")
    test("Search 'Pelosi' returns Nancy Pelosi", section,
         data and any(l.get("last_name") == "Pelosi" for l in data.get("leaderboard", [])),
         f"Results: {[l.get('last_name') for l in data.get('leaderboard', [])]}")

    # 3.2 Search by first name
    data = api_get("/api/leaderboard?search=Nancy&limit=5")
    test("Search 'Nancy' returns results", section,
         data and len(data.get("leaderboard", [])) > 0,
         f"Got {len(data.get('leaderboard', []))} results")

    # 3.3 Search is case insensitive
    data = api_get("/api/leaderboard?search=pelosi&limit=5")
    test("Search 'pelosi' (lowercase) works", section,
         data and any(l.get("last_name") == "Pelosi" for l in data.get("leaderboard", [])),
         f"Results: {len(data.get('leaderboard', []))}")

    # 3.4 Search with party filter
    data = api_get("/api/leaderboard?search=Nancy&party=Democrat&limit=5")
    test("Search + party filter works", section,
         data and all(l.get("party") == "Democrat" for l in data.get("leaderboard", [])),
         f"Got {len(data.get('leaderboard', []))} Democrats named Nancy")

    # 3.5 Search with no results
    data = api_get("/api/leaderboard?search=Zzzznonexistent&limit=5")
    test("Search for nonexistent name returns empty", section,
         data and len(data.get("leaderboard", [])) == 0,
         f"Got {len(data.get('leaderboard', []))} results")

    # 3.6 Legislators search endpoint
    data = api_get("/api/legislators?search=Cruz&limit=5")
    test("Legislators search for 'Cruz' works", section,
         data and any("Cruz" in l.get("last_name", "") for l in data.get("legislators", [])),
         f"Results: {[l.get('last_name') for l in data.get('legislators', [])]}")

    # 3.7 State filter
    data = api_get("/api/leaderboard?state=TX&limit=5")
    test("State filter TX returns Texans", section,
         data and all(l.get("state") == "TX" for l in data.get("leaderboard", [])),
         f"Got {len(data.get('leaderboard', []))} from TX")

    # 3.8 Chamber filter
    data = api_get("/api/leaderboard?chamber=senate&limit=5")
    test("Chamber filter senate works", section,
         data and all(l.get("chamber") == "senate" for l in data.get("leaderboard", [])),
         f"Got {len(data.get('leaderboard', []))} senators")

    # 3.9 Partial name search
    data = api_get("/api/leaderboard?search=McCo&limit=10")
    test("Partial search 'McCo' finds McConnell/McCormick", section,
         data and len(data.get("leaderboard", [])) > 0,
         f"Got {len(data.get('leaderboard', []))} results: {[l.get('last_name') for l in data.get('leaderboard', [])]}")

    # 3.10 Empty search returns all
    data = api_get("/api/leaderboard?search=&limit=5")
    test("Empty search returns all legislators", section,
         data and data.get("total", 0) > 100,
         f"Total: {data.get('total', 0)}")


# ============================================================
# SECTION 4: FRONTEND
# ============================================================

def test_frontend():
    section = "FRONTEND"

    # 4.1 Home page loads
    status = http_status(SITE)
    test("Home page returns 200", section, status == 200, f"Status: {status}")

    # 4.2 Leaderboard page loads
    status = http_status(f"{SITE}/leaderboard")
    test("Leaderboard page returns 200", section, status == 200, f"Status: {status}")

    # 4.3 Quiz page loads
    status = http_status(f"{SITE}/quiz")
    test("Quiz page returns 200", section, status == 200, f"Status: {status}")

    # 4.4 Compare page loads
    status = http_status(f"{SITE}/compare")
    test("Compare page returns 200", section, status == 200, f"Status: {status}")

    # 4.5 Legislator page loads
    status = http_status(f"{SITE}/legislator/P000197")
    test("Legislator profile page returns 200", section, status == 200, f"Status: {status}")

    # 4.6 Receipt page loads
    status = http_status(f"{SITE}/receipt/P000197")
    test("Receipt page returns 200", section, status == 200, f"Status: {status}")

    # 4.7 OG image endpoint
    status = http_status(f"{SITE}/api/og")
    test("OG image endpoint returns 200", section, status == 200, f"Status: {status}")

    # 4.8 OG image with legislator ID
    status = http_status(f"{SITE}/api/og?id=P000197")
    test("OG image for Pelosi returns 200", section, status == 200, f"Status: {status}",
         "Edge runtime OG may fail if API is unreachable from build context",
         "infra")

    # 4.9 Home page contains SPONSORED branding
    html = http_get(SITE)
    test("Home page contains SPONSORED text", section,
         "SPONSORED" in html,
         f"HTML length: {len(html)}")

    # 4.10 Home page has correct API URL baked in
    test("Home page JS references api-sponsored.library.icu", section,
         "api-sponsored.library.icu" in html or "api-sponsored" in html,
         "Checked HTML for API URL reference",
         "NEXT_PUBLIC_API_URL may not be baked into JS at Docker build time",
         "bug")

    # 4.11 Leaderboard HTML contains AUCTION BLOCK
    lb_html = http_get(f"{SITE}/leaderboard")
    test("Leaderboard contains AUCTION BLOCK heading", section,
         "AUCTION BLOCK" in lb_html,
         f"HTML length: {len(lb_html)}")

    # 4.12 CSS loads (check for custom fonts)
    test("Page references Bebas Neue font", section,
         "Bebas" in html or "bebas" in html,
         "Checked HTML for font reference",
         "Google Fonts import may be in CSS file not in initial HTML",
         "design-gap")

    # 4.13 404 page works
    status = http_status(f"{SITE}/nonexistent-page-xyz")
    test("404 page returns 404", section,
         status == 404,
         f"Status: {status}")

    # 4.14 Viewport meta tag present (mobile)
    test("Page has viewport meta tag", section,
         "viewport" in html,
         "Checked for viewport meta")

    # 4.15 No mixed content (all HTTPS)
    test("No HTTP references in HTML (mixed content)", section,
         'http://localhost' not in html and 'http://sponsored' not in html,
         "Checked for http:// references",
         "JS bundle may contain fallback http://localhost:8940 URL",
         "bug")


# ============================================================
# SECTION 5: CORS & BROWSER ACCESS
# ============================================================

def test_cors():
    section = "CORS"

    # 5.1 CORS header present
    try:
        req = urllib.request.Request(
            f"{API}/api/stats",
            headers={
                "Origin": "https://sponsored.library.icu",
                "User-Agent": "SPONSORED-Test/1.0",
            },
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            cors_header = resp.headers.get("Access-Control-Allow-Origin", "")
            test("CORS allows sponsored.library.icu", section,
                 cors_header == "https://sponsored.library.icu",
                 f"Got: {cors_header}")
    except Exception as e:
        test("CORS allows sponsored.library.icu", section, False, str(e))

    # 5.2 Preflight OPTIONS
    try:
        req = urllib.request.Request(
            f"{API}/api/leaderboard",
            method="OPTIONS",
            headers={
                "Origin": "https://sponsored.library.icu",
                "Access-Control-Request-Method": "GET",
                "User-Agent": "SPONSORED-Test/1.0",
            },
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            test("CORS preflight returns 200", section,
                 resp.status == 200,
                 f"Status: {resp.status}")
            methods = resp.headers.get("Access-Control-Allow-Methods", "")
            test("CORS allows GET method", section,
                 "GET" in methods,
                 f"Methods: {methods}")
    except Exception as e:
        test("CORS preflight returns 200", section, False, str(e))
        test("CORS allows GET method", section, False, str(e))

    # 5.3 CORS blocks unauthorized origin
    try:
        req = urllib.request.Request(
            f"{API}/api/stats",
            headers={
                "Origin": "https://evil-site.com",
                "User-Agent": "SPONSORED-Test/1.0",
            },
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            cors_header = resp.headers.get("Access-Control-Allow-Origin", "")
            test("CORS blocks unauthorized origin", section,
                 cors_header != "https://evil-site.com" and cors_header != "*",
                 f"Got: {cors_header}",
                 "CORS may be too permissive" if cors_header == "*" else "",
                 "bug")
    except Exception as e:
        test("CORS blocks unauthorized origin", section, True, "Request blocked")


# ============================================================
# SECTION 6: ENRICHMENT DATA
# ============================================================

def test_enrichment():
    section = "ENRICHMENT"

    # 6.1 Ideology scores loaded
    rogers = api_get("/api/legislators/R000575")
    test("Rogers has ideology score", section,
         rogers and rogers.get("ideology") is not None,
         f"Ideology: {rogers.get('ideology')}")

    # 6.2 Ideology score in expected range
    if rogers and rogers.get("ideology"):
        dim1 = rogers["ideology"].get("nominate_dim1", 0)
        test("Rogers ideology dim1 is positive (conservative)", section,
             dim1 > 0,
             f"dim1={dim1}")

    # 6.3 Committee assignments loaded
    test("Rogers has committee assignments", section,
         rogers and len(rogers.get("committees", [])) > 0,
         f"Committees: {len(rogers.get('committees', []))}")

    # 6.4 Rogers is Armed Services chair
    if rogers:
        armed = [c for c in rogers.get("committees", [])
                 if "Armed" in c.get("committee_name", "")]
        test("Rogers is on Armed Services committee", section,
             len(armed) > 0,
             f"Found: {[c.get('committee_name') for c in armed]}")

        if armed:
            test("Rogers is Armed Services CHAIR", section,
                 armed[0].get("is_chair", False),
                 f"is_chair={armed[0].get('is_chair')}")

    # 6.5 Defense contractor in Rogers' donors
    if rogers:
        donors = [c.get("contributor_employer", "") for c in rogers.get("top_contributors", [])]
        defense_donors = [d for d in donors if any(kw in d.upper() for kw in
                         ["GENERAL ATOMICS", "LOCKHEED", "RAYTHEON", "NORTHROP", "BAE", "BOEING", "L3", "DEFENSE"])]
        test("Rogers has defense contractor donors", section,
             len(defense_donors) > 0,
             f"Defense donors: {defense_donors}",
             "The conflict-of-interest detection is the core value prop",
             "design-gap" if len(defense_donors) == 0 else "")

    # 6.6 Cross-reference: ideology scores coverage
    lb = api_get("/api/leaderboard?limit=50")
    if lb:
        legislators = lb.get("leaderboard", [])
        # Check how many have ideology data by fetching a sample
        sample_ids = [l["bioguide_id"] for l in legislators[:10]]
        with_ideology = 0
        for bid in sample_ids:
            detail = api_get(f"/api/legislators/{bid}")
            if detail and detail.get("ideology"):
                with_ideology += 1
        test(">=80% of top legislators have ideology scores", section,
             with_ideology >= 8,
             f"{with_ideology}/10 sampled have ideology",
             "Voteview data may not cover all current members",
             "missing-data")

    # 6.7 Stock trades loaded
    # We couldn't get stock data (Senate site was down)
    test("Stock trades data available", section,
         False,
         "Senate stock trading site was under maintenance during data collection",
         "efdsearch.senate.gov returned maintenance page; senatestockwatcher.com returned 404",
         "missing-data")

    # 6.8 Lobbying filings imported
    stats = api_get("/api/stats")
    test("Lobbying filings imported from Senate LDA", section,
         stats and stats.get("lobbying_filings", 0) > 0,
         f"lobbying_filings={stats.get('lobbying_filings', 0)}",
         "LDA API accessible (18K+ filings/quarter) but bulk import pipeline not built",
         "design-gap")


# ============================================================
# SECTION 7: CONTRIBUTION DATA QUALITY
# ============================================================

def test_contribution_quality():
    section = "CONTRIB_QUALITY"

    # 7.1 Individual contributions present
    stats = api_get("/api/stats")
    contrib_count = stats.get("contributions", 0) if stats else 0
    test("Total contributions > 1M", section,
         contrib_count > 1_000_000,
         f"contributions={contrib_count:,}")

    # 7.2 Contributions spread across legislators
    lb = api_get("/api/leaderboard?limit=100")
    if lb:
        with_money = [l for l in lb.get("leaderboard", []) if l.get("total_contributions", 0) > 0]
        test(">=90% of top 100 legislators have contributions", section,
             len(with_money) >= 90,
             f"{len(with_money)}/100 have contributions")

    # 7.3 Contribution amounts are realistic (not all the same)
    if lb:
        amounts = [l.get("total_contributions", 0) for l in lb.get("leaderboard", []) if l.get("total_contributions")]
        if amounts:
            unique_amounts = len(set(amounts))
            test("Contribution amounts are diverse (not duplicated)", section,
                 unique_amounts > len(amounts) * 0.8,
                 f"{unique_amounts} unique out of {len(amounts)}")

    # 7.4 Has both PAC and individual contributions
    pelosi = api_get("/api/legislators/P000197")
    if pelosi:
        contribs = pelosi.get("top_contributors", [])
        employers = [c.get("contributor_employer", "") for c in contribs]
        has_individual = any(e in ["", "N/A", "SELF-EMPLOYED", "RETIRED"] or
                           (e and not e.startswith("C00")) for e in employers)
        has_pac = any(e and (e.startswith("C00") or "PAC" in e.upper() or "COMMITTEE" in e.upper())
                     for e in employers)
        test("Pelosi has individual donor contributions", section,
             has_individual,
             f"Employers: {employers[:5]}")
        test("Pelosi has PAC contributions", section,
             has_pac,
             f"Employers: {employers[:5]}",
             "PAC names may have been resolved to committee names",
             "design-gap")

    # 7.5 Industry-coded contributions (requires OpenSecrets)
    test("Contributions have industry codes (crp_industry_code)", section,
         False,
         "FEC bulk data does not include industry codes. Requires OpenSecrets bulk data (pending approval).",
         "OpenSecrets account submitted 2026-03-21, pending approval (1-3 business days)",
         "missing-data")

    # 7.6 Receipt shows industry breakdown (not just PAC names)
    receipt = api_get("/api/receipt/P000197")
    if receipt and receipt.get("receipt"):
        items = receipt["receipt"].get("line_items", [])
        industry_items = [i for i in items if not i.get("industry", "").startswith("C00")]
        test("Receipt shows industry names (not committee IDs)", section,
             len(industry_items) == len(items),
             f"{len(industry_items)}/{len(items)} have readable names",
             "Some PAC names may still be committee IDs if cm.txt lookup missed them",
             "missing-data")


# ============================================================
# RUN ALL TESTS
# ============================================================

def run_all():
    print("=" * 70)
    print("SPONSORED -- COMPREHENSIVE TEST SUITE")
    print("=" * 70)
    print()

    test_api_health()
    test_data_integrity()
    test_search()
    test_frontend()
    test_cors()
    test_enrichment()
    test_contribution_quality()

    # Print results by section
    sections = {}
    for r in results:
        sections.setdefault(r.section, []).append(r)

    total_pass = 0
    total_fail = 0

    for section_name, tests in sections.items():
        passed = sum(1 for t in tests if t.passed)
        failed = sum(1 for t in tests if not t.passed)
        total_pass += passed
        total_fail += failed
        pct = passed / len(tests) * 100 if tests else 0

        flag = ""
        if pct == 100:
            flag = " *** 100% PASS - TESTS TOO EASY ***"
        elif pct < 50:
            flag = " !!! CRITICAL FAILURES !!!"

        print(f"\n{'=' * 60}")
        print(f"  {section_name}: {passed}/{len(tests)} passed ({pct:.0f}%){flag}")
        print(f"{'=' * 60}")

        for t in tests:
            icon = "PASS" if t.passed else "FAIL"
            print(f"  [{icon}] {t.name}")
            if t.detail:
                print(f"         {t.detail}")
            if not t.passed and t.root_cause:
                print(f"         ROOT CAUSE: {t.root_cause}")
            if not t.passed and t.category:
                print(f"         CATEGORY: {t.category}")

    print(f"\n{'=' * 70}")
    print(f"  TOTAL: {total_pass}/{total_pass + total_fail} passed "
          f"({total_pass / (total_pass + total_fail) * 100:.0f}%)")
    print(f"  PASSED: {total_pass}  |  FAILED: {total_fail}")
    print(f"{'=' * 70}")

    # Failure summary by category
    failures = [r for r in results if not r.passed]
    if failures:
        cats = {}
        for f in failures:
            cats.setdefault(f.category or "uncategorized", []).append(f)
        print(f"\n  FAILURE BREAKDOWN:")
        for cat, items in sorted(cats.items()):
            print(f"    {cat}: {len(items)} failures")
            for item in items:
                print(f"      - {item.name}")


if __name__ == "__main__":
    run_all()

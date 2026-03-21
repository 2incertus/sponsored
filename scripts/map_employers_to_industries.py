#!/usr/bin/env python3
"""Map employer names to industry codes using keyword matching.

This is a stopgap until OpenSecrets bulk data (with RealCode) is available.
Maps the top employers in our contributions table to CRP industry categories
based on keyword matching against known company-industry associations.
"""

import asyncio
import logging

import asyncpg

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

DB_URL = "postgresql://sponsored:sponsored_pwd_change_me@localhost:5433/sponsored"

# Employer keyword -> CRP industry code mapping
# Based on CRP_Categories.txt standard codes
EMPLOYER_RULES = [
    # Finance
    (["GOLDMAN SACHS", "JP MORGAN", "JPMORGAN", "MORGAN STANLEY", "CITIGROUP", "CITI ",
      "BANK OF AMERICA", "WELLS FARGO", "DEUTSCHE BANK", "CREDIT SUISSE", "UBS ",
      "BARCLAYS", "HSBC", "CAPITAL ONE", "PNC ", "US BANCORP", "TRUIST",
      "CHARLES SCHWAB", "FIDELITY", "VANGUARD", "BLACKROCK", "BLACKSTONE",
      "CITADEL", "BRIDGEWATER", "AQR CAPITAL", "TWO SIGMA", "RENAISSANCE",
      "PIMCO", "STATE STREET", "NORTHERN TRUST", "BNY MELLON", "AMERIPRISE",
      "EDWARD JONES", "RAYMOND JAMES", "STIFEL", "BAIRD", "OPPENHEIMER",
      "LAZARD", "EVERCORE", "MOELIS", "CENTERVIEW", "PERELLA",
      "KKR", "CARLYLE", "APOLLO", "WARBURG", "TPG ", "BAIN CAPITAL",
      "SILVER LAKE", "ADVENT INTERNATIONAL", "GENERAL ATLANTIC",
      "LSV ASSET", "OAKTREE CAPITAL"], "F05"),  # Securities & Investment
    (["ALLSTATE", "STATE FARM", "GEICO", "PROGRESSIVE", "LIBERTY MUTUAL",
      "NATIONWIDE", "USAA ", "TRAVELERS", "AETNA", "CIGNA", "HUMANA",
      "UNITEDHEALTH", "ANTHEM", "KAISER", "BLUE CROSS", "BCBS",
      "METLIFE", "PRUDENTIAL", "AFLAC", "AIG ", "HARTFORD",
      "CHUBB", "BERKSHIRE HATHAWAY"], "F06"),  # Insurance
    (["REALOGY", "RE/MAX", "KELLER WILLIAMS", "COLDWELL BANKER", "CENTURY 21",
      "CUSHMAN", "CBRE ", "JLL ", "JONES LANG", "MARCUS & MILLICHAP",
      "ZILLOW", "REDFIN", "COMPASS REAL", "SOTHEBY", "DOUGLAS ELLIMAN",
      "HOWARD HANNA", "LONG & FOSTER"], "F07"),  # Real Estate
    (["BANK ", " BANK", "BANCORP", "FINANCIAL GROUP", "CREDIT UNION",
      "SAVINGS", "FIRST NATIONAL", "CITIZENS BANK", "FIFTH THIRD",
      "REGIONS FINANCIAL", "ZIONS", "M&T BANK", "COMERICA",
      "KEYCORP", "HUNTINGTON BANK", "SYNOVUS"], "F01"),  # Commercial Banks

    # Health
    (["PFIZER", "JOHNSON & JOHNSON", "MERCK ", "ABBVIE", "AMGEN",
      "GILEAD", "BRISTOL-MYERS", "BMS ", "ELI LILLY", "NOVARTIS",
      "ROCHE", "SANOFI", "ASTRAZENECA", "GSK ", "GLAXO",
      "BAYER ", "NOVO NORDISK", "REGENERON", "VERTEX", "BIOGEN",
      "MODERNA", "GENENTECH", "TAKEDA", "BOEHRINGER",
      "TEVA ", "MYLAN", "ALLERGAN", "CELGENE", "TREVI THERAPEUTICS"], "H04"),  # Pharma
    (["HOSPITAL", "MEDICAL CENTER", "HEALTH SYSTEM",
      "MAYO ", "CLEVELAND CLINIC", "KAISER PERMANENTE",
      "HCA ", "TENET", "COMMUNITY HEALTH", "ASCENSION",
      "PROVIDENCE HEALTH", "CEDARS-SINAI", "MOUNT SINAI",
      "MASS GENERAL", "NYU LANGONE"], "H02"),  # Hospitals
    (["DOCTOR", "PHYSICIAN", "DENTIST", "SURGEON", "MEDICAL PRACTICE",
      "DERMATOL", "CARDIOL", "ORTHOP", "PEDIATR", "PSYCHIATR",
      "OPHTHALMOL", "RADIOL", "ANESTHESI", "PATHOL",
      "NURSE", "PHYSICAL THERAP", "CHIROPRACT"], "H01"),  # Health Professionals

    # Tech / Communications
    (["GOOGLE", "ALPHABET", "MICROSOFT", "APPLE INC", "AMAZON",
      "META ", "FACEBOOK", "NVIDIA", "INTEL ", "AMD ",
      "QUALCOMM", "BROADCOM", "TEXAS INSTRUMENTS", "MICRON",
      "ORACLE", "SALESFORCE", "ADOBE", "SAP ", "INTUIT",
      "SERVICENOW", "WORKDAY", "PALANTIR", "SNOWFLAKE",
      "UBER", "LYFT", "AIRBNB", "DOORDASH", "STRIPE",
      "COINBASE", "UNISWAP", "ROBINHOOD",
      "IBM ", "CISCO", "DELL ", "HP INC", "HEWLETT",
      "ACCENTURE", "CAPGEMINI"], "B12"),  # Computer Software
    (["AT&T", "VERIZON", "T-MOBILE", "SPRINT", "CHARTER",
      "COX COMMUNICATIONS", "CENTURYLINK", "LUMEN"], "B08"),  # Telecom
    (["DISNEY", "WARNER", "NBC", "CBS ", "FOX ",
      "VIACOM", "PARAMOUNT", "SONY PICTURES",
      "NETFLIX", "SPOTIFY", "LIVE NATION",
      "NEW YORK TIMES", "WASHINGTON POST", "CNN "], "B02"),  # TV/Movies/Music

    # Energy
    (["EXXON", "CHEVRON", "CONOCOPHILLIPS", "SHELL OIL", "BP AMERICA",
      "MARATHON OIL", "MARATHON PETRO", "VALERO", "PHILLIPS 66", "HESS CORP",
      "DEVON ENERGY", "PIONEER NATURAL", "COTERRA", "EOG RESOURCES",
      "DIAMONDBACK", "CONTINENTAL RESOURCES", "APACHE CORP",
      "HALLIBURTON", "SCHLUMBERGER", "BAKER HUGHES",
      "KOCH INDUSTRIES", "ENTERPRISE PRODUCTS", "KINDER MORGAN",
      "WILLIAMS COMPANIES", "CHENIERE", "ENBRIDGE"], "E01"),  # Oil & Gas
    (["NEXTERA", "DUKE ENERGY", "SOUTHERN COMPANY", "DOMINION ENERGY",
      "EXELON", "AES CORP", "ENTERGY", "XCEL ENERGY", "WEC ENERGY",
      "EVERSOURCE", "CMS ENERGY", "AMEREN", "ALLIANT ENERGY",
      "EDISON", "PACIFIC GAS", "PG&E", "CON EDISON"], "E08"),  # Electric Utilities
    (["PEABODY ENERGY", "ARCH COAL", "CONSOL ENERGY", "ALPHA NATURAL",
      "FORESIGHT ENERGY", "RHINO RESOURCE"], "E12"),  # Coal Mining

    # Defense
    (["LOCKHEED", "RAYTHEON", "NORTHROP GRUMMAN", "BOEING",
      "GENERAL DYNAMICS", "L3HARRIS", "L3 HARRIS", "BAE SYSTEMS",
      "LEIDOS", "SAIC ", "BOOZ ALLEN", "CACI ", "MANTECH",
      "HUNTINGTON INGALLS", "TEXTRON", "GENERAL ATOMICS",
      "RTX CORP", "ELBIT", "THALES"], "D01"),  # Defense Aerospace

    # Lawyers
    (["LLP", "SIDLEY", "SKADDEN", "SULLIVAN & CROMWELL", "KIRKLAND & ELLIS",
      "LATHAM & WATKINS", "DAVIS POLK", "WACHTELL", "CRAVATH",
      "SIMPSON THACHER", "CLEARY GOTTLIEB", "PAUL WEISS",
      "GIBSON DUNN", "DEBEVOISE", "WILMER", "COVINGTON",
      "JONES DAY", "BAKER MCKENZIE", "DLA PIPER", "HOGAN LOVELLS",
      "MORGAN LEWIS", "WHITE & CASE", "MAYER BROWN",
      "AKIN GUMP", "ARNOLD & PORTER", "KING & SPALDING",
      "LIEFF CABRASER", "GREENBERG TRAURIG", "HOLLAND & KNIGHT",
      "FOLEY & LARDNER", "REED SMITH", "WINSTON & STRAWN",
      "ORRICK", "PROSKAUER", "GOODWIN PROCTER",
      "LAW OFFICE", "LAW GROUP", "LAW FIRM", "ATTORNEY"], "K01"),  # Lawyers/Law Firms

    # Labor
    (["AFL-CIO", "TEAMSTERS", "SEIU", "AFSCME", "UAW ",
      "IBEW ", "UFCW", "UNITE HERE", "LIUNA", "USW ",
      "AFT ", "NEA ", "TEACHERS UNION", "FIREFIGHTERS",
      "POLICE UNION", "FOP ", "LABORERS", "CARPENTERS UNION",
      "PLUMBERS", "SHEET METAL WORKERS", "IRONWORKERS"], "W04"),  # Public Sector Unions

    # Education
    (["UNIVERSITY", "COLLEGE ", "STANFORD", "HARVARD", "MIT ",
      "YALE ", "PRINCETON", "COLUMBIA UNIV", "CORNELL",
      "DARTMOUTH", "BROWN UNIV", "PENN STATE", "UPENN",
      "UCLA", "UCSF", "UC BERKELEY", "CALTECH",
      "NORTHWESTERN UNIV", "DUKE UNIV", "VANDERBILT",
      "GEORGETOWN", "EMORY", "RICE UNIV",
      "SCHOOL DISTRICT", "PUBLIC SCHOOLS", "SCHOOL BOARD"], "Y04"),  # Education

    # Agriculture
    (["CARGILL", "ADM ", "ARCHER DANIELS", "DEERE", "JOHN DEERE",
      "MONSANTO", "SYNGENTA", "CORTEVA", "BAYER CROP",
      "TYSON", "JBS ", "SMITHFIELD", "HORMEL", "PILGRIM",
      "CONAGRA", "GENERAL MILLS", "KELLOGG", "KRAFT HEINZ",
      "PEPSICO", "COCA-COLA", "ANHEUSER", "MOLSON"], "A01"),  # Crop Production

    # Construction
    (["LENNAR", "D.R. HORTON", "PULTEGROUP", "TOLL BROTHERS",
      "KB HOME", "MERITAGE", "TAYLOR MORRISON"], "C02"),  # Home Builders
    (["BECHTEL", "FLUOR", "AECOM", "JACOBS ENGINEERING",
      "CATERPILLAR", "VULCAN MATERIALS", "MARTIN MARIETTA"], "C01"),  # General Contractors

    # Transportation
    (["DELTA AIR", "UNITED AIRLINES", "AMERICAN AIRLINES", "SOUTHWEST AIRLINES",
      "JETBLUE", "SPIRIT AIRLINES", "FEDEX", "UPS "], "M01"),  # Air Transport
    (["GENERAL MOTORS", "FORD MOTOR", "TOYOTA", "HONDA ", "STELLANTIS",
      "CHRYSLER", "TESLA", "RIVIAN", "LUCID MOTORS"], "M02"),  # Automotive

    # Retail / Misc Business
    (["WALMART", "TARGET ", "COSTCO", "HOME DEPOT", "LOWE'S",
      "BEST BUY", "KROGER", "WALGREENS", "CVS "], "N04"),  # Retail Sales

    # Retired
    (["RETIRED", "RETIREE"], "Y02"),  # Retired

    # Government
    (["US SENATE", "US HOUSE", "CONGRESS", "DEPARTMENT OF",
      "FEDERAL GOVERNMENT", "STATE GOVERNMENT", "CITY OF ",
      "COUNTY OF ", "TOWN OF ", "GOVERNMENT"], "Y03"),  # Civil Servants
]


async def main():
    conn = await asyncpg.connect(DB_URL)

    # Get all industry codes we have
    industries = {
        r["code"]: r["name"]
        for r in await conn.fetch("SELECT code, name FROM industries")
    }
    logger.info("Loaded %d industry codes", len(industries))

    # Get top employers that have no industry code
    top_employers = await conn.fetch("""
        SELECT contributor_employer, COUNT(*) as cnt, SUM(amount) as total
        FROM contributions
        WHERE crp_industry_code IS NULL
          AND contributor_employer IS NOT NULL
          AND contributor_employer != ''
          AND contributor_employer NOT IN ('N/A', 'SELF-EMPLOYED', 'RETIRED',
              'NOT EMPLOYED', 'NONE', 'SELF', 'HOMEMAKER', 'INFORMATION REQUESTED',
              'INFORMATION REQUESTED PER BEST EFFORTS')
        GROUP BY contributor_employer
        ORDER BY total DESC
        LIMIT 5000
    """)
    logger.info("Top employers without industry codes: %d", len(top_employers))

    # Match employers to industries
    matched = 0
    total_contribs_updated = 0

    for emp_row in top_employers:
        employer = emp_row["contributor_employer"].upper()
        matched_code = None

        for keywords, code in EMPLOYER_RULES:
            if any(kw in employer for kw in keywords):
                if code in industries:
                    matched_code = code
                    break

        if matched_code:
            result = await conn.execute(
                """
                UPDATE contributions
                SET crp_industry_code = $1
                WHERE contributor_employer = $2
                  AND crp_industry_code IS NULL
                """,
                matched_code,
                emp_row["contributor_employer"],
            )
            count = int(result.split()[-1])
            total_contribs_updated += count
            matched += 1

    logger.info(
        "Matched %d employers, updated %d contributions",
        matched, total_contribs_updated,
    )

    # Verify
    coded = await conn.fetchval(
        "SELECT COUNT(*) FROM contributions WHERE crp_industry_code IS NOT NULL"
    )
    total = await conn.fetchval("SELECT COUNT(*) FROM contributions")
    logger.info(
        "Industry-coded contributions: %d / %d (%.1f%%)",
        coded, total, coded / total * 100 if total else 0,
    )

    await conn.close()


if __name__ == "__main__":
    asyncio.run(main())

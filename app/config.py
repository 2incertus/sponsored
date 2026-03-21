"""Configuration for SPONSORED service."""

import os


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://sponsored:sponsored_pwd_change_me@localhost:5433/sponsored",
)

FEC_API_KEY = os.getenv("FEC_API_KEY", "DEMO_KEY")
FEC_BASE_URL = "https://api.open.fec.gov/v1"
FEC_RATE_LIMIT = 1000  # requests per hour

CONGRESS_API_KEY = os.getenv("CONGRESS_API_KEY", "DEMO_KEY")
CONGRESS_BASE_URL = "https://api.congress.gov/v3"

LEGISLATORS_YAML_URL = (
    "https://raw.githubusercontent.com/unitedstates/"
    "congress-legislators/main/legislators-current.yaml"
)
LEGISLATORS_HISTORICAL_URL = (
    "https://raw.githubusercontent.com/unitedstates/"
    "congress-legislators/main/legislators-historical.yaml"
)

DATA_DIR = os.getenv("DATA_DIR", "/data")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Current election cycles to sync
CURRENT_CYCLE = 2026
PREVIOUS_CYCLE = 2024
SYNC_CYCLES = [CURRENT_CYCLE, PREVIOUS_CYCLE]

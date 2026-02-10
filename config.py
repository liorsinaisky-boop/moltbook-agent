"""
Project configuration
"""
import os
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "db" / "moltbook.db"
CACHE_DIR = DATA_DIR / "cache"
REPORTS_DIR = DATA_DIR / "reports"

# Scan settings
SCAN_INTERVAL_HOURS = 6
POSTS_PER_SOURCE = 30

# Analysis settings
ALERT_THRESHOLD = 70  # Minimum score for alert

# Data sources
REDDIT_SUBREDDITS = [
    "artificial",
    "MachineLearning", 
    "LocalLLaMA",
    "ChatGPT",
    "LangChain"
]

# Create directories if they don't exist
for dir_path in [DATA_DIR, DB_PATH.parent, CACHE_DIR, REPORTS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)
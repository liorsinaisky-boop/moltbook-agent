"""
הגדרות הפרויקט
"""
import os
from pathlib import Path

# נתיבים
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "db" / "moltbook.db"
CACHE_DIR = DATA_DIR / "cache"
REPORTS_DIR = DATA_DIR / "reports"

# הגדרות סריקה
SCAN_INTERVAL_HOURS = 6
POSTS_PER_SOURCE = 30

# הגדרות ניתוח
ALERT_THRESHOLD = 70  # ציון מינימלי להתראה

# מקורות מידע
REDDIT_SUBREDDITS = [
    "artificial",
    "MachineLearning", 
    "LocalLLaMA",
    "ChatGPT",
    "LangChain"
]

# צור תיקיות אם לא קיימות
for dir_path in [DATA_DIR, DB_PATH.parent, CACHE_DIR, REPORTS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)
"""
מודול אחסון - SQLite
שומר פוסטים, pain points, וטרנדים
"""
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional


class Database:
    """מחלקת database ראשית"""
    
    def __init__(self, db_path: str = "data/db/moltbook.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._create_tables()
    
    def _get_connection(self):
        """יצירת חיבור לdatabase"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # מאפשר גישה לעמודות לפי שם
        return conn
    
    def _create_tables(self):
        """יצירת טבלאות"""
        with self._get_connection() as conn:
            conn.executescript("""
                -- טבלת פוסטים
                CREATE TABLE IF NOT EXISTS posts (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    content TEXT,
                    upvotes INTEGER DEFAULT 0,
                    comments INTEGER DEFAULT 0,
                    source TEXT,
                    subreddit TEXT,
                    author TEXT,
                    url TEXT,
                    created_at TEXT,
                    scraped_at TEXT,
                    engagement_score INTEGER,
                    analyzed BOOLEAN DEFAULT FALSE
                );
                
                -- טבלת pain points
                CREATE TABLE IF NOT EXISTS pain_points (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT,
                    score REAL,
                    keywords TEXT,  -- JSON array
                    source_posts TEXT,  -- JSON array of post IDs
                    frequency INTEGER DEFAULT 1,
                    first_seen TEXT,
                    last_seen TEXT
                );
                
                -- טבלת טרנדים
                CREATE TABLE IF NOT EXISTS trends (
                    keyword TEXT,
                    date TEXT,
                    mentions INTEGER,
                    PRIMARY KEY (keyword, date)
                );
                
                -- טבלת סריקות (לוג)
                CREATE TABLE IF NOT EXISTS scans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    started_at TEXT,
                    completed_at TEXT,
                    posts_collected INTEGER,
                    pain_points_found INTEGER,
                    status TEXT,
                    error TEXT
                );
                
                -- אינדקסים לביצועים
                CREATE INDEX IF NOT EXISTS idx_posts_source 
                    ON posts(source);
                CREATE INDEX IF NOT EXISTS idx_posts_engagement 
                    ON posts(engagement_score DESC);
                CREATE INDEX IF NOT EXISTS idx_posts_analyzed 
                    ON posts(analyzed);
                CREATE INDEX IF NOT EXISTS idx_pain_score 
                    ON pain_points(score DESC);
            """)
    
    # --- פוסטים ---
    
    def save_posts(self, posts: List[Dict]) -> int:
        """שמירת רשימת פוסטים"""
        saved = 0
        with self._get_connection() as conn:
            for post in posts:
                try:
                    # חישוב engagement score
                    engagement = post.get('upvotes', 0) + post.get('comments', 0) * 2
                    
                    conn.execute("""
                        INSERT OR REPLACE INTO posts 
                        (id, title, content, upvotes, comments, source, 
                         subreddit, author, url, created_at, scraped_at, engagement_score)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        post.get('id'),
                        post.get('title', ''),
                        post.get('content', ''),
                        post.get('upvotes', 0),
                        post.get('comments', 0),
                        post.get('source', 'unknown'),
                        post.get('subreddit', ''),
                        post.get('author', ''),
                        post.get('url', ''),
                        post.get('created_at', ''),
                        datetime.now().isoformat(),
                        engagement
                    ))
                    saved += 1
                except Exception as e:
                    print(f"Error saving post: {e}")
            conn.commit()
        return saved
    
    def get_unanalyzed_posts(self, limit: int = 50) -> List[Dict]:
        """שליפת פוסטים שטרם נותחו"""
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT * FROM posts 
                WHERE analyzed = FALSE 
                ORDER BY engagement_score DESC 
                LIMIT ?
            """, (limit,)).fetchall()
            return [dict(row) for row in rows]
    
    def mark_posts_analyzed(self, post_ids: List[str]):
        """סימון פוסטים כמנותחים"""
        with self._get_connection() as conn:
            conn.executemany(
                "UPDATE posts SET analyzed = TRUE WHERE id = ?",
                [(pid,) for pid in post_ids]
            )
            conn.commit()
    
    def get_posts_count(self) -> int:
        """ספירת פוסטים"""
        with self._get_connection() as conn:
            return conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
    
    # --- Pain Points ---
    
    def save_pain_point(self, 
                        title: str, 
                        description: str, 
                        score: float,
                        keywords: List[str],
                        source_posts: List[str]):
        """שמירת pain point"""
        import hashlib
        pp_id = hashlib.md5(title.lower().encode()).hexdigest()[:8]
        now = datetime.now().isoformat()
        
        with self._get_connection() as conn:
            # בדיקה אם קיים
            existing = conn.execute(
                "SELECT frequency FROM pain_points WHERE id = ?", 
                (pp_id,)
            ).fetchone()
            
            if existing:
                # עדכון קיים
                conn.execute("""
                    UPDATE pain_points 
                    SET last_seen = ?, 
                        frequency = frequency + 1,
                        score = (score + ?) / 2
                    WHERE id = ?
                """, (now, score, pp_id))
            else:
                # יצירת חדש
                conn.execute("""
                    INSERT INTO pain_points 
                    (id, title, description, score, keywords, source_posts, first_seen, last_seen)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    pp_id, title, description, score,
                    json.dumps(keywords),
                    json.dumps(source_posts),
                    now, now
                ))
            conn.commit()
    
    def get_top_pain_points(self, limit: int = 10) -> List[Dict]:
        """שליפת pain points מובילים"""
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT * FROM pain_points 
                ORDER BY score DESC, frequency DESC
                LIMIT ?
            """, (limit,)).fetchall()
            
            results = []
            for row in rows:
                item = dict(row)
                # פענוח JSON
                item['keywords'] = json.loads(item['keywords']) if item['keywords'] else []
                item['source_posts'] = json.loads(item['source_posts']) if item['source_posts'] else []
                results.append(item)
            return results
    
    # --- טרנדים ---
    
    def save_trend(self, keyword: str, mentions: int):
        """שמירת נתוני טרנד"""
        today = datetime.now().strftime('%Y-%m-%d')
        with self._get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO trends (keyword, date, mentions)
                VALUES (?, ?, ?)
            """, (keyword, today, mentions))
            conn.commit()
    
    def get_trending_keywords(self, days: int = 7, limit: int = 20) -> List[Dict]:
        """שליפת מילות מפתח טרנדיות"""
        from datetime import timedelta
        cutoff = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT keyword, SUM(mentions) as total_mentions
                FROM trends
                WHERE date >= ?
                GROUP BY keyword
                ORDER BY total_mentions DESC
                LIMIT ?
            """, (cutoff, limit)).fetchall()
            return [dict(row) for row in rows]
    
    # --- סריקות ---
    
    def log_scan(self, posts_collected: int, pain_points_found: int, 
                 status: str, error: str = None):
        """תיעוד סריקה"""
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO scans 
                (started_at, completed_at, posts_collected, pain_points_found, status, error)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                datetime.now().isoformat(),
                datetime.now().isoformat(),
                posts_collected,
                pain_points_found,
                status,
                error
            ))
            conn.commit()
    
    # --- סטטיסטיקות ---
    
    def get_stats(self) -> Dict:
        """סטטיסטיקות כלליות"""
        with self._get_connection() as conn:
            stats = {
                'total_posts': conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0],
                'analyzed_posts': conn.execute("SELECT COUNT(*) FROM posts WHERE analyzed = TRUE").fetchone()[0],
                'pain_points': conn.execute("SELECT COUNT(*) FROM pain_points").fetchone()[0],
                'total_scans': conn.execute("SELECT COUNT(*) FROM scans").fetchone()[0],
            }
            return stats


# --- בדיקה ---
if __name__ == "__main__":
    db = Database("test.db")
    
    # בדיקת שמירת פוסט
    db.save_posts([{
        'id': 'test_1',
        'title': 'Test post',
        'content': 'This is a test',
        'upvotes': 10,
        'comments': 5,
        'source': 'test'
    }])
    
    print(f"✅ Stats: {db.get_stats()}")
    
    # ניקוי
    import os
    os.remove("test.db")
    print("✅ Database module works!")
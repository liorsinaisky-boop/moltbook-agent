"""
💾 Advanced Database Module
Advanced storage system with history and statistics
"""
import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
import shutil


class AdvancedDatabase:
    """Advanced database class"""
    
    def __init__(self, db_path: str = "data/db/moltbook.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._create_tables()
    
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _create_tables(self):
        """Create all tables"""
        with self._get_connection() as conn:
            conn.executescript("""
                -- Posts table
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
                
                -- Pain points table
                CREATE TABLE IF NOT EXISTS pain_points (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT,
                    score REAL,
                    keywords TEXT,
                    source_posts TEXT,
                    frequency INTEGER DEFAULT 1,
                    first_seen TEXT,
                    last_seen TEXT
                );
                
                -- Trends table
                CREATE TABLE IF NOT EXISTS trends (
                    keyword TEXT,
                    date TEXT,
                    mentions INTEGER,
                    PRIMARY KEY (keyword, date)
                );
                
                -- === New tables ===
                
                -- Scan history
                CREATE TABLE IF NOT EXISTS scan_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    started_at TEXT,
                    completed_at TEXT,
                    duration_seconds REAL,
                    posts_collected INTEGER,
                    pain_points_found INTEGER,
                    opportunities_found INTEGER,
                    top_keywords TEXT,
                    status TEXT,
                    error_message TEXT
                );
                
                -- Score history (for trends over time)
                CREATE TABLE IF NOT EXISTS score_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pain_point_id TEXT,
                    score REAL,
                    engagement INTEGER,
                    recorded_at TEXT,
                    FOREIGN KEY (pain_point_id) REFERENCES pain_points(id)
                );
                
                -- Opportunities
                CREATE TABLE IF NOT EXISTS opportunities (
                    id TEXT PRIMARY KEY,
                    pattern TEXT,
                    title TEXT,
                    description TEXT,
                    avg_score REAL,
                    related_posts INTEGER,
                    keywords TEXT,
                    recommendation TEXT,
                    status TEXT DEFAULT 'new',
                    discovered_at TEXT,
                    updated_at TEXT
                );
                
                -- Indexes
                CREATE INDEX IF NOT EXISTS idx_posts_source ON posts(source);
                CREATE INDEX IF NOT EXISTS idx_posts_engagement ON posts(engagement_score DESC);
                CREATE INDEX IF NOT EXISTS idx_posts_date ON posts(scraped_at);
                CREATE INDEX IF NOT EXISTS idx_pain_score ON pain_points(score DESC);
                CREATE INDEX IF NOT EXISTS idx_trends_date ON trends(date);
                CREATE INDEX IF NOT EXISTS idx_scan_date ON scan_history(started_at);
                
                -- AI Insights table
                CREATE TABLE IF NOT EXISTS ai_insights (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    themes TEXT,
                    top_opportunity TEXT,
                    insights TEXT,
                    product_ideas TEXT,
                    recommended_action TEXT,
                    created_at TEXT
                );
            """)
    
    # === POSTS ===
    
    def save_posts(self, posts: List[Dict]) -> int:
        """Save posts"""
        saved = 0
        with self._get_connection() as conn:
            for post in posts:
                try:
                    engagement = post.get('upvotes', 0) + post.get('comments', 0) * 2
                    conn.execute("""
                        INSERT OR REPLACE INTO posts 
                        (id, title, content, upvotes, comments, source, subreddit, 
                         author, url, created_at, scraped_at, engagement_score)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        post.get('id'),
                        post.get('title', ''),
                        post.get('content', ''),
                        post.get('upvotes', 0),
                        post.get('comments', 0),
                        post.get('source', ''),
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
    
    def mark_analyzed(self, post_ids: List[str]):
        """Mark posts as analyzed"""
        with self._get_connection() as conn:
            conn.executemany(
                "UPDATE posts SET analyzed = TRUE WHERE id = ?",
                [(pid,) for pid in post_ids]
            )
            conn.commit()
    
    # === PAIN POINTS ===
    
    def save_pain_point(self, title: str, description: str, score: float, 
                        keywords: List[str], source_posts: List[str]):
        """Save pain point with history"""
        import hashlib
        pp_id = hashlib.md5(title.lower().encode()).hexdigest()[:8]
        now = datetime.now().isoformat()
        
        with self._get_connection() as conn:
            existing = conn.execute(
                "SELECT id, score FROM pain_points WHERE id = ?", 
                (pp_id,)
            ).fetchone()
            
            if existing:
                # Update existing
                conn.execute("""
                    UPDATE pain_points 
                    SET last_seen = ?, frequency = frequency + 1,
                        score = (score + ?) / 2
                    WHERE id = ?
                """, (now, score, pp_id))
            else:
                # Create new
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
            
            # Save score history
            conn.execute("""
                INSERT INTO score_history (pain_point_id, score, recorded_at)
                VALUES (?, ?, ?)
            """, (pp_id, score, now))
            
            conn.commit()
        
        return pp_id
    
    def get_top_pain_points(self, limit: int = 20) -> List[Dict]:
        """Get top pain points"""
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT * FROM pain_points 
                ORDER BY score DESC, frequency DESC
                LIMIT ?
            """, (limit,)).fetchall()
            
            results = []
            for row in rows:
                item = dict(row)
                item['keywords'] = json.loads(item['keywords']) if item['keywords'] else []
                item['source_posts'] = json.loads(item['source_posts']) if item['source_posts'] else []
                results.append(item)
            return results
    
    def get_pain_point_history(self, pp_id: str, days: int = 30) -> List[Dict]:
        """Pain point score history"""
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT score, recorded_at
                FROM score_history
                WHERE pain_point_id = ? AND recorded_at >= ?
                ORDER BY recorded_at
            """, (pp_id, cutoff)).fetchall()
            
            return [dict(row) for row in rows]
    
    # === TRENDS ===
    
    def save_trend(self, keyword: str, mentions: int):
        """Save trend"""
        today = datetime.now().strftime('%Y-%m-%d')
        with self._get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO trends (keyword, date, mentions)
                VALUES (?, ?, ?)
            """, (keyword, today, mentions))
            conn.commit()
    
    def get_keyword_trend(self, keyword: str, days: int = 30) -> List[Dict]:
        """Keyword trend over time"""
        cutoff = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT date, mentions
                FROM trends
                WHERE keyword = ? AND date >= ?
                ORDER BY date
            """, (keyword, cutoff)).fetchall()
            
            return [dict(row) for row in rows]
    
    def get_rising_keywords(self, days: int = 7) -> List[Dict]:
        """Rising keywords"""
        recent = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        previous = (datetime.now() - timedelta(days=days*2)).strftime('%Y-%m-%d')
        
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT 
                    keyword,
                    SUM(CASE WHEN date >= ? THEN mentions ELSE 0 END) as recent,
                    SUM(CASE WHEN date < ? AND date >= ? THEN mentions ELSE 0 END) as previous
                FROM trends
                WHERE date >= ?
                GROUP BY keyword
                HAVING recent > 0
            """, (recent, recent, previous, previous)).fetchall()
            
            rising = []
            for row in rows:
                recent_count = row['recent']
                prev_count = row['previous'] or 1
                growth = ((recent_count - prev_count) / prev_count) * 100
                
                if growth > 20:  # Growth of more than 20%
                    rising.append({
                        'keyword': row['keyword'],
                        'growth': round(growth, 1),
                        'recent': recent_count,
                        'previous': prev_count
                    })
            
            return sorted(rising, key=lambda x: x['growth'], reverse=True)[:10]
    
    # === OPPORTUNITIES ===
    
    def save_opportunity(self, opportunity: Dict):
        """Save opportunity"""
        import hashlib
        opp_id = hashlib.md5(
            f"{opportunity['pattern']}_{opportunity.get('keywords', [])}".encode()
        ).hexdigest()[:8]
        now = datetime.now().isoformat()
        
        with self._get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO opportunities
                (id, pattern, title, description, avg_score, related_posts, 
                 keywords, recommendation, discovered_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                opp_id,
                opportunity.get('pattern', ''),
                opportunity.get('title', ''),
                opportunity.get('description', ''),
                opportunity.get('avg_score', 0),
                opportunity.get('related_posts', 0),
                json.dumps(opportunity.get('keywords', [])),
                opportunity.get('recommendation', 'MONITOR'),
                now, now
            ))
            conn.commit()
    
    def get_opportunities(self, status: str = None) -> List[Dict]:
        """Get opportunities"""
        query = "SELECT * FROM opportunities"
        params = ()
        
        if status:
            query += " WHERE status = ?"
            params = (status,)
        
        query += " ORDER BY avg_score DESC"
        
        with self._get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            
            results = []
            for row in rows:
                item = dict(row)
                item['keywords'] = json.loads(item['keywords']) if item['keywords'] else []
                results.append(item)
            return results
    
    # === SCAN HISTORY ===
    
    def log_scan(self, started_at: datetime, duration: float, posts: int,
                 pain_points: int, opportunities: int, top_keywords: List[str],
                 status: str, error: str = None):
        """Log a scan"""
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO scan_history
                (started_at, completed_at, duration_seconds, posts_collected,
                 pain_points_found, opportunities_found, top_keywords, status, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                started_at.isoformat(),
                datetime.now().isoformat(),
                duration,
                posts,
                pain_points,
                opportunities,
                json.dumps(top_keywords),
                status,
                error
            ))
            conn.commit()
    
    def get_scan_history(self, limit: int = 20) -> List[Dict]:
        """Scan history"""
        with self._get_connection() as conn:
            rows = conn.execute("""
                SELECT * FROM scan_history
                ORDER BY started_at DESC
                LIMIT ?
            """, (limit,)).fetchall()
            
            results = []
            for row in rows:
                item = dict(row)
                item['top_keywords'] = json.loads(item['top_keywords']) if item['top_keywords'] else []
                results.append(item)
            return results
    
    # === AI INSIGHTS ===
    
    def save_ai_insights(self, analysis: Dict, product_ideas: List[Dict] = None):
        """Save AI analysis results"""
        now = datetime.now().isoformat()
        
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO ai_insights 
                (themes, top_opportunity, insights, product_ideas, recommended_action, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                json.dumps(analysis.get('main_themes', [])),
                json.dumps(analysis.get('top_opportunity', {})),
                json.dumps(analysis.get('insights', [])),
                json.dumps(product_ideas or []),
                analysis.get('recommended_action', ''),
                now
            ))
            conn.commit()
    
    def get_latest_ai_insights(self) -> Optional[Dict]:
        """Get the most recent AI insights"""
        with self._get_connection() as conn:
            row = conn.execute("""
                SELECT * FROM ai_insights 
                ORDER BY created_at DESC 
                LIMIT 1
            """).fetchone()
            
            if row:
                item = dict(row)
                item['themes'] = json.loads(item['themes']) if item['themes'] else []
                item['top_opportunity'] = json.loads(item['top_opportunity']) if item['top_opportunity'] else {}
                item['insights'] = json.loads(item['insights']) if item['insights'] else []
                item['product_ideas'] = json.loads(item['product_ideas']) if item['product_ideas'] else []
                return item
            return None
    
    # === STATISTICS ===
    
    def get_stats(self) -> Dict:
        """Detailed statistics"""
        with self._get_connection() as conn:
            stats = {
                'total_posts': conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0],
                'analyzed_posts': conn.execute("SELECT COUNT(*) FROM posts WHERE analyzed = TRUE").fetchone()[0],
                'total_pain_points': conn.execute("SELECT COUNT(*) FROM pain_points").fetchone()[0],
                'high_score_pain_points': conn.execute("SELECT COUNT(*) FROM pain_points WHERE score >= 70").fetchone()[0],
                'total_scans': conn.execute("SELECT COUNT(*) FROM scan_history").fetchone()[0],
                'total_opportunities': conn.execute("SELECT COUNT(*) FROM opportunities").fetchone()[0],
            }
            
            # Average score
            avg = conn.execute("SELECT AVG(score) FROM pain_points").fetchone()[0]
            stats['avg_score'] = round(avg, 1) if avg else 0
            
            # Posts by source
            sources = conn.execute("""
                SELECT source, COUNT(*) as count
                FROM posts GROUP BY source
            """).fetchall()
            stats['posts_by_source'] = {row['source']: row['count'] for row in sources}
            
            return stats
    
    # === BACKUP ===
    
    def backup(self, backup_dir: str = "data/backups"):
        """Backup the database"""
        backup_path = Path(backup_dir)
        backup_path.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_file = backup_path / f"moltbook_backup_{timestamp}.db"
        
        shutil.copy2(self.db_path, backup_file)
        print(f"✅ Backup created: {backup_file}")
        
        # Keep only the 5 most recent backups
        backups = sorted(backup_path.glob("moltbook_backup_*.db"))
        for old_backup in backups[:-5]:
            old_backup.unlink()
        
        return str(backup_file)


# === TEST ===
if __name__ == "__main__":
    db = AdvancedDatabase("test_advanced.db")
    
    # Tests
    db.save_posts([{
        'id': 'test_1',
        'title': 'Test post about OAuth problems',
        'content': 'Having issues with authentication',
        'upvotes': 50,
        'comments': 25,
        'source': 'reddit'
    }])
    
    pp_id = db.save_pain_point(
        title="OAuth Integration Issues",
        description="Many developers struggling",
        score=75,
        keywords=['oauth', 'authentication'],
        source_posts=['test_1']
    )
    
    db.save_trend('oauth', 15)
    
    print(f"✅ Stats: {db.get_stats()}")
    
    # Cleanup
    import os
    os.remove("test_advanced.db")
    print("✅ Advanced Database module works!")
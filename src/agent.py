from src.notifications.discord import DiscordNotifier
"""
🤖 MoltBook Intelligence Agent
הסוכן הראשי שמתזמר את כל הרכיבים
"""
import asyncio
from datetime import datetime
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

# Import our modules
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.storage.database import Database
from src.collectors.manager import CollectorManager
from src.analyzers.rule_based import RuleBasedAnalyzer


class MoltBookAgent:
    """סוכן המודיעין הראשי"""
    
    def __init__(self, config: dict = None):
        """
        אתחול הסוכן
        
        Args:
            config: הגדרות (אופציונלי)
        """
        self.config = config or {}
        
        # רכיבים
        self.db = Database(self.config.get('db_path', 'data/db/moltbook.db'))
        self.collector = CollectorManager(
            subreddits=self.config.get('subreddits', [
                'artificial', 'MachineLearning', 'LocalLLaMA', 'LangChain'
            ])
        )
        self.analyzer = RuleBasedAnalyzer()
        
        # Scheduler
        self.scheduler = AsyncIOScheduler()
        self.running = False
        
        # הגדרות
        self.scan_interval = self.config.get('scan_interval_hours', 6)
        self.alert_threshold = self.config.get('alert_threshold', 70)
    
    async def run_scan(self) -> dict:
        """
        הרצת סריקה מלאה
        
        Returns:
            תוצאות הסריקה
        """
        started_at = datetime.now()
        print(f"\n{'='*60}")
        print(f"🔍 Starting scan at {started_at.strftime('%Y-%m-%d %H:%M:%S')}")
        print('='*60)
        
        try:
            # 1. איסוף נתונים
            print("\n📥 Phase 1: Collecting data...")
            posts = await self.collector.collect_all(
                limit_per_source=self.config.get('posts_per_source', 30)
            )
            
            if not posts:
                print("⚠️  No posts collected!")
                return {'status': 'no_data'}
            
            # 2. שמירה ל-database
            print(f"\n💾 Phase 2: Saving {len(posts)} posts...")
            saved = self.db.save_posts(posts)
            print(f"   Saved: {saved} posts")
            
            # 3. ניתוח
            print("\n🔬 Phase 3: Analyzing...")
            results = self.analyzer.analyze_batch(posts)
            
            # 4. שמירת pain points
            print(f"\n📌 Phase 4: Saving {len(results['pain_points'])} pain points...")
            for pp in results['pain_points'][:20]:
                self.db.save_pain_point(
                    title=pp['title'],
                    description=f"Patterns: {pp['patterns']}",
                    score=pp['score'],
                    keywords=pp['keywords'][:10],
                    source_posts=[pp['post_id']]
                )
            
            # 5. שמירת טרנדים
            print(f"📈 Phase 5: Saving {len(results['trends'])} trends...")
            for trend in results['trends'][:20]:
                self.db.save_trend(trend['keyword'], trend['count'])
            
            # 6. סימון פוסטים כמנותחים
            self.db.mark_posts_analyzed([p['id'] for p in posts])
            
            # 7. תיעוד סריקה
            duration = (datetime.now() - started_at).total_seconds()
            self.db.log_scan(
                posts_collected=len(posts),
                pain_points_found=len(results['pain_points']),
                status='success'
            )
            
            # 8. הדפסת דוח
            self._print_report(results, duration)
            
            # 9. בדיקת התראות
            high_priority = [pp for pp in results['pain_points'] if pp['score'] >= self.alert_threshold]
            if high_priority:
                print(f"\n🚨 ALERTS: {len(high_priority)} high-priority pain points found!")
                for pp in high_priority[:3]:
                    print(f"   🔥 [{pp['score']:.0f}] {pp['title'][:50]}...")
            
            return {
                'status': 'success',
                'posts_collected': len(posts),
                'pain_points_found': len(results['pain_points']),
                'high_priority': len(high_priority),
                'duration_seconds': duration
            }
            
        except Exception as e:
            print(f"\n❌ Scan failed: {e}")
            self.db.log_scan(0, 0, 'error', str(e))
            return {'status': 'error', 'error': str(e)}
    
    def _print_report(self, results: dict, duration: float):
        """הדפסת דוח לקונסול"""
        print(f"\n{'='*60}")
        print("📊 SCAN REPORT")
        print('='*60)
        
        summary = results['summary']
        print(f"\n📈 Summary:")
        print(f"   • Posts analyzed: {summary['total_posts']}")
        print(f"   • Pain points found: {summary['pain_points_found']}")
        print(f"   • Average score: {summary['avg_score']:.1f}")
        print(f"   • Duration: {duration:.1f}s")
        
        print(f"\n🔥 Top Pain Points:")
        for pp in results['pain_points'][:5]:
            print(f"   [{pp['score']:.0f}] {pp['title'][:55]}...")
            print(f"       → Patterns: {', '.join(pp['patterns'].keys())}")
        
        print(f"\n📈 Trending Keywords:")
        for i, trend in enumerate(results['trends'][:10], 1):
            bar = '█' * min(trend['count'], 15)
            print(f"   {i:2}. {trend['keyword']:20} {bar} ({trend['count']})")
        
        if results['opportunities']:
            print(f"\n🚀 Opportunities:")
            for opp in results['opportunities'][:5]:
                print(f"   [{opp['recommendation']}] {opp['pattern']}")
                print(f"       Posts: {opp['related_posts']} | Score: {opp['avg_score']}")
                print(f"       Keywords: {', '.join(opp['keywords'][:4])}")
        
        print(f"\n{'='*60}\n")
    
    def get_stored_report(self) -> str:
        """יצירת דוח מהנתונים השמורים"""
        pain_points = self.db.get_top_pain_points(10)
        trends = self.db.get_trending_keywords(days=7, limit=15)
        stats = self.db.get_stats()
        
        lines = [
            "=" * 50,
            "📊 MOLTBOOK INTELLIGENCE REPORT",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "=" * 50,
            "",
            "📈 Statistics:",
            f"   Total posts: {stats['total_posts']}",
            f"   Analyzed: {stats['analyzed_posts']}",
            f"   Pain points: {stats['pain_points']}",
            f"   Total scans: {stats['total_scans']}",
            "",
            "🔥 Top Pain Points:",
        ]
        
        for i, pp in enumerate(pain_points, 1):
            lines.append(f"   {i}. [{pp['score']:.0f}] {pp['title'][:45]}...")
            lines.append(f"      Frequency: {pp['frequency']} | Keywords: {', '.join(pp['keywords'][:3])}")
        
        lines.append("")
        lines.append("📈 Trending Keywords (7 days):")
        for trend in trends:
            lines.append(f"   • {trend['keyword']}: {trend['total_mentions']} mentions")
        
        return "\n".join(lines)
    
    async def start(self):
        """הפעלת הסוכן"""
        print("""
╔══════════════════════════════════════════════════════════╗
║         🤖 MOLTBOOK INTELLIGENCE AGENT                   ║
╠══════════════════════════════════════════════════════════╣
║  📊 Database: SQLite (FREE)                              ║
║  🔍 Analysis: Rule-based (FREE)                          ║
║  📰 Sources: Reddit, HackerNews (FREE)                   ║
║                                                          ║
║  💰 Total cost: $0.00/month                              ║
╚══════════════════════════════════════════════════════════╝
        """)
        
        print(f"⚙️  Configuration:")
        print(f"   • Scan interval: {self.scan_interval} hours")
        print(f"   • Alert threshold: {self.alert_threshold}")
        
        # תזמון סריקות
        self.scheduler.add_job(
            self.run_scan,
            IntervalTrigger(hours=self.scan_interval),
            id='periodic_scan',
            replace_existing=True
        )
        
        self.scheduler.start()
        self.running = True
        
        print(f"\n🚀 Agent started! Running initial scan...")
        
        # סריקה ראשונית
        await self.run_scan()
        
        print(f"\n✅ Agent is running. Next scan in {self.scan_interval} hours.")
        print("   Press Ctrl+C to stop.\n")
    
    async def stop(self):
        """עצירת הסוכן"""
        print("\n👋 Stopping agent...")
        self.scheduler.shutdown()
        self.running = False
        print("✅ Agent stopped.")


async def main():
    """נקודת כניסה ראשית"""
    agent = MoltBookAgent({
        'scan_interval_hours': 6,
        'alert_threshold': 70,
        'posts_per_source': 25,
        'subreddits': ['artificial', 'MachineLearning', 'LocalLLaMA']
    })
    
    try:
        await agent.start()
        
        # המשך לרוץ
        while agent.running:
            await asyncio.sleep(60)
            
    except KeyboardInterrupt:
        pass
    finally:
        await agent.stop()


if __name__ == "__main__":
    asyncio.run(main())
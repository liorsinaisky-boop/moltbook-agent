"""
🤖 MoltBook Intelligence Agent v3.0
Full version with Dashboard, Trends, and AI Analysis
"""
import asyncio
from datetime import datetime
from typing import Dict
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

# Our modules
from src.storage.database import AdvancedDatabase
from src.collectors.reddit import RedditCollector
from src.collectors.hackernews import HackerNewsCollector
from src.analyzers.rule_based import RuleBasedAnalyzer
from src.analyzers.trend_analyzer import TrendAnalyzer
from src.notifications.discord import DiscordNotifier

# Optional AI
try:
    from src.analyzers.ai_analyzer import AIAnalyzer
    HAS_AI = True
except ImportError:
    HAS_AI = False


class MoltBookAgent:
    """The main agent - full version"""
    
    VERSION = "3.0"
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        
        # Core components
        self.db = AdvancedDatabase(self.config.get('db_path', 'data/db/moltbook.db'))
        self.analyzer = RuleBasedAnalyzer()
        self.trend_analyzer = TrendAnalyzer(self.db)
        self.discord = DiscordNotifier(self.config.get('discord_webhook'))
        
        # AI (optional)
        self.ai = AIAnalyzer() if HAS_AI and self.config.get('use_ai', True) else None
        
        # Collectors
        self.collectors = [
            RedditCollector(self.config.get('subreddits', [
                'artificial', 'MachineLearning', 'LocalLLaMA', 'LangChain'
            ])),
            HackerNewsCollector()
        ]
        
        # Scheduler
        self.scheduler = AsyncIOScheduler()
        self.running = False
        self.scan_interval = self.config.get('scan_interval_hours', 6)
    
    async def run_scan(self) -> Dict:
        """Run a full scan"""
        started_at = datetime.now()
        print(f"\n{'='*60}")
        print(f"🔍 MoltBook Agent v{self.VERSION} - Starting Scan")
        print(f"⏰ {started_at.strftime('%Y-%m-%d %H:%M:%S')}")
        print('='*60)
        
        try:
            # 1. COLLECT
            print("\n📥 Phase 1: Collecting data...")
            all_posts = []
            for collector in self.collectors:
                posts = await collector.collect(30)
                all_posts.extend(posts)
            print(f"   ✅ Collected {len(all_posts)} posts")
            
            if not all_posts:
                return {'status': 'no_data'}
            
            # 2. STORE
            print("\n💾 Phase 2: Storing data...")
            saved = self.db.save_posts(all_posts)
            print(f"   ✅ Saved {saved} posts")
            
            # 3. ANALYZE
            print("\n🔬 Phase 3: Analyzing...")
            results = self.analyzer.analyze_batch(all_posts)
            print(f"   ✅ Found {len(results['pain_points'])} pain points")
            
            # 4. SAVE PAIN POINTS
            print("\n📌 Phase 4: Saving pain points...")
            for pp in results['pain_points'][:25]:
                self.db.save_pain_point(
                    title=pp['title'],
                    description=f"Patterns: {pp['patterns']}",
                    score=pp['score'],
                    keywords=pp['keywords'][:10],
                    source_posts=[pp['post_id']]
                )
            
            # 5. SAVE TRENDS
            print("📈 Phase 5: Saving trends...")
            for trend in results['trends'][:25]:
                self.db.save_trend(trend['keyword'], trend['count'])
            
            # 6. SAVE OPPORTUNITIES
            print("🚀 Phase 6: Saving opportunities...")
            for opp in results['opportunities']:
                self.db.save_opportunity(opp)
            
            # 7. AI ANALYSIS (if available)
            ai_insights = None
            product_ideas = []
            if self.ai:
                print("\n🧠 Phase 7: AI Analysis...")
                ai_insights = self.ai.analyze_pain_points(results['pain_points'][:10])
                print(f"   ✅ AI identified {len(ai_insights.get('main_themes', []))} themes")
                
                # Generate product ideas
                print("   🚀 Generating product ideas...")
                product_ideas = self.ai.generate_product_ideas(results['pain_points'][:10], num_ideas=3)
                print(f"   ✅ Generated {len(product_ideas)} product ideas")
                
                # Save AI insights to database
                if not ai_insights.get('fallback'):
                    self.db.save_ai_insights(ai_insights, product_ideas)
                    print("   💾 AI insights saved to database")
            
            # 8. TREND ANALYSIS
            print("\n📉 Phase 8: Trend Analysis...")
            trend_report = self.trend_analyzer.get_trend_report()
            print(f"   ✅ Found {len(trend_report['emerging'])} emerging topics")
            
            # 9. LOG SCAN
            duration = (datetime.now() - started_at).total_seconds()
            self.db.log_scan(
                started_at=started_at,
                duration=duration,
                posts=len(all_posts),
                pain_points=len(results['pain_points']),
                opportunities=len(results['opportunities']),
                top_keywords=results['summary']['top_keywords'],
                status='success'
            )
            
            # 10. MARK ANALYZED
            self.db.mark_analyzed([p['id'] for p in all_posts])
            
            # 11. PRINT REPORT
            self._print_report(results, trend_report, ai_insights, duration)
            
            # 12. DISCORD
            await self._send_discord_report(results, trend_report, ai_insights)
            
            # 13. BACKUP (every scan)
            self.db.backup()
            
            return {
                'status': 'success',
                'posts': len(all_posts),
                'pain_points': len(results['pain_points']),
                'opportunities': len(results['opportunities']),
                'duration': duration
            }
            
        except Exception as e:
            print(f"\n❌ Scan failed: {e}")
            self.db.log_scan(
                started_at=started_at,
                duration=(datetime.now() - started_at).total_seconds(),
                posts=0, pain_points=0, opportunities=0,
                top_keywords=[],
                status='error',
                error=str(e)
            )
            return {'status': 'error', 'error': str(e)}
    
    def _print_report(self, results: Dict, trends: Dict, ai: Dict, duration: float):
        """Print full report"""
        print(f"\n{'='*60}")
        print("📊 SCAN REPORT")
        print('='*60)
        
        # Summary
        s = results['summary']
        print(f"\n📈 Summary:")
        print(f"   • Posts analyzed: {s['total_posts']}")
        print(f"   • Pain points: {s['pain_points_found']}")
        print(f"   • Avg score: {s['avg_score']:.1f}")
        print(f"   • Duration: {duration:.1f}s")
        
        # Top Pain Points
        print(f"\n🔥 Top Pain Points:")
        for pp in results['pain_points'][:5]:
            print(f"   [{pp['score']:.0f}] {pp['title'][:55]}...")
        
        # Trending Keywords
        print(f"\n📈 Trending Keywords:")
        for t in results['trends'][:10]:
            bar = '█' * min(t['count'], 15)
            print(f"   {t['keyword']:20} {bar} ({t['count']})")
        
        # Emerging Topics
        if trends['emerging']:
            print(f"\n🚀 Emerging Topics:")
            for t in trends['emerging'][:3]:
                print(f"   ↗️  {t['keyword']}: +{t['growth']:.0f}%")
        
        # AI Insights
        if ai and not ai.get('fallback'):
            print(f"\n🧠 AI Insights:")
            print(f"   Themes: {', '.join(ai.get('main_themes', []))}")
            if ai.get('top_opportunity'):
                print(f"   Top Opportunity: {ai['top_opportunity'].get('title', 'N/A')}")
        
        # Opportunities
        if results['opportunities']:
            print(f"\n💡 Opportunities:")
            for opp in results['opportunities'][:3]:
                print(f"   [{opp['recommendation']}] {opp['pattern']} (score: {opp['avg_score']})")
        
        print(f"\n{'='*60}")
    
    async def _send_discord_report(self, results: Dict, trends: Dict, ai: Dict):
        """Send report to Discord"""
        await self.discord.send_scan_report(results)
        
        # Alert for emerging topics
        for topic in trends['emerging'][:2]:
            if topic['growth'] > 100:
                await self.discord.send(
                    title=f"🔥 Emerging Topic: {topic['keyword']}",
                    description=f"Growth: +{topic['growth']:.0f}%",
                    color=self.discord.COLOR_WARNING
                )
        
        # Alert for BUILD opportunities
        for opp in results['opportunities'][:2]:
            if opp['recommendation'] == 'BUILD':
                await self.discord.send_opportunity_alert(opp)
    
    async def start(self):
        """Start the agent"""
        print(f"""
╔══════════════════════════════════════════════════════════╗
║       🤖 MOLTBOOK INTELLIGENCE AGENT v{self.VERSION}              ║
╠══════════════════════════════════════════════════════════╣
║  ✅ Advanced Storage (history, backups)                  ║
║  ✅ Trend Analysis (velocity, predictions)               ║
║  ✅ Discord Notifications                                ║
║  {'✅' if self.ai else '⬜'} AI Analysis (Ollama)                               ║
║  ✅ Dashboard ready (streamlit run src/dashboard/app.py) ║
╚══════════════════════════════════════════════════════════╝
        """)
        
        # Schedule
        self.scheduler.add_job(
            self.run_scan,
            IntervalTrigger(hours=self.scan_interval),
            id='scan',
            replace_existing=True
        )
        
        self.scheduler.start()
        self.running = True
        
        # Initial scan
        await self.run_scan()
        
        print(f"\n✅ Agent running. Next scan in {self.scan_interval} hours.")
        print("   Run dashboard: streamlit run src/dashboard/app.py")
    
    async def stop(self):
        self.scheduler.shutdown()
        self.running = False


# === ENTRY POINT ===
async def main():
    agent = MoltBookAgent({
        'scan_interval_hours': 6,
        'use_ai': True,
        'subreddits': ['artificial', 'MachineLearning', 'LocalLLaMA', 'LangChain']
    })
    
    try:
        await agent.start()
        while agent.running:
            await asyncio.sleep(60)
    except KeyboardInterrupt:
        pass
    finally:
        await agent.stop()


if __name__ == "__main__":
    import sys
    import subprocess
    import threading
    import webbrowser
    
    def launch_dashboard():
        """Launch Streamlit dashboard in background"""
        subprocess.Popen(
            ["streamlit", "run", "src/dashboard/app.py"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "demo":
            print("🎮 Demo mode - running single scan with AI")
            agent = MoltBookAgent({'use_ai': True})
            asyncio.run(agent.run_scan())
        elif sys.argv[1] == "dashboard":
            subprocess.run(["streamlit", "run", "src/dashboard/app.py"])
        elif sys.argv[1] == "scan-only":
            # Run without dashboard
            asyncio.run(main())
    else:
        # Default: Launch dashboard + run agent with AI enabled
        print("🚀 Starting MoltBook Agent with Dashboard...")
        print("📊 Dashboard opening at: http://localhost:8501")
        
        # Launch dashboard in background thread
        dashboard_thread = threading.Thread(target=launch_dashboard, daemon=True)
        dashboard_thread.start()
        
        # Give dashboard time to start, then open browser
        import time
        time.sleep(3)
        webbrowser.open("http://localhost:8501")
        
        # Run agent
        asyncio.run(main())
"""
Manager for all collectors
"""
import asyncio
from typing import List, Dict
from .reddit import RedditCollector
from .hackernews import HackerNewsCollector


class CollectorManager:
    """Manages collection from all sources"""
    
    def __init__(self, subreddits: List[str] = None):
        self.collectors = [
            RedditCollector(subreddits),
            HackerNewsCollector()
        ]
    
    async def collect_all(self, limit_per_source: int = 30) -> List[Dict]:
        """Collect from all sources"""
        all_posts = []
        
        print("🔍 Starting collection...")
        
        for collector in self.collectors:
            try:
                posts = await collector.collect(limit=limit_per_source)
                all_posts.extend(posts)
            except Exception as e:
                print(f"  ❌ {collector.source_name} failed: {e}")
        
        print(f"✅ Total collected: {len(all_posts)} posts")
        return all_posts


# --- Test ---
if __name__ == "__main__":
    async def test():
        manager = CollectorManager(subreddits=["Python"])
        posts = await manager.collect_all(limit_per_source=5)
        print(f"\n📊 Total: {len(posts)} posts from all sources")
    
    asyncio.run(test())
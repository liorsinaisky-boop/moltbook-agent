"""
Reddit Collector - Collects from Reddit (free, no API key required)
"""
import asyncio
from typing import List, Dict
import httpx
from .base import BaseCollector


class RedditCollector(BaseCollector):
    """Collect posts from Reddit"""
    
    BASE_URL = "https://www.reddit.com"
    
    def __init__(self, subreddits: List[str] = None):
        self.subreddits = subreddits or [
            "artificial",
            "MachineLearning",
            "LocalLLaMA"
        ]
        self.headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}
    
    @property
    def source_name(self) -> str:
        return "reddit"
    
    async def collect(self, limit: int = 30) -> List[Dict]:
        """Collect posts from all subreddits"""
        all_posts = []
        posts_per_sub = limit // len(self.subreddits)
        
        async with httpx.AsyncClient() as client:
            for subreddit in self.subreddits:
                try:
                    posts = await self._fetch_subreddit(client, subreddit, posts_per_sub)
                    all_posts.extend(posts)
                    print(f"  📥 r/{subreddit}: {len(posts)} posts")
                    
                    # Rate limiting - Reddit requires waiting between requests
                    await asyncio.sleep(2)
                    
                except Exception as e:
                    print(f"  ❌ r/{subreddit} failed: {e}")
        
        return all_posts
    
    async def _fetch_subreddit(self, client: httpx.AsyncClient, 
                                subreddit: str, limit: int) -> List[Dict]:
        """Fetch posts from a single subreddit"""
        url = f"{self.BASE_URL}/r/{subreddit}/hot.json"
        
        response = await client.get(
            url,
            headers=self.headers,
            params={'limit': limit},
            timeout=30,
            follow_redirects=True
        )
        response.raise_for_status()
        
        data = response.json()
        posts = []
        
        for child in data.get('data', {}).get('children', []):
            post_data = child.get('data', {})
            
            # Skip pinned posts or posts without content
            if post_data.get('stickied'):
                continue
            
            raw_post = {
                'id': f"reddit_{post_data.get('id', '')}",
                'title': post_data.get('title', ''),
                'content': post_data.get('selftext', ''),
                'upvotes': post_data.get('ups', 0),
                'comments': post_data.get('num_comments', 0),
                'subreddit': subreddit,
                'author': post_data.get('author', ''),
                'url': f"https://reddit.com{post_data.get('permalink', '')}",
                'created_at': post_data.get('created_utc', '')
            }
            
            posts.append(self.normalize_post(raw_post))
        
        return posts


# --- Test ---
if __name__ == "__main__":
    import asyncio
    
    async def test():
        collector = RedditCollector(["Python"])  # Test subreddit
        posts = await collector.collect(limit=5)
        
        print(f"\n✅ Collected {len(posts)} posts")
        for post in posts[:2]:
            print(f"  - {post['title'][:50]}...")
    
    asyncio.run(test())
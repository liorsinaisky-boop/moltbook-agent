"""
Reddit Collector - איסוף מ-Reddit (חינמי, ללא API key)
"""
import asyncio
from typing import List, Dict
import httpx
from .base import BaseCollector


class RedditCollector(BaseCollector):
    """איסוף פוסטים מ-Reddit"""
    
    BASE_URL = "https://www.reddit.com"
    
    def __init__(self, subreddits: List[str] = None):
        self.subreddits = subreddits or [
            "artificial",
            "MachineLearning",
            "LocalLLaMA"
        ]
        self.headers = {
            'User-Agent': 'MoltBookAgent/1.0 (Educational Project)'
        }
    
    @property
    def source_name(self) -> str:
        return "reddit"
    
    async def collect(self, limit: int = 30) -> List[Dict]:
        """איסוף פוסטים מכל ה-subreddits"""
        all_posts = []
        posts_per_sub = limit // len(self.subreddits)
        
        async with httpx.AsyncClient() as client:
            for subreddit in self.subreddits:
                try:
                    posts = await self._fetch_subreddit(client, subreddit, posts_per_sub)
                    all_posts.extend(posts)
                    print(f"  📥 r/{subreddit}: {len(posts)} posts")
                    
                    # Rate limiting - Reddit דורש המתנה בין בקשות
                    await asyncio.sleep(2)
                    
                except Exception as e:
                    print(f"  ❌ r/{subreddit} failed: {e}")
        
        return all_posts
    
    async def _fetch_subreddit(self, client: httpx.AsyncClient, 
                                subreddit: str, limit: int) -> List[Dict]:
        """שליפת פוסטים מ-subreddit בודד"""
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
            
            # דילוג על פוסטים מוצמדים או שאין להם תוכן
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


# --- בדיקה ---
if __name__ == "__main__":
    import asyncio
    
    async def test():
        collector = RedditCollector(["Python"])  # subreddit לבדיקה
        posts = await collector.collect(limit=5)
        
        print(f"\n✅ Collected {len(posts)} posts")
        for post in posts[:2]:
            print(f"  - {post['title'][:50]}...")
    
    asyncio.run(test())
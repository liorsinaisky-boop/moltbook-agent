"""
HackerNews Collector - Completely free API
"""
import asyncio
from typing import List, Dict
import httpx
from .base import BaseCollector


class HackerNewsCollector(BaseCollector):
    """Collect posts from HackerNews"""
    
    BASE_URL = "https://hacker-news.firebaseio.com/v0"
    
    @property
    def source_name(self) -> str:
        return "hackernews"
    
    async def collect(self, limit: int = 30) -> List[Dict]:
        """Collect top stories"""
        posts = []
        
        async with httpx.AsyncClient() as client:
            try:
                # Fetch list of story IDs
                response = await client.get(
                    f"{self.BASE_URL}/topstories.json",
                    timeout=30
                )
                story_ids = response.json()[:limit]
                
                # Fetch each story
                for story_id in story_ids:
                    try:
                        post = await self._fetch_story(client, story_id)
                        if post:
                            posts.append(post)
                    except Exception as e:
                        continue  # Skip individual errors
                
                print(f"  📥 HackerNews: {len(posts)} posts")
                
            except Exception as e:
                print(f"  ❌ HackerNews failed: {e}")
        
        return posts
    
    async def _fetch_story(self, client: httpx.AsyncClient, story_id: int) -> Dict:
        """Fetch a single story"""
        response = await client.get(
            f"{self.BASE_URL}/item/{story_id}.json",
            timeout=10
        )
        story = response.json()
        
        if not story or story.get('type') != 'story':
            return None
        
        raw_post = {
            'id': f"hn_{story_id}",
            'title': story.get('title', ''),
            'content': story.get('text', '') or story.get('url', ''),
            'upvotes': story.get('score', 0),
            'comments': story.get('descendants', 0),
            'author': story.get('by', ''),
            'url': story.get('url', f"https://news.ycombinator.com/item?id={story_id}")
        }
        
        return self.normalize_post(raw_post)


# --- Test ---
if __name__ == "__main__":
    import asyncio
    
    async def test():
        collector = HackerNewsCollector()
        posts = await collector.collect(limit=5)
        
        print(f"\n✅ Collected {len(posts)} posts")
        for post in posts[:2]:
            print(f"  - {post['title'][:50]}...")
    
    asyncio.run(test())
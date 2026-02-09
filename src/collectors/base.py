"""
Base class לכל ה-collectors
"""
from abc import ABC, abstractmethod
from typing import List, Dict


class BaseCollector(ABC):
    """מחלקת בסיס לאיסוף נתונים"""
    
    @property
    @abstractmethod
    def source_name(self) -> str:
        """שם המקור"""
        pass
    
    @abstractmethod
    async def collect(self, limit: int = 30) -> List[Dict]:
        """איסוף פוסטים"""
        pass
    
    def normalize_post(self, raw_post: Dict) -> Dict:
        """נרמול פוסט לפורמט אחיד"""
        return {
            'id': raw_post.get('id', ''),
            'title': raw_post.get('title', ''),
            'content': raw_post.get('content', ''),
            'upvotes': raw_post.get('upvotes', 0),
            'comments': raw_post.get('comments', 0),
            'source': self.source_name,
            'subreddit': raw_post.get('subreddit', ''),
            'author': raw_post.get('author', ''),
            'url': raw_post.get('url', ''),
            'created_at': raw_post.get('created_at', '')
        }
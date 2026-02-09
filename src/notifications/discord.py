"""
📢 Discord Notifications
שליחת התראות לדיסקורד עם עיצוב יפה
"""
import os
import asyncio
from datetime import datetime
from typing import List, Dict, Optional
import httpx


class DiscordNotifier:
    """שליחת התראות לדיסקורד"""
    
    # צבעים
    COLOR_SUCCESS = 3066993   # ירוק
    COLOR_ERROR = 15158332    # אדום
    COLOR_INFO = 3447003      # כחול
    COLOR_WARNING = 15844367  # צהוב
    COLOR_PURPLE = 10181046   # סגול - להזדמנויות
    
    def __init__(self, webhook_url: str = None):
        self.webhook_url = webhook_url or os.getenv('DISCORD_WEBHOOK_URL')
        
        if not self.webhook_url:
            print("⚠️  DISCORD_WEBHOOK_URL not set - notifications disabled")
            print("    Set it with: $env:DISCORD_WEBHOOK_URL = 'your-url'")
    
    async def send(
        self,
        title: str,
        description: str = "",
        color: int = None,
        fields: List[Dict] = None,
        footer: str = "MoltBook Intelligence Agent"
    ) -> bool:
        """שליחת הודעה"""
        if not self.webhook_url:
            return False
        
        embed = {
            "title": title,
            "description": description[:4096] if description else "",
            "color": color or self.COLOR_INFO,
            "timestamp": datetime.utcnow().isoformat(),
            "footer": {"text": footer}
        }
        
        if fields:
            embed["fields"] = fields[:25]
        
        payload = {
            "username": "🤖 MoltBook Agent",
            "embeds": [embed]
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.webhook_url,
                    json=payload,
                    timeout=10
                )
                
                # Rate limit handling
                if response.status_code == 429:
                    retry_after = response.json().get('retry_after', 1)
                    print(f"⏳ Rate limited, waiting {retry_after}s...")
                    await asyncio.sleep(retry_after)
                    response = await client.post(self.webhook_url, json=payload)
                
                return response.status_code in [200, 204]
                
        except Exception as e:
            print(f"❌ Discord error: {e}")
            return False
    
    async def send_scan_report(self, results: Dict):
        """שליחת דוח סריקה מלא"""
        summary = results.get('summary', {})
        
        fields = [
            {
                "name": "📊 סטטיסטיקות",
                "value": f"פוסטים: **{summary.get('total_posts', 0)}**\nבעיות: **{summary.get('pain_points_found', 0)}**",
                "inline": True
            },
            {
                "name": "⚡ ציון ממוצע",
                "value": f"**{summary.get('avg_score', 0):.1f}**/100",
                "inline": True
            }
        ]
        
        # Top keywords
        if summary.get('top_keywords'):
            keywords_text = ", ".join(summary['top_keywords'][:5])
            fields.append({
                "name": "🔥 מילות מפתח",
                "value": f"`{keywords_text}`",
                "inline": False
            })
        
        # Top pain points
        pain_points = results.get('pain_points', [])[:3]
        if pain_points:
            pp_text = "\n".join([
                f"• [{pp['score']:.0f}] {pp['title'][:50]}..."
                for pp in pain_points
            ])
            fields.append({
                "name": "💔 בעיות מובילות",
                "value": pp_text,
                "inline": False
            })
        
        await self.send(
            title="📊 סריקה הושלמה!",
            description=f"הסוכן סיים לסרוק את הפורומים",
            color=self.COLOR_SUCCESS,
            fields=fields
        )
    
    async def send_opportunity_alert(self, opportunity: Dict):
        """התראה על הזדמנות עסקית"""
        fields = [
            {"name": "📈 ציון", "value": f"**{opportunity.get('avg_score', 0):.0f}**/100", "inline": True},
            {"name": "📝 פוסטים", "value": f"**{opportunity.get('related_posts', 0)}**", "inline": True},
            {"name": "🎯 המלצה", "value": f"**{opportunity.get('recommendation', 'MONITOR')}**", "inline": True}
        ]
        
        if opportunity.get('keywords'):
            fields.append({
                "name": "🏷️ מילות מפתח",
                "value": ", ".join(opportunity['keywords'][:5]),
                "inline": False
            })
        
        await self.send(
            title=f"🚀 הזדמנות: {opportunity.get('pattern', 'Unknown')}",
            description="זוהתה הזדמנות עסקית פוטנציאלית!",
            color=self.COLOR_PURPLE,
            fields=fields
        )


# === בדיקה ===
if __name__ == "__main__":
    import asyncio
    
    async def test():
        notifier = DiscordNotifier()
        
        success = await notifier.send(
            title="🧪 בדיקת חיבור",
            description="אם אתה רואה את זה, Discord עובד!",
            color=DiscordNotifier.COLOR_SUCCESS
        )
        
        if success:
            print("✅ Discord notification sent!")
        else:
            print("❌ Failed - check your webhook URL")
    
    asyncio.run(test())
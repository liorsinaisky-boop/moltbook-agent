"""
📢 Discord Notifications
Send alerts to Discord with nice formatting
"""
import os
import asyncio
from datetime import datetime
from typing import List, Dict, Optional
import httpx


class DiscordNotifier:
    """Send alerts to Discord"""
    
    # Colors
    COLOR_SUCCESS = 3066993   # Green
    COLOR_ERROR = 15158332    # Red
    COLOR_INFO = 3447003      # Blue
    COLOR_WARNING = 15844367  # Yellow
    COLOR_PURPLE = 10181046   # Purple - for opportunities
    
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
        """Send a message"""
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
        """Send a full scan report"""
        summary = results.get('summary', {})
        
        fields = [
            {
                "name": "📊 Statistics",
                "value": f"Posts: **{summary.get('total_posts', 0)}**\nIssues: **{summary.get('pain_points_found', 0)}**",
                "inline": True
            },
            {
                "name": "⚡ Average Score",
                "value": f"**{summary.get('avg_score', 0):.1f}**/100",
                "inline": True
            }
        ]
        
        # Top keywords
        if summary.get('top_keywords'):
            keywords_text = ", ".join(summary['top_keywords'][:5])
            fields.append({
                "name": "🔥 Keywords",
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
                "name": "💔 Top Issues",
                "value": pp_text,
                "inline": False
            })
        
        await self.send(
            title="📊 Scan Complete!",
            description="The agent finished scanning the forums",
            color=self.COLOR_SUCCESS,
            fields=fields
        )
    
    async def send_opportunity_alert(self, opportunity: Dict):
        """Alert on a business opportunity"""
        fields = [
            {"name": "📈 Score", "value": f"**{opportunity.get('avg_score', 0):.0f}**/100", "inline": True},
            {"name": "📝 Posts", "value": f"**{opportunity.get('related_posts', 0)}**", "inline": True},
            {"name": "🎯 Recommendation", "value": f"**{opportunity.get('recommendation', 'MONITOR')}**", "inline": True}
        ]
        
        if opportunity.get('keywords'):
            fields.append({
                "name": "🏷️ Keywords",
                "value": ", ".join(opportunity['keywords'][:5]),
                "inline": False
            })
        
        await self.send(
            title=f"🚀 Opportunity: {opportunity.get('pattern', 'Unknown')}",
            description="A potential business opportunity was identified!",
            color=self.COLOR_PURPLE,
            fields=fields
        )


# === Test ===
if __name__ == "__main__":
    import asyncio
    
    async def test():
        notifier = DiscordNotifier()
        
        success = await notifier.send(
            title="🧪 Connection Test",
            description="If you see this, Discord is working!",
            color=DiscordNotifier.COLOR_SUCCESS
        )
        
        if success:
            print("✅ Discord notification sent!")
        else:
            print("❌ Failed - check your webhook URL")
    
    asyncio.run(test())
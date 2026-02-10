#!/usr/bin/env python3
"""
🚀 MoltBook Intelligence Agent - Runner
"""
import sys
import asyncio

# Add src to path
sys.path.insert(0, '.')

from src.agent import MoltBookAgent


def main():
    """Main entry point"""
    
    # Configuration
    config = {
        'scan_interval_hours': 6,
        'alert_threshold': 70,
        'posts_per_source': 25,
        'subreddits': [
            'artificial',
            'MachineLearning',
            'LocalLLaMA',
            'LangChain'
        ]
    }
    
    # Check if running in demo mode
    if len(sys.argv) > 1:
        if sys.argv[1] == 'demo':
            print("🎮 Running in DEMO mode (single scan)...")
            agent = MoltBookAgent(config)
            asyncio.run(agent.run_scan())
            return
        
        elif sys.argv[1] == 'report':
            print("📊 Generating report from stored data...")
            agent = MoltBookAgent(config)
            print(agent.get_stored_report())
            return
    
    # Normal run
    agent = MoltBookAgent(config)
    
    try:
        asyncio.run(agent.start())
        while agent.running:
            asyncio.sleep(60)
    except KeyboardInterrupt:
        print("\n👋 Shutting down...")
    finally:
        asyncio.run(agent.stop())


if __name__ == "__main__":
    main()
    # Send to Discord
await self.discord.send_scan_report(results)

# Alert on opportunities
for opp in results.get('opportunities', [])[:2]:
    if opp['recommendation'] == 'BUILD':
        await self.discord.send_opportunity_alert(opp)
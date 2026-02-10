"""
📈 Trend Analyzer
Trend analysis over time
"""
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from collections import defaultdict
import json

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.storage.database import AdvancedDatabase


class TrendAnalyzer:
    """Trend analyzer"""
    
    def __init__(self, db: AdvancedDatabase = None):
        self.db = db or AdvancedDatabase()
    
    def get_keyword_velocity(self, keyword: str, days: int = 14) -> Dict:
        """
        Calculate keyword change velocity
        
        Returns:
            velocity: rate of change (positive = rising, negative = declining)
            acceleration: whether the change is intensifying or weakening
            trend: rising / stable / declining
        """
        history = self.db.get_keyword_trend(keyword, days)
        
        if len(history) < 2:
            return {
                'keyword': keyword,
                'velocity': 0,
                'acceleration': 0,
                'trend': 'stable',
                'data_points': len(history)
            }
        
        # Calculate velocity (average change)
        changes = []
        for i in range(1, len(history)):
            change = history[i]['mentions'] - history[i-1]['mentions']
            changes.append(change)
        
        velocity = sum(changes) / len(changes) if changes else 0
        
        # Calculate acceleration
        if len(changes) >= 2:
            first_half = sum(changes[:len(changes)//2]) / (len(changes)//2)
            second_half = sum(changes[len(changes)//2:]) / (len(changes) - len(changes)//2)
            acceleration = second_half - first_half
        else:
            acceleration = 0
        
        # Determine trend
        if velocity > 2:
            trend = 'rising' if acceleration >= 0 else 'peaking'
        elif velocity < -2:
            trend = 'declining' if acceleration <= 0 else 'recovering'
        else:
            trend = 'stable'
        
        return {
            'keyword': keyword,
            'velocity': round(velocity, 2),
            'acceleration': round(acceleration, 2),
            'trend': trend,
            'data_points': len(history),
            'latest_value': history[-1]['mentions'] if history else 0
        }
    
    def get_emerging_topics(self, min_growth: float = 50) -> List[Dict]:
        """
        Identify emerging topics
        
        Args:
            min_growth: minimum growth percentage
        
        Returns:
            List of rising topics with data
        """
        rising = self.db.get_rising_keywords(days=7)
        
        emerging = []
        for item in rising:
            if item['growth'] >= min_growth:
                velocity_data = self.get_keyword_velocity(item['keyword'])
                
                emerging.append({
                    **item,
                    **velocity_data,
                    'score': self._calculate_emergence_score(item, velocity_data)
                })
        
        return sorted(emerging, key=lambda x: x['score'], reverse=True)
    
    def _calculate_emergence_score(self, growth_data: Dict, velocity_data: Dict) -> float:
        """Calculate emergence score"""
        score = 0
        
        # Growth
        score += min(growth_data['growth'] / 10, 30)  # max 30 points
        
        # velocity
        score += min(velocity_data['velocity'] * 5, 25)  # max 25 points
        
        # acceleration (bonus for accelerating growth)
        if velocity_data['acceleration'] > 0:
            score += min(velocity_data['acceleration'] * 10, 20)  # max 20 points
        
        # recent value (popular topics score higher)
        score += min(velocity_data['latest_value'], 25)  # max 25 points
        
        return round(score, 1)
    
    def get_declining_topics(self, days: int = 14) -> List[Dict]:
        """Identify declining topics"""
        # Get all keywords
        with self.db._get_connection() as conn:
            keywords = conn.execute("""
                SELECT DISTINCT keyword FROM trends
            """).fetchall()
        
        declining = []
        for row in keywords:
            keyword = row['keyword']
            velocity_data = self.get_keyword_velocity(keyword, days)
            
            if velocity_data['velocity'] < -2:
                declining.append(velocity_data)
        
        return sorted(declining, key=lambda x: x['velocity'])
    
    def get_trend_report(self) -> Dict:
        """Full trend report"""
        return {
            'emerging': self.get_emerging_topics(min_growth=30),
            'declining': self.get_declining_topics(),
            'stable': self._get_stable_topics(),
            'summary': self._get_summary()
        }
    
    def _get_stable_topics(self, days: int = 14) -> List[Dict]:
        """Stable topics"""
        with self.db._get_connection() as conn:
            keywords = conn.execute("""
                SELECT keyword, SUM(mentions) as total
                FROM trends
                GROUP BY keyword
                ORDER BY total DESC
                LIMIT 20
            """).fetchall()
        
        stable = []
        for row in keywords:
            keyword = row['keyword']
            velocity_data = self.get_keyword_velocity(keyword, days)
            
            if -2 <= velocity_data['velocity'] <= 2:
                stable.append({
                    **velocity_data,
                    'total_mentions': row['total']
                })
        
        return stable[:10]
    
    def _get_summary(self) -> Dict:
        """Trend summary"""
        stats = self.db.get_stats()
        emerging = self.get_emerging_topics(min_growth=30)
        
        return {
            'total_keywords_tracked': len(self.db.get_keyword_trend('', 30)),
            'emerging_count': len(emerging),
            'top_emerging': emerging[0]['keyword'] if emerging else None,
            'top_emerging_growth': emerging[0]['growth'] if emerging else 0
        }
    
    def predict_next_week(self, keyword: str) -> Dict:
        """
        Simple prediction for next week
        (linear extrapolation)
        """
        history = self.db.get_keyword_trend(keyword, days=30)
        
        if len(history) < 7:
            return {
                'keyword': keyword,
                'prediction': 'insufficient_data',
                'confidence': 'low'
            }
        
        # Calculate moving average
        recent = [h['mentions'] for h in history[-7:]]
        avg_recent = sum(recent) / len(recent)
        
        older = [h['mentions'] for h in history[-14:-7]] if len(history) >= 14 else recent
        avg_older = sum(older) / len(older)
        
        trend = avg_recent - avg_older
        predicted = avg_recent + trend
        
        # confidence based on variance
        variance = sum((x - avg_recent) ** 2 for x in recent) / len(recent)
        confidence = 'high' if variance < 10 else 'medium' if variance < 25 else 'low'
        
        return {
            'keyword': keyword,
            'current_avg': round(avg_recent, 1),
            'predicted_avg': round(max(predicted, 0), 1),
            'expected_change': round(trend, 1),
            'direction': 'up' if trend > 0 else 'down' if trend < 0 else 'stable',
            'confidence': confidence
        }


# === VISUALIZATION HELPERS ===

def print_trend_report(report: Dict):
    """Print trend report"""
    print("\n" + "="*60)
    print("📈 TREND ANALYSIS REPORT")
    print("="*60)
    
    print("\n🚀 EMERGING TOPICS:")
    for topic in report['emerging'][:5]:
        arrow = "🔥" if topic['growth'] > 100 else "📈"
        print(f"   {arrow} {topic['keyword']}: +{topic['growth']:.0f}% (score: {topic['score']})")
    
    print("\n📉 DECLINING TOPICS:")
    for topic in report['declining'][:5]:
        print(f"   ⬇️  {topic['keyword']}: velocity {topic['velocity']}")
    
    print("\n⚖️  STABLE TOPICS:")
    for topic in report['stable'][:5]:
        print(f"   ➡️  {topic['keyword']}: {topic['total_mentions']} total mentions")
    
    print("\n" + "="*60)


# === TEST ===
if __name__ == "__main__":
    # Create sample data
    db = AdvancedDatabase()
    
    # Simulate trends
    from datetime import datetime, timedelta
    
    keywords = ['llm', 'oauth', 'langchain', 'rag', 'monitoring']
    
    for i in range(14):
        date = (datetime.now() - timedelta(days=13-i)).strftime('%Y-%m-%d')
        for kw in keywords:
            # Rising trend for llm
            if kw == 'llm':
                mentions = 10 + i * 2
            # Declining trend for oauth
            elif kw == 'oauth':
                mentions = 20 - i
            # Stable
            else:
                mentions = 15 + (i % 3)
            
            with db._get_connection() as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO trends (keyword, date, mentions)
                    VALUES (?, ?, ?)
                """, (kw, date, mentions))
                conn.commit()
    
    # Analyze
    analyzer = TrendAnalyzer(db)
    report = analyzer.get_trend_report()
    print_trend_report(report)
    
    # Predictions
    print("\n🔮 PREDICTIONS:")
    for kw in ['llm', 'oauth']:
        pred = analyzer.predict_next_week(kw)
        print(f"   {kw}: {pred['direction']} ({pred['confidence']} confidence)")
    
    print("\n✅ Trend Analyzer works!")
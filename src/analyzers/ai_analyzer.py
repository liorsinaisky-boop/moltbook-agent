"""
🧠 AI Analyzer
Advanced analysis with Ollama (free!)
"""
import json
from typing import List, Dict, Optional

try:
    import ollama
    HAS_OLLAMA = True
except ImportError:
    HAS_OLLAMA = False
    print("⚠️  Ollama not installed. Run: pip install ollama")


class AIAnalyzer:
    """Local AI analyzer with Ollama"""
    
    def __init__(self, model: str = "mistral"):
        self.model = model
        self.enabled = HAS_OLLAMA
        
        if self.enabled:
            # Check that the model exists
            try:
                ollama.show(model)
                print(f"✅ AI Analyzer ready with {model}")
            except Exception as e:
                print(f"⚠️  Model {model} not found. Run: ollama pull {model}")
                self.enabled = False
    
    def analyze_pain_points(self, pain_points: List[Dict]) -> Dict:
        """
        Analyze pain points and identify opportunities
        """
        if not self.enabled:
            return self._fallback_analysis(pain_points)
        
        # Prepare text
        pp_text = "\n".join([
            f"- [{pp.get('score', 0):.0f}] {pp.get('title', '')}"
            for pp in pain_points[:15]
        ])
        
        prompt = f"""Analyze these developer pain points and provide insights:

PAIN POINTS:
{pp_text}

Provide your analysis in this exact JSON format:
{{
    "main_themes": ["theme1", "theme2", "theme3"],
    "top_opportunity": {{
        "title": "opportunity name",
        "description": "what to build",
        "target_audience": "who needs this",
        "difficulty": "easy/medium/hard"
    }},
    "insights": [
        "insight 1",
        "insight 2"
    ],
    "recommended_action": "what to do next"
}}

Return ONLY the JSON, no other text."""

        try:
            response = ollama.generate(
                model=self.model,
                prompt=prompt,
                options={
                    'temperature': 0.3,  # Lower = more focused
                    'num_predict': 1000  # Increased for complete JSON
                }
            )
            
            # Parse response
            content = response['response']
            
            # Extract JSON using regex for better parsing
            import re
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content, re.DOTALL)
            
            if json_match:
                json_str = json_match.group(0)
                try:
                    return json.loads(json_str)
                except json.JSONDecodeError:
                    # Try to clean up common issues
                    json_str = re.sub(r',\s*}', '}', json_str)  # Remove trailing commas
                    json_str = re.sub(r',\s*]', ']', json_str)  # Remove trailing commas in arrays
                    return json.loads(json_str)
            
            return {'raw_response': content, 'parsed': False}
            
        except Exception as e:
            print(f"❌ AI analysis failed: {e}")
            return self._fallback_analysis(pain_points)
    
    def generate_product_ideas(self, pain_points: List[Dict], num_ideas: int = 3) -> List[Dict]:
        """
        Generate product ideas
        """
        if not self.enabled:
            return []
        
        pp_text = "\n".join([
            f"- {pp.get('title', '')}: {', '.join(pp.get('keywords', [])[:3])}"
            for pp in pain_points[:10]
        ])
        
        prompt = f"""Based on these developer pain points, suggest {num_ideas} SaaS product ideas:

PAIN POINTS:
{pp_text}

For each product, provide in JSON format:
[
    {{
        "name": "product name",
        "tagline": "one-line description",
        "problem_solved": "what problem it solves",
        "key_features": ["feature1", "feature2", "feature3"],
        "tech_stack": ["tech1", "tech2"],
        "monetization": "how to make money",
        "mvp_time": "time to build MVP"
    }}
]

Return ONLY the JSON array."""

        try:
            response = ollama.generate(
                model=self.model,
                prompt=prompt,
                options={'temperature': 0.7}
            )
            
            content = response['response']
            
            # Find JSON array
            start = content.find('[')
            end = content.rfind(']') + 1
            
            if start != -1 and end > start:
                return json.loads(content[start:end])
            
            return []
            
        except Exception as e:
            print(f"❌ Product ideas generation failed: {e}")
            return []
    
    def summarize_trends(self, trends: List[Dict]) -> str:
        """
        Summarize trends in natural language
        """
        if not self.enabled:
            return "AI analysis not available"
        
        trends_text = "\n".join([
            f"- {t.get('keyword', '')}: {t.get('count', 0)} mentions"
            for t in trends[:15]
        ])
        
        prompt = f"""Summarize these developer community trends in 2-3 sentences:

TRENDING KEYWORDS:
{trends_text}

Write a brief, insightful summary of what developers are focused on."""

        try:
            response = ollama.generate(
                model=self.model,
                prompt=prompt,
                options={'temperature': 0.5, 'num_predict': 150}
            )
            return response['response'].strip()
        except:
            return "Unable to generate summary"
    
    def classify_opportunity(self, pain_point: Dict) -> Dict:
        """
        Classify a specific opportunity
        """
        if not self.enabled:
            return {
                'category': 'unknown',
                'potential': 'medium',
                'competition': 'unknown'
            }
        
        prompt = f"""Classify this developer pain point:

TITLE: {pain_point.get('title', '')}
KEYWORDS: {', '.join(pain_point.get('keywords', [])[:5])}
SCORE: {pain_point.get('score', 0)}

Respond in JSON:
{{
    "category": "one of: devtools, infrastructure, ai/ml, security, productivity, other",
    "potential": "low/medium/high",
    "competition": "low/medium/high",
    "time_to_market": "weeks/months/quarters",
    "reasoning": "brief explanation"
}}"""

        try:
            response = ollama.generate(
                model=self.model,
                prompt=prompt,
                options={'temperature': 0.3}
            )
            
            content = response['response']
            start = content.find('{')
            end = content.rfind('}') + 1
            
            if start != -1 and end > start:
                return json.loads(content[start:end])
            
            return {'raw': content}
            
        except Exception as e:
            return {'error': str(e)}
    
    def _fallback_analysis(self, pain_points: List[Dict]) -> Dict:
        """Simple analysis when AI is unavailable"""
        # Extract common words
        all_keywords = []
        for pp in pain_points:
            all_keywords.extend(pp.get('keywords', []))
        
        from collections import Counter
        keyword_counts = Counter(all_keywords)
        top_themes = [kw for kw, _ in keyword_counts.most_common(3)]
        
        return {
            'main_themes': top_themes,
            'top_opportunity': {
                'title': f"Solution for {top_themes[0] if top_themes else 'unknown'}",
                'description': "AI analysis not available - using rule-based fallback",
                'target_audience': "developers",
                'difficulty': "unknown"
            },
            'insights': [
                f"Most common theme: {top_themes[0] if top_themes else 'N/A'}",
                f"Total pain points analyzed: {len(pain_points)}"
            ],
            'recommended_action': "Enable Ollama for deeper analysis",
            'fallback': True
        }


# === PRETTY PRINT HELPERS ===

def print_ai_analysis(analysis: Dict):
    """Print AI analysis"""
    print("\n" + "="*60)
    print("🧠 AI ANALYSIS REPORT")
    print("="*60)
    
    if analysis.get('fallback'):
        print("⚠️  Using fallback analysis (Ollama not available)")
    
    print("\n📌 MAIN THEMES:")
    for theme in analysis.get('main_themes', []):
        print(f"   • {theme}")
    
    opp = analysis.get('top_opportunity', {})
    print(f"\n🚀 TOP OPPORTUNITY:")
    print(f"   Title: {opp.get('title', 'N/A')}")
    print(f"   Description: {opp.get('description', 'N/A')}")
    print(f"   Target: {opp.get('target_audience', 'N/A')}")
    print(f"   Difficulty: {opp.get('difficulty', 'N/A')}")
    
    print("\n💡 INSIGHTS:")
    for insight in analysis.get('insights', []):
        print(f"   → {insight}")
    
    print(f"\n🎯 RECOMMENDED ACTION:")
    print(f"   {analysis.get('recommended_action', 'N/A')}")
    
    print("\n" + "="*60)


def print_product_ideas(ideas: List[Dict]):
    """Print product ideas"""
    print("\n" + "="*60)
    print("💡 AI-GENERATED PRODUCT IDEAS")
    print("="*60)
    
    for i, idea in enumerate(ideas, 1):
        print(f"\n{'─'*40}")
        print(f"#{i}: {idea.get('name', 'Unnamed')}")
        print(f"{'─'*40}")
        print(f"📝 {idea.get('tagline', '')}")
        print(f"\n🎯 Problem: {idea.get('problem_solved', 'N/A')}")
        print(f"\n✨ Features:")
        for feat in idea.get('key_features', []):
            print(f"   • {feat}")
        print(f"\n🛠️  Tech: {', '.join(idea.get('tech_stack', []))}")
        print(f"💰 Monetization: {idea.get('monetization', 'N/A')}")
        print(f"⏱️  MVP Time: {idea.get('mvp_time', 'N/A')}")


# === TEST ===
if __name__ == "__main__":
    analyzer = AIAnalyzer("mistral")
    
    # Sample data
    sample_pain_points = [
        {
            'title': "Can't get OAuth working with LLM agents",
            'score': 85,
            'keywords': ['oauth', 'llm', 'authentication', 'agents']
        },
        {
            'title': "Need better monitoring for LangChain apps",
            'score': 78,
            'keywords': ['monitoring', 'langchain', 'observability']
        },
        {
            'title': "RAG pipeline keeps crashing",
            'score': 72,
            'keywords': ['rag', 'pipeline', 'crash', 'vector']
        },
        {
            'title': "Looking for self-hosted LLM solution",
            'score': 68,
            'keywords': ['self-hosted', 'llm', 'privacy', 'local']
        }
    ]
    
    print("🔄 Running AI analysis...")
    
    # Analyze pain points
    analysis = analyzer.analyze_pain_points(sample_pain_points)
    print_ai_analysis(analysis)
    
    # Generate ideas
    print("\n🔄 Generating product ideas...")
    ideas = analyzer.generate_product_ideas(sample_pain_points, num_ideas=2)
    if ideas:
        print_product_ideas(ideas)
    
    # Classify opportunity
    print("\n🔄 Classifying opportunity...")
    classification = analyzer.classify_opportunity(sample_pain_points[0])
    print(f"\n📊 Classification: {json.dumps(classification, indent=2)}")
    
    print("\n✅ AI Analyzer test complete!")
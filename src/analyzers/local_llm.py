"""
ניתוח עם AI מקומי - Ollama
חינמי לגמרי, רץ על המחשב שלך
"""
import json
from typing import List, Dict, Optional

try:
    import ollama
    HAS_OLLAMA = True
except ImportError:
    HAS_OLLAMA = False


class LocalLLMAnalyzer:
    """ניתוח עם LLM מקומי"""
    
    def __init__(self, model: str = "mistral"):
        self.model = model
        self.enabled = HAS_OLLAMA
        
        if not self.enabled:
            print("⚠️  Ollama not installed. Run: pip install ollama")
    
    def analyze(self, pain_points: List[Dict]) -> Dict:
        """ניתוח עמוק עם LLM"""
        if not self.enabled:
            return {'error': 'Ollama not available'}
        
        # הכנת טקסט לניתוח
        text = "\n".join([
            f"- [{pp.get('score', 0)}] {pp.get('title', '')}"
            for pp in pain_points[:10]
        ])
        
        prompt = f"""Analyze these pain points from developer communities:

{text}

Identify:
1. Common themes
2. Business opportunities
3. Priority recommendations

Respond in JSON:
{{
    "themes": ["theme1", "theme2"],
    "opportunities": [
        {{"title": "...", "description": "...", "priority": "high/medium/low"}}
    ],
    "summary": "..."
}}"""
        
        try:
            response = ollama.generate(model=self.model, prompt=prompt)
            content = response['response']
            
            # ניסיון לפרסר JSON
            start = content.find('{')
            end = content.rfind('}') + 1
            if start != -1 and end > start:
                return json.loads(content[start:end])
            return {'raw': content}
            
        except Exception as e:
            return {'error': str(e)}


# --- בדיקה ---
if __name__ == "__main__":
    analyzer = LocalLLMAnalyzer()
    
    sample = [
        {'title': 'OAuth integration problems', 'score': 85},
        {'title': 'Need better LLM monitoring', 'score': 78},
    ]
    
    result = analyzer.analyze(sample)
    print(json.dumps(result, indent=2))
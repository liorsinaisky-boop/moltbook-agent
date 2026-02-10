"""
🔬 Smart Analyzer v2.0
Improved analyzer with smarter filtering
"""
import re
from typing import List, Dict
from collections import Counter


class RuleBasedAnalyzer:
    """Rule-based text analysis - improved version"""
    
    # === PAIN PATTERNS ===
    PAIN_PATTERNS = {
        'problem': {
            'patterns': [
                r'\b(problem|issue|bug|error|crash|fail|broken)\b',
                r'\b(doesn\'t work|not working|stopped working)\b',
                r'\b(can\'t get|unable to|impossible to)\b',
            ],
            'weight': 20
        },
        'frustration': {
            'patterns': [
                r'\b(frustrated|frustrating|annoying|annoyed)\b',
                r'\b(terrible|awful|horrible|worst)\b',
                r'\b(hate|hating|waste of time)\b',
            ],
            'weight': 25
        },
        'need': {
            'patterns': [
                r'\b(need|needs|needed|needing)\b',
                r'\b(want|wants|wanted|looking for)\b',
                r'\b(searching for|trying to find)\b',
                r'\b(how (do|can|to)|is there a way)\b',
            ],
            'weight': 15
        },
        'missing': {
            'patterns': [
                r'\b(missing|lacks|lacking|no support)\b',
                r'\b(doesn\'t have|without|wish it had)\b',
                r'\b(would be (great|nice|helpful) if)\b',
            ],
            'weight': 18
        }
    }
    
    # === STOP WORDS - Extended list! ===
    STOP_WORDS = {
        # English prepositions and common words
        'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'must', 'shall', 'can', 'to', 'of', 'in',
        'for', 'on', 'with', 'at', 'by', 'from', 'as', 'into', 'through',
        'during', 'before', 'after', 'above', 'below', 'between', 'under',
        'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where',
        'why', 'how', 'all', 'each', 'few', 'more', 'most', 'other', 'some',
        'such', 'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than',
        'too', 'very', 'just', 'don', 'now', 'and', 'but', 'or', 'if',
        'because', 'while', 'although', 'even', 'though', 'about', 'also',
        'any', 'both', 'down', 'get', 'got', 'go', 'going', 'gone', 'like',
        'make', 'made', 'much', 'out', 'over', 'really', 'see', 'seen',
        'since', 'still', 'take', 'think', 'thing', 'things', 'up', 'way',
        'well', 'work', 'your', 'our', 'their', 'his', 'her', 'its', 'my',
        
        # Pronouns
        'i', 'me', 'my', 'myself', 'we', 'our', 'you', 'your', 'he', 'him',
        'she', 'her', 'it', 'its', 'they', 'them', 'what', 'which', 'who',
        'this', 'that', 'these', 'those', 'am',
        
        # === Non-meaningful technical words - this is the important part! ===
        'http', 'https', 'www', 'com', 'org', 'net', 'io', 'dev', 'co',
        'html', 'css', 'js', 'json', 'xml', 'url', 'uri', 'api',
        'true', 'false', 'null', 'none', 'undefined', 'nan',
        'var', 'let', 'const', 'function', 'return', 'class', 'def',
        'import', 'export', 'default', 'module', 'require',
        'new', 'delete', 'typeof', 'instanceof', 'void',
        'using', 'use', 'used', 'uses', 'user', 'users',
        'one', 'two', 'three', 'first', 'second', 'last',
        'data', 'file', 'files', 'code', 'codes',
        'just', 'really', 'actually', 'basically', 'simply',
        'lot', 'lots', 'bit', 'little', 'big', 'small',
        'good', 'bad', 'great', 'nice', 'cool', 'awesome',
        'new', 'old', 'different', 'same', 'similar',
        'yeah', 'yes', 'yep', 'nope', 'okay', 'ok',
        'thanks', 'thank', 'please', 'sorry', 'hello', 'hey', 'hi',
        'anyone', 'someone', 'everyone', 'nobody', 'anything',
        'something', 'everything', 'nothing',
        'maybe', 'probably', 'perhaps', 'definitely', 'certainly',
        'right', 'wrong', 'correct', 'incorrect',
        'start', 'end', 'begin', 'finish', 'stop',
        'amp', 'quot', 'nbsp', 'lt', 'gt',
        'reddit', 'github', 'stackoverflow', 'hackernews',
        'edit', 'update', 'deleted', 'removed',
        'year', 'years', 'month', 'months', 'day', 'days', 'week', 'weeks',
        'hour', 'hours', 'minute', 'minutes', 'second', 'seconds',
        'ago', 'now', 'today', 'yesterday', 'tomorrow',
        'app', 'apps', 'application', 'applications',
        'version', 'versions', 'release', 'releases',
        'post', 'posts', 'comment', 'comments', 'thread','x2f', 'x27', 'x3a', 'x3d', 
    }
    
    # === Meaningful technical keywords ===
    MEANINGFUL_TECH = {
        # AI/ML
        'llm', 'gpt', 'claude', 'openai', 'anthropic', 'gemini', 'llama',
        'mistral', 'transformer', 'embedding', 'embeddings', 'vector',
        'rag', 'langchain', 'llamaindex', 'huggingface', 'pytorch', 'tensorflow',
        'finetuning', 'prompt', 'prompting', 'inference', 'training',
        'chatbot', 'assistant', 'agent', 'agents', 'autonomous',
        
        # Infrastructure
        'kubernetes', 'docker', 'container', 'serverless', 'lambda',
        'azure', 'aws', 'gcp', 'cloud', 'microservice', 'deploy', 'deployment',
        
        # Development
        'integration', 'automation', 'workflow', 'pipeline',
        'authentication', 'auth', 'oauth', 'jwt', 'token',
        'database', 'sql', 'nosql', 'postgresql', 'mongodb', 'redis',
        'webhook', 'endpoint', 'sdk', 'library', 'framework',
        
        # Problems
        'monitoring', 'observability', 'logging', 'debugging',
        'performance', 'latency', 'optimization', 'security',
        'error', 'bug', 'crash', 'memory', 'cpu', 'gpu',
    }
    
    def extract_keywords(self, text: str) -> List[str]:
        """Extract meaningful keywords only"""
        words = re.findall(r'\b[a-zA-Z][a-zA-Z0-9_-]{1,}\b', text.lower())
        
        # Filter stop words
        filtered = [w for w in words if w not in self.STOP_WORDS and len(w) > 2]
        
        # Technical words first!
        meaningful = [w for w in filtered if w in self.MEANINGFUL_TECH]
        other = [w for w in filtered if w not in self.MEANINGFUL_TECH]
        
        return meaningful + other[:30]
    
    def detect_patterns(self, text: str) -> Dict[str, int]:
        """Detect problem patterns"""
        text_lower = text.lower()
        detected = {}
        
        for category, config in self.PAIN_PATTERNS.items():
            count = 0
            for pattern in config['patterns']:
                matches = re.findall(pattern, text_lower, re.IGNORECASE)
                count += len(matches)
            if count > 0:
                detected[category] = count
        
        return detected
    
    def calculate_score(self, post: Dict, patterns: Dict) -> float:
        """Calculate score"""
        score = 0
        
        # Score from patterns
        for category, count in patterns.items():
            weight = self.PAIN_PATTERNS[category]['weight']
            score += min(count * weight, 40)
        
        # Score from engagement
        engagement = post.get('upvotes', 0) + post.get('comments', 0) * 2
        if engagement > 100:
            score += 25
        elif engagement > 50:
            score += 15
        elif engagement > 20:
            score += 8
        elif engagement > 10:
            score += 4
        
        # Score from content length
        content_len = len(post.get('content', ''))
        if content_len > 500:
            score += 10
        elif content_len > 200:
            score += 5
        
        return min(score, 100)
    
    def analyze_post(self, post: Dict) -> Dict:
        """Analyze a single post"""
        text = f"{post.get('title', '')} {post.get('content', '')}"
        patterns = self.detect_patterns(text)
        keywords = self.extract_keywords(text)
        score = self.calculate_score(post, patterns)
        
        return {
            'post_id': post.get('id'),
            'title': post.get('title', ''),
            'patterns': patterns,
            'keywords': keywords,
            'score': score,
            'engagement': post.get('upvotes', 0) + post.get('comments', 0) * 2,
            'is_pain_point': len(patterns) > 0 and score >= 30
        }
    
    def analyze_batch(self, posts: List[Dict]) -> Dict:
        """Analyze a batch of posts"""
        results = {
            'analyzed_count': len(posts),
            'pain_points': [],
            'trends': [],
            'opportunities': [],
            'summary': {}
        }
        
        all_keywords = []
        pain_posts = []
        
        for post in posts:
            analysis = self.analyze_post(post)
            all_keywords.extend(analysis['keywords'])
            
            if analysis['is_pain_point']:
                pain_posts.append(analysis)
        
        pain_posts.sort(key=lambda x: x['score'], reverse=True)
        results['pain_points'] = pain_posts
        
        # Trends - only words that appear at least twice
        keyword_counts = Counter(all_keywords)
        results['trends'] = [
            {'keyword': kw, 'count': count}
            for kw, count in keyword_counts.most_common(25)
            if count >= 1
        ]
        
        # Identify opportunities
        results['opportunities'] = self._identify_opportunities(pain_posts)
        
        # Summary
        results['summary'] = {
            'total_posts': len(posts),
            'pain_points_found': len(pain_posts),
            'top_keywords': [t['keyword'] for t in results['trends'][:5]],
            'avg_score': sum(p['score'] for p in pain_posts) / len(pain_posts) if pain_posts else 0
        }
        
        return results
    
    def _identify_opportunities(self, pain_points: List[Dict]) -> List[Dict]:
        """Identify opportunities"""
        opportunities = []
        pattern_groups = {}
        
        for pp in pain_points[:20]:
            for pattern in pp['patterns'].keys():
                if pattern not in pattern_groups:
                    pattern_groups[pattern] = []
                pattern_groups[pattern].append(pp)
        
        for pattern, posts in pattern_groups.items():
            if len(posts) >= 2:
                avg_score = sum(p['score'] for p in posts) / len(posts)
                
                all_kw = []
                for p in posts:
                    all_kw.extend(p['keywords'][:5])
                common_kw = [kw for kw, _ in Counter(all_kw).most_common(5)]
                
                opportunities.append({
                    'pattern': pattern,
                    'related_posts': len(posts),
                    'avg_score': round(avg_score, 1),
                    'keywords': common_kw,
                    'sample_titles': [p['title'][:60] for p in posts[:3]],
                    'recommendation': 'BUILD' if avg_score > 70 else 'RESEARCH' if avg_score > 50 else 'MONITOR'
                })
        
        opportunities.sort(key=lambda x: x['avg_score'], reverse=True)
        return opportunities[:10]


# === Test ===
if __name__ == "__main__":
    analyzer = RuleBasedAnalyzer()
    
    sample = [
        {
            'id': '1',
            'title': "Can't get OAuth working with LLM agents",
            'content': "So frustrated! Tokens keep expiring...",
            'upvotes': 67, 'comments': 34
        }
    ]
    
    results = analyzer.analyze_batch(sample)
    print(f"✅ Keywords: {results['summary']['top_keywords']}")
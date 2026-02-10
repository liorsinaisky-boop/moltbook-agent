"""
Local RAG with ChromaDB - Free!
Enables semantic search on posts
"""
from typing import List, Dict, Optional

try:
    import chromadb
    HAS_CHROMA = True
except ImportError:
    HAS_CHROMA = False
    print("⚠️  ChromaDB not installed. Run: pip install chromadb")


class LocalVectorStore:
    """Local vector store"""
    
    def __init__(self, persist_dir: str = "data/chroma"):
        if not HAS_CHROMA:
            self.enabled = False
            return
        
        self.enabled = True
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(
            name="posts",
            metadata={"hnsw:space": "cosine"}
        )
    
    def add_documents(self, posts: List[Dict]) -> int:
        """Add documents"""
        if not self.enabled:
            return 0
        
        ids = [p['id'] for p in posts]
        documents = [f"{p.get('title', '')} {p.get('content', '')}" for p in posts]
        metadatas = [{'source': p.get('source', ''), 'score': p.get('score', 0)} for p in posts]
        
        self.collection.add(ids=ids, documents=documents, metadatas=metadatas)
        return len(ids)
    
    def search(self, query: str, top_k: int = 5) -> List[Dict]:
        """Semantic search"""
        if not self.enabled:
            return []
        
        results = self.collection.query(
            query_texts=[query],
            n_results=top_k
        )
        
        return [
            {
                'id': results['ids'][0][i],
                'content': results['documents'][0][i],
                'distance': results['distances'][0][i] if results['distances'] else 0
            }
            for i in range(len(results['ids'][0]))
        ]
    
    def count(self) -> int:
        """Count documents"""
        if not self.enabled:
            return 0
        return self.collection.count()


# --- Test ---
if __name__ == "__main__":
    store = LocalVectorStore("test_chroma")
    
    # Add documents
    store.add_documents([
        {'id': '1', 'title': 'OAuth problems', 'content': 'Having issues with authentication'},
        {'id': '2', 'title': 'LLM monitoring', 'content': 'Need better observability for models'}
    ])
    
    # Search
    results = store.search("authentication issues")
    print(f"Found: {len(results)} results")
    for r in results:
        print(f"  - {r['content'][:50]}...")
    
    print("\n✅ Vector store works!")
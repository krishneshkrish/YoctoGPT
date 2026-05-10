# scripts/build_vectordb.py
import json
import chromadb
from sentence_transformers import SentenceTransformer
from pathlib import Path

class VectorDBBuilder:
    """Build ChromaDB vector database"""
    
    def __init__(
        self,
        chunks_file="data/processed/chunks.jsonl",
        db_path="data/vectordb",
        embedding_model="sentence-transformers/all-MiniLM-L6-v2" # Using the fast CPU-optimized model
    ):
        self.chunks_file = Path(chunks_file)
        self.db_path = Path(db_path)
        self.db_path.mkdir(parents=True, exist_ok=True)
        
        print(f"Loading embedding model: {embedding_model}...")
        self.embedding_model = SentenceTransformer(embedding_model)
        
        print(f"Initializing ChromaDB at: {self.db_path}")
        self.client = chromadb.PersistentClient(path=str(self.db_path))
        
    def load_chunks(self):
        """Load chunks from JSONL file"""
        chunks = []
        with open(self.chunks_file, 'r', encoding='utf-8') as f:
            for line in f:
                chunks.append(json.loads(line))
        print(f"Loaded {len(chunks)} chunks")
        return chunks

    def build_database(self):
        """Build the vector database"""
        chunks = self.load_chunks()
        
        # Clear out any existing collection with the same name
        try:
            self.client.delete_collection("yocto_knowledge")
        except Exception:
            pass
            
        collection = self.client.create_collection(
            name="yocto_knowledge",
            metadata={"hnsw:space": "cosine"}
        )
        
        batch_size = 100
        print(f"Generating embeddings and adding {len(chunks)} chunks to database in batches...")
        
        # Process in batches to save RAM
        for i in range(0, len(chunks), batch_size):
            batch_chunks = chunks[i:i + batch_size]
            
            # Extract data
            ids = [chunk['id'] for chunk in batch_chunks]
            documents = [chunk['content'] for chunk in batch_chunks]
            metadatas = [chunk['metadata'] for chunk in batch_chunks]
            
            # Generate embeddings
            print(f"Processing batch {(i // batch_size) + 1} of {(len(chunks) // batch_size) + 1}...")
            embeddings = self.embedding_model.encode(documents, convert_to_numpy=True).tolist()
            
            # Add to DB
            collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            
        print("\nDatabase built successfully!")
        print(f"Total documents in collection: {collection.count()}")

    def test_query(self, query="How to create a Python recipe?"):
        """Test the database with a sample query"""
        collection = self.client.get_collection("yocto_knowledge")
        print(f"\nTest query: '{query}'")
        
        query_embedding = self.embedding_model.encode([query]).tolist()
        
        results = collection.query(
            query_embeddings=query_embedding,
            n_results=3
        )
        
        print("\nTop 3 results:")
        for i, (doc, meta) in enumerate(zip(results['documents'][0], results['metadatas'][0]), 1):
            print(f"\n[{i}] Source Type: {meta.get('source_type', 'Unknown')}")
            print(f"Preview: {doc[:150]}...")

if __name__ == "__main__":
    builder = VectorDBBuilder()
    builder.build_database()
    builder.test_query()
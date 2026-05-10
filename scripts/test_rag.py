# scripts/test_rag.py
import chromadb
from sentence_transformers import SentenceTransformer
from google import genai
from google.genai import types
import sqlite3

class YoctoRAG:
    def __init__(self, db_path="data/vectordb", embedding_model="sentence-transformers/all-MiniLM-L6-v2"):
        # 1. Initialize Retrieval
        self.embedding_model = SentenceTransformer(embedding_model)
        
        # We use self.chroma_client here so it doesn't conflict with Gemini
        self.chroma_client = chromadb.PersistentClient(path=db_path)
        self.collection = self.chroma_client.get_collection("yocto_knowledge")
        
        # 2. NEW GEMINI LLM SETUP (Using the new google-genai SDK)
        # PASTE YOUR API KEY BELOW
        self.gemini_client = genai.Client(api_key="AIzaSyBlHpKLjNiI0rZFO9OYlh_f84BveOHmLD8")
        self.llm_model = "gemini-2.5-flash"

        # 3. Initialize SQLite Chat History
        self.db_conn = sqlite3.connect("data/chat_history.db", check_same_thread=False)
        self.cursor = self.db_conn.cursor()
        
        # Create Sessions Table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        # Create History Table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER,
                role TEXT,
                content TEXT,
                FOREIGN KEY(session_id) REFERENCES sessions(id)
            )
        ''')
        self.db_conn.commit()

    def create_session(self, title):
        self.cursor.execute('INSERT INTO sessions (title) VALUES (?)', (title,))
        self.db_conn.commit()
        return self.cursor.lastrowid

    def get_sessions(self):
        self.cursor.execute('SELECT id, title, datetime(created_at, "localtime") FROM sessions ORDER BY id DESC LIMIT 10')
        return self.cursor.fetchall()

    def retrieve(self, query, top_k=10):
        query_embedding = self.embedding_model.encode([query]).tolist()
        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k
        )
        
        docs = []
        for i, (doc, meta) in enumerate(zip(results['documents'][0], results['metadatas'][0])):
            docs.append({
                'content': doc,
                'metadata': meta
            })
        return docs

    def generate(self, query, retrieved_docs, session_id):
        # Format the retrieved context
        context_parts = []
        for i, doc in enumerate(retrieved_docs, 1):
            source_type = doc['metadata'].get('source_type', 'Unknown')
            source_url = doc['metadata'].get('source_url', 'Local Data')
            context_parts.append(f"[Source {i}] (Type: {source_type} | URL: {source_url}):\n{doc['content']}\n")
            
        context_str = "\n".join(context_parts)
        
        prompt = f"""You are YoctoGPT, an expert assistant for the Yocto Project.
You must answer the question using ONLY the context below.
If code blocks are give update the errors in the code donot change the entire code. 
If the context uses outdated BitBake override syntax (like _append or _prepend), you MUST convert it to modern colon syntax (like :append or :prepend) in your final answer.

CONTEXT:
{context_str}

QUESTION: {query}"""
        # Save user query to history
        self.cursor.execute('INSERT INTO history (session_id, role, content) VALUES (?, ?, ?)', (session_id, "user", query))
        self.db_conn.commit()

        # Connect to Gemini API using the new SDK methods
        response = self.gemini_client.models.generate_content_stream(
            model=self.llm_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0,
            )
        )
        
        def stream_generator():
            full_answer = ""
            for chunk in response:
                if chunk.text:
                    full_answer += chunk.text
                    yield chunk.text
            
            # Save AI response to history
            self.cursor.execute('INSERT INTO history (session_id, role, content) VALUES (?, ?, ?)', (session_id, "assistant", full_answer))
            self.db_conn.commit()
                        
        return stream_generator(), retrieved_docs
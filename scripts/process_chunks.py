# scripts/process_chunks.py
import json
import uuid
from pathlib import Path
from bs4 import BeautifulSoup

class ContentChunker:
    """Intelligent chunking for different Yocto content types"""
    
    def __init__(self, raw_data_dir="data/raw", output_file="data/processed/chunks.jsonl"):
        self.raw_dir = Path(raw_data_dir)
        self.output_file = Path(output_file)
        self.output_file.parent.mkdir(parents=True, exist_ok=True)
        self.all_chunks = []

    def chunk_recipe(self, recipe):
        """Rule 1: Keep BitBake recipes as whole chunks"""
        content = recipe.get('content', '')
        metadata = recipe.get('metadata', {})
        
        if not content.strip():
            return []
            
        return [{
            'id': f"recipe_{uuid.uuid4().hex[:8]}",
            'content': content,
            'metadata': {
                'source_type': 'recipe',
                'source_url': metadata.get('path', ''),
                'layer': metadata.get('layer', 'unknown'),
                'package': metadata.get('package', 'unknown'),
                'has_code': True,
                'chunk_type': 'recipe_whole'
            }
        }]

    def chunk_documentation(self, doc):
        """Rule 2: Split documentation by size/paragraphs"""
        chunks = []
        text = doc.get('content', '')
        paragraphs = text.split('\n\n')
        
        current_chunk = f"Title: {doc.get('title', 'Untitled')}\n\n"
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
                
            if len(current_chunk) + len(para) > 1500:
                chunks.append({
                    'id': f"doc_{uuid.uuid4().hex[:8]}",
                    'content': current_chunk.strip(),
                    'metadata': {
                        'source_type': 'docs',
                        'source_url': doc.get('url', ''),
                        'has_code': '```' in current_chunk or '$ ' in current_chunk,
                        'chunk_type': 'doc_section'
                    }
                })
                current_chunk = f"Title: {doc.get('title', 'Untitled')}\n\n"
            current_chunk += para + "\n\n"
            
        if current_chunk.strip() and current_chunk.strip() != f"Title: {doc.get('title', 'Untitled')}":
            chunks.append({
                'id': f"doc_{uuid.uuid4().hex[:8]}",
                'content': current_chunk.strip(),
                'metadata': {
                    'source_type': 'docs',
                    'source_url': doc.get('url', ''),
                    'has_code': '```' in current_chunk or '$ ' in current_chunk,
                    'chunk_type': 'doc_section'
                }
            })
        return chunks

    def chunk_qa(self, qa):
        """Rule 3: Keep StackOverflow Q&A pairs together"""
        title = qa.get('title', '')
        body = BeautifulSoup(qa.get('body', ''), 'html.parser').get_text(separator='\n')
        
        answer_text = ""
        if qa.get('accepted_answer'):
            answer_html = qa['accepted_answer'].get('body', '')
            answer_text = BeautifulSoup(answer_html, 'html.parser').get_text(separator='\n')
            
        content = f"Question: {title}\n{body}\n\nAnswer:\n{answer_text}"
        
        return [{
            'id': f"qa_{uuid.uuid4().hex[:8]}",
            'content': content.strip(),
            'metadata': {
                'source_type': 'qa',
                'source_url': qa.get('link', ''),
                'votes': qa.get('score', 0),
                'has_code': '<code>' in qa.get('body', ''),
                'chunk_type': 'qa_pair'
            }
        }]

    def chunk_bugzilla(self, bug):
        """Rule 4: Keep Bugzilla Error Reports and Solutions together"""
        bug_id = bug.get('bug_id', 'unknown')
        summary = bug.get('summary', '')
        error_report = bug.get('error_report', '')
        solution = bug.get('solution', '')

        content = f"Bug {bug_id}: {summary}\n\nError Report/Log:\n{error_report}\n\nSolution/Fix:\n{solution}"

        return [{
            'id': f"bug_{bug_id}_{uuid.uuid4().hex[:4]}",
            'content': content.strip(),
            'metadata': {
                'source_type': 'bugzilla',
                'source_url': bug.get('url', ''),
                'component': bug.get('component', 'unknown'),
                'has_code': True,
                'chunk_type': 'bug_report'
            }
        }]

    def chunk_golden_faq(self, faq):
        """Rule 5: Keep Golden FAQs perfectly intact as authoritative answers"""
        error = faq.get('error_message', '')
        expl = faq.get('explanation', '')
        sol = faq.get('solution', '')
        
        content = f"COMMON YOCTO ERROR: {error}\n\nEXPLANATION:\n{expl}\n\nEXACT SOLUTION:\n{sol}"
        
        return [{
            'id': f"golden_{uuid.uuid4().hex[:6]}",
            'content': content.strip(),
            'metadata': {
                'source_type': 'golden_dataset',
                'source_url': 'Curated Knowledge Base',
                'chunk_type': 'golden_faq'
            }
        }]

    def process_all(self):
        """Process all raw data sources"""
        # 1. Process Documentation
        docs_file = self.raw_dir / "docs/yocto_docs.json"
        if docs_file.exists():
            print("Processing Documentation...")
            with open(docs_file, 'r', encoding='utf-8') as f:
                for doc in json.load(f):
                    self.all_chunks.extend(self.chunk_documentation(doc))

        # 2. Process Recipes
        recipes_file = self.raw_dir / "recipes/recipes.json"
        if recipes_file.exists():
            print("Processing Recipes...")
            with open(recipes_file, 'r', encoding='utf-8') as f:
                for recipe in json.load(f):
                    self.all_chunks.extend(self.chunk_recipe(recipe))

        # 3. Process Stack Overflow
        qa_file = self.raw_dir / "stackoverflow/stackoverflow.json"
        if qa_file.exists():
            print("Processing Stack Overflow...")
            with open(qa_file, 'r', encoding='utf-8') as f:
                for qa in json.load(f):
                    self.all_chunks.extend(self.chunk_qa(qa))
                    
        # 4. Process Bugzilla
        bugs_file = self.raw_dir / "bugzilla/yocto_bugs.json"
        if bugs_file.exists():
            print("Processing Bugzilla...")
            with open(bugs_file, 'r', encoding='utf-8') as f:
                for bug in json.load(f):
                    self.all_chunks.extend(self.chunk_bugzilla(bug))

        # 5. Process Golden FAQs (NEW)
        golden_file = self.raw_dir / "golden_faqs.json"
        if golden_file.exists():
            print("Processing Golden FAQs...")
            with open(golden_file, 'r', encoding='utf-8') as f:
                for faq in json.load(f):
                    self.all_chunks.extend(self.chunk_golden_faq(faq))

        # Save to JSONL format
        print(f"\nSaving {len(self.all_chunks)} chunks to {self.output_file}...")
        with open(self.output_file, 'w', encoding='utf-8') as f:
            for chunk in self.all_chunks:
                f.write(json.dumps(chunk, ensure_ascii=False) + '\n')
        print("Done!")

if __name__ == "__main__":
    chunker = ContentChunker()
    chunker.process_all()
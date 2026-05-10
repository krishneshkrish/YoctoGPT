# scripts/collect_stackoverflow.py
import requests
import json
import time
from pathlib import Path

class StackOverflowCollector:
    """Collect Yocto questions from Stack Overflow"""
    
    def __init__(self, output_dir="data/raw/stackoverflow"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.api_url = "https://api.stackexchange.com/2.3/questions"
        self.questions = []

    def fetch_questions(self, tag='yocto', max_pages=3):
        """Fetch questions from Stack Overflow API"""
        for page in range(1, max_pages + 1):
            params = {
                'tagged': tag,
                'site': 'stackoverflow',
                'filter': 'withbody', # Include the actual question text
                'pagesize': 100,
                'page': page,
                'sort': 'votes',
                'order': 'desc'
            }
            
            try:
                print(f"Fetching page {page} of {max_pages}...")
                response = requests.get(self.api_url, params=params)
                response.raise_for_status()
                data = response.json()
                
                for item in data.get('items', []):
                    question = {
                        'question_id': item['question_id'],
                        'title': item['title'],
                        'body': item['body'],
                        'tags': item['tags'],
                        'score': item['score'],
                        'view_count': item.get('view_count', 0),
                        'answer_count': item.get('answer_count', 0),
                        'is_answered': item.get('is_answered', False),
                        'link': item['link'],
                        'creation_date': item['creation_date']
                    }
                    
                    # Fetch accepted answer if it exists
                    if item.get('accepted_answer_id'):
                        question['accepted_answer'] = self.fetch_answer(item['accepted_answer_id'])
                        
                    self.questions.append(question)
                
                # If there are no more pages, stop early
                if not data.get('has_more', False):
                    break
                    
                # Respect StackExchange rate limits (sleep 1 second between pages)
                time.sleep(1) 
                
            except Exception as e:
                print(f"Error fetching page {page}: {e}")
                break

    def fetch_answer(self, answer_id):
        """Fetch a specific answer"""
        url = f"https://api.stackexchange.com/2.3/answers/{answer_id}"
        params = {
            'site': 'stackoverflow',
            'filter': 'withbody' # Get the HTML body of the answer
        }
        try:
            # Small delay to prevent API bans when fetching many answers
            time.sleep(0.5)
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            if data.get('items'):
                item = data['items'][0]
                return {
                    'body': item['body'],
                    'score': item['score']
                }
        except Exception as e:
            print(f"Error fetching answer {answer_id}: {e}")
        return None

    def save_results(self):
        """Save collected questions to JSON"""
        output_file = self.output_dir / "stackoverflow.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.questions, f, indent=2, ensure_ascii=False)
        print(f"\nSaved {len(self.questions)} questions to {output_file}")

    def run(self, max_pages=3):
        """Run the collector"""
        # Grabbing the top 300 most upvoted questions to build our MVP baseline
        self.fetch_questions(tag='yocto', max_pages=max_pages)
        self.save_results()

if __name__ == "__main__":
    collector = StackOverflowCollector()
    collector.run(max_pages=3)
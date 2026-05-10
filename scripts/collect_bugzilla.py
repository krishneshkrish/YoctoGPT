# scripts/collect_bugzilla.py
import requests
import json
import time
from pathlib import Path

class BugzillaCollector:
    """Collect resolved bugs and fixes from Yocto Bugzilla"""
    
    def __init__(self, output_dir="data/raw/bugzilla"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.base_url = "https://bugzilla.yoctoproject.org/rest"
        self.bugs_data = []

    def fetch_fixed_bugs(self, limit=200):
        """Fetch bugs that have been successfully resolved and fixed"""
        print(f"Fetching top {limit} recently fixed Yocto bugs...")
        
        # Query for resolved/fixed bugs
        params = {
            'bug_status': 'RESOLVED',
            'resolution': 'FIXED',
            'limit': limit,
            'order': 'Bug Number DESC' # Get the most recent ones
        }
        
        try:
            response = requests.get(f"{self.base_url}/bug", params=params, timeout=15)
            response.raise_for_status()
            bugs = response.json().get('bugs', [])
            
            print(f"Found {len(bugs)} bugs. Fetching comments/solutions for each (this takes a moment)...")
            
            for i, bug in enumerate(bugs, 1):
                bug_id = bug['id']
                
                # We need to fetch the comments to get the actual error and the fix
                comments = self.fetch_bug_comments(bug_id)
                
                if comments:
                    # The first comment is usually the bug report/error
                    error_report = comments[0]['text']
                    # The last comments usually contain the patch/fix explanation
                    solution = comments[-1]['text'] if len(comments) > 1 else "Fix applied in repository."
                    
                    self.bugs_data.append({
                        'bug_id': bug_id,
                        'summary': bug['summary'],
                        'component': bug['component'],
                        'version': bug.get('version', 'unknown'),
                        'error_report': error_report,
                        'solution': solution,
                        'url': f"https://bugzilla.yoctoproject.org/show_bug.cgi?id={bug_id}"
                    })
                
                # Polite rate limiting
                if i % 25 == 0:
                    print(f"Processed {i}/{len(bugs)} bugs...")
                time.sleep(0.2)
                
        except Exception as e:
            print(f"Error communicating with Bugzilla: {e}")

    def fetch_bug_comments(self, bug_id):
        """Fetch comments for a specific bug"""
        try:
            response = requests.get(f"{self.base_url}/bug/{bug_id}/comment", timeout=10)
            if response.status_code == 200:
                data = response.json()
                return data.get('bugs', {}).get(str(bug_id), {}).get('comments', [])
        except Exception as e:
            print(f"Error fetching comments for bug {bug_id}: {e}")
        return []

    def save_results(self):
        """Save collected bugs to JSON"""
        if not self.bugs_data:
            print("No bugs were collected.")
            return
            
        output_file = self.output_dir / "yocto_bugs.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.bugs_data, f, indent=2, ensure_ascii=False)
        print(f"\nSaved {len(self.bugs_data)} fixed bugs and their solutions to {output_file}")

    def run(self):
        # Let's grab the 200 most recent fixed bugs for our MVP
        self.fetch_fixed_bugs(limit=200)
        self.save_results()

if __name__ == "__main__":
    collector = BugzillaCollector()
    collector.run()
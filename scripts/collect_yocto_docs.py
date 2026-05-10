# scripts/collect_yocto_docs.py
import requests
import requests_cache
from bs4 import BeautifulSoup
from pathlib import Path
import time
from urllib.parse import urljoin, urlparse, urlunparse
import json

# Enable caching: Saves responses to 'yocto_cache.sqlite' for 24 hours
requests_cache.install_cache('yocto_cache', expire_after=86400)

class YoctoDocsScraper:
    """Scrape official Yocto documentation (Optimized)"""
    
    def __init__(self, output_dir="data/raw/docs"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # STRICT PATHS: Only crawl the 'current' release and bitbake to avoid infinite loops
        self.base_urls = [
            "https://docs.yoctoproject.org/current/",
            "https://docs.yoctoproject.org/bitbake/"
        ]
        self.visited = set()
        self.collected_data = []

    def normalize_url(self, url):
        """Remove trailing slashes and fragments to prevent duplicate visits"""
        parsed = urlparse(url)
        clean_url = urlunparse((parsed.scheme, parsed.netloc, parsed.path.rstrip('/'), parsed.params, parsed.query, ''))
        return clean_url

    def scrape_page(self, url):
        """Scrape a single page"""
        clean_url = self.normalize_url(url)
        
        if clean_url in self.visited:
            return
        self.visited.add(clean_url)
        
        try:
            response = requests.get(clean_url, timeout=10)
            
            # Fast-forward if reading from cache; otherwise, take a tiny 0.1s pause
            if getattr(response, 'from_cache', False):
                print(f"[CACHED] {clean_url}")
            else:
                print(f"[FETCHING] {clean_url}")
                time.sleep(0.1) 
                
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract main content
            main_content = soup.find('div', {'role': 'main'}) or soup.find('article')
            if main_content:
                for el in main_content.find_all(['nav', 'header', 'footer']):
                    el.decompose()
                
                text_content = main_content.get_text(separator='\n', strip=True)
                title_elem = soup.find('h1')
                title_text = title_elem.get_text(strip=True) if title_elem else "Untitled"
                
                # Only save pages that actually have content
                if len(text_content) > 100:
                    self.collected_data.append({
                        'title': title_text,
                        'content': text_content,
                        'url': clean_url
                    })
                
                # Find links
                for link in soup.find_all('a', href=True):
                    next_url = urljoin(url, link['href'])
                    
                    # Ensure the next URL strictly starts with our base URLs (prevents escaping the current version)
                    if any(next_url.startswith(base) for base in self.base_urls):
                        if '#' not in next_url and not next_url.endswith('.pdf'):
                            self.scrape_page(next_url)
                            
        except Exception as e:
            print(f"Error scraping {clean_url}: {e}")

    def save_results(self):
        """Save collected data"""
        output_file = self.output_dir / "yocto_docs.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.collected_data, f, indent=2, ensure_ascii=False)
        print(f"\nSaved {len(self.collected_data)} pages to {output_file}")

    def run(self):
        """Run the scraper"""
        for url in self.base_urls:
            self.scrape_page(url)
        self.save_results()

if __name__ == "__main__":
    scraper = YoctoDocsScraper()
    scraper.run()
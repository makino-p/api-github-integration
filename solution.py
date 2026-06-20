"""
GitHub API Integration Script (Optimized)

Fetches data from public GitHub API endpoints and saves to CSV files.
Optimized for faster execution with reduced pagination and authentication.

Endpoints:
- Python organization repositories (2 pages)
- cpython recent commits (1 page, 50/commit)
- cpython top contributors (1 page)
- Trending web scraping repositories
- Trending ETL repositories

Outputs:
- CSV files for each endpoint
- Detailed progress and summary statistics
"""

import requests
import time
import csv
import logging
from typing import Optional, List, Dict, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class RateLimitedSession(requests.Session):
    """Session class that handles GitHub API rate limiting"""
    def __init__(self):
        super().__init__()
        self.headers.update({
            'User-Agent': 'PythonScript/1.0',
            'Authorization': 'token YOUR_GITHUB_TOKEN'  # Replace with valid token for higher rate limits
        })
        self.request_count = 0
        self.rate_limit_remaining = 60  # Default unauthenticated limit
        self.rate_limit_reset = 0

    def get(self, url, **kwargs):
        """Make GET request with automatic rate limit handling"""
        while True:
            # Wait if rate limit is about to be exhausted
            if self.rate_limit_remaining <= 5 and time.time() < self.rate_limit_reset:
                sleep_time = self.rate_limit_reset - time.time() + 1
                logging.info(f"Rate limit low. Sleeping for {sleep_time:.2f} seconds.")
                time.sleep(sleep_time)
            
            # Make the request
            response = super().get(url, **kwargs)
            self.request_count += 1
            
            # Update rate limit information
            self.rate_limit_remaining = int(response.headers.get('X-RateLimit-Remaining', 0))
            self.rate_limit_reset = int(response.headers.get('X-RateLimit-Reset', 0))
            
            # Check for rate limit exceeded
            if response.status_code == 403 and 'rate limit exceeded' in response.text.lower():
                sleep_time = max(self.rate_limit_reset - time.time() + 1, 0)
                logging.warning(f"Rate limit exceeded. Sleeping until reset: {sleep_time:.2f} seconds.")
                time.sleep(sleep_time)
                continue
                
            return response

def retry_get(session: RateLimitedSession, url: str, max_retries: int = 1) -> Optional[requests.Response]:
    """Make GET request with exponential backoff retry logic"""
    retries = 0
    while retries <= max_retries:
        try:
            response = session.get(url)
            
            if response.status_code == 200:
                return response
            elif response.status_code >= 500:
                retries += 1
                wait = 2 ** retries
                logging.warning(f"Server error {response.status_code}. Retrying in {wait}s (attempt {retries}/{max_retries})")
                time.sleep(wait)
            elif response.status_code == 403:
                logging.warning("Rate limit exceeded during retry. Waiting...")
                time.sleep(10)
            else:
                logging.error(f"Failed {url} with status {response.status_code}")
                return None
                
        except requests.exceptions.RequestException as e:
            retries += 1
            wait = 2 ** retries
            logging.error(f"Request failed: {e}. Retrying in {wait}s (attempt {retries}/{max_retries})")
            time.sleep(wait)
    
    logging.error(f"Max retries exceeded for {url}")
    return None

def get_paginated(url: str, session: RateLimitedSession, max_pages: int = 2) -> List[Dict]:
    """Fetch paginated results from GitHub API"""
    results = []
    current_url = url
    page = 1
    
    while current_url and page <= max_pages:
        logging.info(f"Fetching page {page} from {url}")
        response = retry_get(session, current_url)
        
        if not response:
            break
            
        try:
            data = response.json()
            
            # Handle search endpoint format
            if isinstance(data, dict) and 'items' in data:
                results.extend(data['items'])
            elif isinstance(data, list):
                results.extend(data)
                
            # Get next page URL
            link_header = response.headers.get('Link')
            if link_header and 'rel="next"' in link_header:
                next_url = link_header.split(';')[0][1:-1]
                current_url = next_url
                page += 1
            else:
                break
                
        except ValueError as e:
            logging.error(f"JSON decode error: {e}")
            break
            
    return results

def fetch_organization_repos(session: RateLimitedSession) -> List[Dict]:
    """Fetch Python organization repositories"""
    logging.info("Fetching Python organization repositories")
    url = "https://api.github.com/orgs/python/repos"
    repos = get_paginated(url, session, max_pages=2)
    
    return [{
        'name': r['name'],
        'stars': r['stargazers_count'],
        'forks': r['forks_count'],
        'language': r['language'] or '',
        'description': r['description'] or '',
        'last_updated': r['pushed_at'],
        'open_issues': r['open_issues_count']
    } for r in repos]

def fetch_cpython_commits(session: RateLimitedSession) -> List[Dict]:
    """Fetch recent cpython commits with detailed information"""
    logging.info("Fetching cpython commits")
    base_url = "https://api.github.com/repos/python/cpython/commits?per_page=50"
    commits = get_paginated(base_url, session, max_pages=1)
    
    detailed_commits = []
    
    for idx, commit in enumerate(commits[:50]):  # Limit to first 50 commits
        sha = commit['sha']
        detail_url = f"https://api.github.com/repos/python/cpython/commits/{sha}"
        response = retry_get(session, detail_url)
        
        if not response:
            continue
            
        try:
            detail = response.json()
            commit_data = detail['commit']
            
            detailed_commits.append({
                'sha': sha,
                'author': commit_data['author']['name'],
                'date': commit_data['committer']['date'],
                'message': commit_data['message'][:72],
                'files_changed': len(detail.get('files', []))
            })
            
            # Progress logging
            if idx % 25 == 0 and idx > 0:
                logging.info(f"Fetched {idx}/{len(commits)} commit details")
                
        except (KeyError, ValueError) as e:
            logging.error(f"Error parsing commit {sha}: {e}")
            continue
            
    return detailed_commits

def fetch_cpython_contributors(session: RateLimitedSession) -> List[Dict]:
    """Fetch top cpython contributors with additional user data"""
    logging.info("Fetching cpython contributors")
    base_url = "https://api.github.com/repos/python/cpython/contributors?per_page=50"
    contributors = get_paginated(base_url, session, max_pages=1)
    
    detailed_contributors = []
    
    for idx, contributor in enumerate(contributors[:50]):  # Limit to first 50 contributors
        login = contributor['login']
        user_url = f"https://api.github.com/users/{login}"
        response = retry_get(session, user_url)
        
        if not response:
            repos_count = 0
        else:
            try:
                repos_count = response.json()['public_repos']
            except (KeyError, ValueError):
                repos_count = 0
                
        detailed_contributors.append({
            'login': login,
            'contributions': contributor['contributions'],
            'repos_count': repos_count
        })
        
        if idx % 10 == 0 and idx > 0:
            logging.info(f"Fetched {idx}/{len(contributors)} contributor details")
            
    return detailed_contributors

def fetch_trending_repositories(session: RateLimitedSession, query: str) -> List[Dict]:
    """Fetch trending repositories based on search query"""
    logging.info(f"Searching repositories: {query}")
    base_url = f"https://api.github.com/search/repositories?q={query}&sort=stars"
    results = get_paginated(base_url, session, max_pages=1)
    
    return [{
        'name': r['name'],
        'stars': r['stargazers_count'],
        'forks': r['forks_count'],
        'language': r['language'] or '',
        'description': r['description'] or '',
        'last_updated': r['pushed_at'],
        'open_issues': r['open_issues_count']
    } for r in results[:20]]

def save_to_csv(data: List[Dict], filename: str, fieldnames: List[str]) -> None:
    """Save data to CSV file"""
    if not data:
        logging.warning(f"No data to save to {filename}")
        return
        
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
        logging.info(f"Saved {len(data)} records to {filename}")
    except Exception as e:
        logging.error(f"Error saving to {filename}: {e}")

def main():
    """Main execution function"""
    print("── GITHUB API INTEGRATION ──")
    session = RateLimitedSession()
    
    # Track statistics
    stats = {
        'requests': 0,
        'rate_limit_used': 0,
        'endpoints': {}
    }
    
    try:
        # 1. Organization Repositories
        print("\n── FETCHING PYTHON ORG REPOSITORIES ──")
        repos_data = fetch_organization_repos(session)
        save_to_csv(repos_data, 'repos.csv', [
            'name', 'stars', 'forks', 'language', 'description', 'last_updated', 'open_issues'
        ])
        stats['endpoints']['repos'] = len(repos_data)
        
        # 2. cpython Commits
        print("\n── FETCHING CPYTHON COMMITS ──")
        commits_data = fetch_cpython_commits(session)
        save_to_csv(commits_data, 'commits.csv', [
            'sha', 'author', 'date', 'message', 'files_changed'
        ])
        stats['endpoints']['commits'] = len(commits_data)
        
        # 3. cpython Contributors
        print("\n── FETCHING CPYTHON CONTRIBUTORS ──")
        contributors_data = fetch_cpython_contributors(session)
        save_to_csv(contributors_data, 'contributors.csv', [
            'login', 'contributions', 'repos_count'
        ])
        stats['endpoints']['contributors'] = len(contributors_data)
        
        # 4. Trending Web Scraping Repos
        print("\n── FETCHING TRENDING WEB SCRAPING REPOS ──")
        scraping_data = fetch_trending_repositories(
            session, "web-scraping+language:python"
        )
        save_to_csv(scraping_data, 'trending_scraping.csv', [
            'name', 'stars', 'forks', 'language', 'description', 'last_updated', 'open_issues'
        ])
        stats['endpoints']['scraping'] = len(scraping_data)
        
        # 5. Trending ETL Repos
        print("\n── FETCHING TRENDING ETL REPOS ──")
        etl_data = fetch_trending_repositories(
            session, "etl+pandas+language:python"
        )
        save_to_csv(etl_data, 'trending_etl.csv', [
            'name', 'stars', 'forks', 'language', 'description', 'last_updated', 'open_issues'
        ])
        stats['endpoints']['etl'] = len(etl_data)
        
        # Update statistics
        stats['requests'] = session.request_count
        stats['rate_limit_used'] = 60 - session.rate_limit_remaining
        
    except Exception as e:
        logging.error(f"Critical error during execution: {e}")
    
    # Print summary
    print("\n── SUMMARY ──")
    print(f"Total requests made: {stats['requests']}")
    print(f"Rate limit used: {stats['rate_limit_used']}/60")
    print("\nRecords per endpoint:")
    for endpoint, count in stats['endpoints'].items():
        print(f"- {endpoint}: {count} records")
    
    print("\nFiles saved in current directory:")
    print("- repos.csv (Python organization repositories)")
    print("- commits.csv (Recent cpython commits)")
    print("- contributors.csv (Top cpython contributors)")
    print("- trending_scraping.csv (Popular web scraping repos)")
    print("- trending_etl.csv (Popular ETL repos)")

if __name__ == '__main__':
    main()
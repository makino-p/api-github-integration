# api-github-integration

> API Integration — GitHub REST API Data Extractor

`API Integration` `REST API` `Requests` `JSON` `CSV`

---

## Overview

Create a professional GitHub REST API integration (public endpoints, no auth needed).

Requirements:
- Fetch data from these public GitHub API endpoints:
  * GET /orgs/python/repos — Python org public repos
  * GET /repos/python/cpython/commits?per_page=100 — recent commits
  * GET /repos/python/cpython/contributors?per_page=50 — top contributors
  * GET /search/repositories?q=web-scraping+language:python&sort=stars — popular scraping repos
  * GET /search/repositories?q=etl+pandas+language:python&sort=stars — popular ETL repos

- Implement with:
  * RateLimitedSession class: tracks X-RateLimi

## Features

- Fetch data from these public GitHub API endpoints:
- GET /orgs/python/repos — Python org public repos
- GET /repos/python/cpython/commits?per_page=100 — recent commits
- GET /repos/python/cpython/contributors?per_page=50 — top contributors
- GET /search/repositories?q=web-scraping+language:python&sort=stars — popular scraping repos
- GET /search/repositories?q=etl+pandas+language:python&sort=stars — popular ETL repos
- Implement with:
- RateLimitedSession class: tracks X-RateLimit-Remaining header, sleeps if < 5
- retry_get(url, max_retries=3) with exponential backoff
- Pagination: follow 'next' link in Link header until done or max_pages=5
- Extract and save:
- repos.csv: name, stars, forks, language, description, last_updated, open_issues
- commits.csv: sha, author, date, message (first 72 chars), files_changed
- contributors.csv: login, contributions, repos_count
- trending_scraping.csv: top 20 web scraping repos with stats
- trending_etl.csv: top 20 ETL repos with stats
- Print summary: request count, rate limit used, total records per endpoint

---

## Tech Stack

| Library | Purpose |
|---|---|
| `requests` | Data processing |

---

## Quick Start

```bash
git clone https://github.com/makino-p/api-github-integration.git
cd api-github-integration
pip install requests
python solution.py
```

## Dependencies

```bash
pip install requests
```

## Key Functions

- `retry_get()`
- `get_paginated()`
- `fetch_organization_repos()`
- `fetch_cpython_commits()`
- `fetch_cpython_contributors()`
- `fetch_trending_repositories()`
- `save_to_csv()`
- `main()`
- `get()`

## Output Files

| File | Description |
|---|---|
| `.git` | Generated output |
| `repos.csv` | Generated output |

---

## Project Stats

- **Lines of code**: 333
- **Functions**: 10
- **Output files**: 2

---

## Skills Demonstrated

`API Integration` `REST API` `Requests` `JSON` `CSV`

---

## License

MIT

# GitHub Opportunity Radar

GitHub Opportunity Radar is a Python MVP that turns GitHub Trending into a builder-focused opportunity report. Instead of only listing what is hot, it filters relevant repositories, reads their README, generates structured opportunity analysis, stores history in SQLite, and builds a Telegram morning report.

## What Phase 1 Does

- Scrapes GitHub Trending by `daily` or `weekly`
- Parses repository metadata
- Filters repos using builder-focused keywords
- Fetches each matched repository README from GitHub
- Cleans and truncates README content before analysis
- Runs an OpenAI-compatible LLM for structured JSON analysis
- Falls back to deterministic local analysis when `--no-llm` is used or the LLM fails
- Persists all analyzed repos into SQLite
- Ranks by `opportunity_score`
- Builds a Telegram-ready HTML report
- Supports `--dry-run` for local preview without sending messages

## Project Structure

```text
.
├── .env.example
├── README.md
├── data
│   └── .gitkeep
├── requirements.txt
└── src
    ├── __init__.py
    ├── analyzers
    │   ├── __init__.py
    │   ├── llm_analyzer.py
    │   ├── ranking.py
    │   └── scoring.py
    ├── config.py
    ├── delivery
    │   ├── __init__.py
    │   ├── telegram_report_builder.py
    │   └── telegram_sender.py
    ├── filters
    │   ├── __init__.py
    │   └── keyword_filter.py
    ├── logging_config.py
    ├── main.py
    ├── models
    │   ├── __init__.py
    │   ├── analysis.py
    │   ├── repo.py
    │   └── report.py
    ├── persistence
    │   ├── __init__.py
    │   ├── db.py
    │   ├── report_store.py
    │   └── repository_store.py
    ├── processors
    │   ├── __init__.py
    │   └── readme_cleaner.py
    ├── prompts
    │   └── opportunity_analysis.txt
    ├── scrapers
    │   ├── __init__.py
    │   ├── readme_fetcher.py
    │   └── trending_scraper.py
    └── utils
        ├── __init__.py
        ├── http.py
        ├── text.py
        └── time_utils.py
```

## Required Environment Variables

Copy `.env.example` to `.env` and fill in the values you need.

Required for Telegram sending:

- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

Required for LLM analysis:

- `LLM_API_KEY`
- `LLM_BASE_URL`
- `LLM_MODEL`

Optional:

- `GITHUB_TOKEN` for a higher GitHub API rate limit when fetching READMEs

## Install

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Daily dry run:

```bash
python src/main.py --since daily --top 5 --dry-run
```

Weekly dry run without LLM:

```bash
python src/main.py --since weekly --top 5 --dry-run --no-llm
```

Send a real Telegram report:

```bash
python src/main.py --since daily --top 5
```

## SQLite Output

The SQLite database is created at `data/radar.db` by default. Phase 1 stores:

- `repo_snapshots`: one row per analyzed repo snapshot
- `report_runs`: one row per report execution

Stored repo fields include:

- `repo_name`
- `url`
- `description`
- `language`
- `stars_total`
- `stars_period`
- `since`
- `fetched_at`
- `matched_keywords`
- `readme_excerpt`
- `summary`
- `why_it_matters`
- `project_type`
- `opportunity_type`
- `action_suggestion`
- `personal_relevance`
- `opportunity_score`
- `reason`
- `raw_llm_response`
- `normalized_llm_json`

## Notes

- The pipeline is resilient to single-repo failures. One bad README fetch or one LLM error will not stop the full run.
- Telegram sending uses the raw Bot API over HTTPS and chunks long reports to stay within message limits.
- LLM responses store both the original model output and the normalized JSON used by the ranking pipeline.
- LLM responses are forced toward JSON output and fall back to deterministic analysis if parsing fails.

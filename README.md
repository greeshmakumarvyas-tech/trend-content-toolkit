# Trend-to-Content Toolkit

An automated end-to-end content research and generation pipeline that combines live Hacker News trends, custom opportunity scoring, GA4 traffic signals, and audience comment sentiment to generate structured short-form social media content packs using Gemini.

## Pipeline Architecture

1. **Collect (`src/collectors/trends.py`):** Fetches top live stories and top-level audience comments from the Hacker News API and saves timestamped JSON snapshots to `data/raw/`.
2. **Rank (`src/analytics/ranker.py`):** Scores stories using an opportunity formula that balances upvotes and active discussion (`score + comments_count * 1.5`).
3. **Match (`src/analytics/ga4_matcher.py`):** Maps trending topics against website demand signals (`data/ga4_sample.csv`) using keyword tokenization and demand scoring (`sessions * engagement_rate + conversions * 10`).
4. **Generate (`src/run_once.py`):** Grounds `gemini-3.5-flash-lite` with the top ranked story, GA4 match, and real Hacker News comments to produce a validated Pydantic `ContentPack` saved as Markdown (`outputs/pack.md`).

## Project Structure

```text
trend-content-toolkit/
├── data/
│   ├── raw/                 # Timestamped Hacker News JSON snapshots
│   └── ga4_sample.csv       # Sample GA4 page demand signals
├── outputs/
│   └── pack.md              # Generated structured content pack
├── src/
│   ├── analytics/
│   │   ├── ga4_matcher.py   # Keyword matcher for GA4 demand signals
│   │   └── ranker.py        # Opportunity scoring & ranking
│   ├── collectors/
│   │   └── trends.py        # Hacker News stories & comment fetcher
│   └── run_once.py          # End-to-end pipeline runner
├── .env                     # GEMINI_API_KEY configuration
└── README.md
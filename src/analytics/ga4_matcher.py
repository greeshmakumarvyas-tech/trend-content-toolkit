import csv
from pathlib import Path
import re


def load_ga4_pages(csv_path: Path = Path("data/ga4_sample.csv")) -> list[dict]:
    if not csv_path.exists():
        return []
    pages = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            sessions = float(row.get("sessions", 0) or 0)
            engagement = float(row.get("engagement_rate", 0) or 0)
            conversions = float(row.get("conversions", 0) or 0)
            pages.append({
                "page_path": row.get("page_path", ""),
                "sessions": sessions,
                "engagement_rate": engagement,
                "conversions": conversions,
                "demand_score": round(sessions * engagement + conversions * 10, 2),
            })
    return pages


def match_ga4_page(topic: str, pages: list[dict]) -> dict | None:
    topic_tokens = set(re.findall(r"[a-z0-9]+", topic.lower().replace(".", "")))
    if not pages or not topic_tokens:
        return None

    best_page = None
    best_overlap = 0
    for page in pages:
        path_tokens = set(re.findall(r"[a-z0-9]+", page["page_path"].lower()))
        overlap = len(topic_tokens & path_tokens)
        if overlap > best_overlap:
            best_overlap = overlap
            best_page = page

    if best_page is not None:
        return {**best_page, "match_type": "keyword", "overlap": best_overlap}

    top_page = max(pages, key=lambda p: p["demand_score"])
    return {**top_page, "match_type": "top_fallback", "overlap": 0}


if __name__ == "__main__":
    pages = load_ga4_pages()
    sample_topic = "Claymation with Three.js"
    match = match_ga4_page(sample_topic, pages)
    print(match)
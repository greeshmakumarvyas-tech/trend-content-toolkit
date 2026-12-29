import json
from datetime import datetime, timezone
from pathlib import Path
import requests


def fetch_hn_top_stories(limit: int = 10) -> list[dict]:
    """Fetch top stories from Hacker News (no API key required)."""
    ids = requests.get(
        "https://hacker-news.firebaseio.com/v0/topstories.json",
        timeout=15,
    ).json()[:limit]

    stories = []
    for story_id in ids:
        item = requests.get(
            f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json",
            timeout=15,
        ).json()
        if not item or item.get("type") != "story":
            continue
        stories.append({
            "id": story_id,
            "topic": item.get("title", ""),
            "url": item.get("url", ""),
            "score": item.get("score", 0),
            "comments_count": item.get("descendants", 0),
        })
    return stories


def save_snapshot(stories: list[dict]) -> Path:
    out_dir = Path("data/raw")
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    path = out_dir / f"hn_{stamp}.json"
    path.write_text(json.dumps(stories, indent=2), encoding="utf-8")
    return path

def fetch_hn_comments(story_id: int, limit: int = 8) -> list[str]:
    """Fetch up to `limit` top-level comment texts for a Hacker News story."""
    story = requests.get(
        f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json",
        timeout=15,
    ).json() or {}

    comment_ids = story.get("kids", [])[:limit]
    comments = []
    for cid in comment_ids:
        item = requests.get(
            f"https://hacker-news.firebaseio.com/v0/item/{cid}.json",
            timeout=15,
        ).json()
        if not item or item.get("deleted") or item.get("dead"):
            continue
        text = item.get("text", "").strip()
        if text:
            comments.append(text[:400])
    return comments
if __name__ == "__main__":
    data = fetch_hn_top_stories(limit=8)
    saved = save_snapshot(data)
    print(f"Saved {len(data)} stories to {saved}")
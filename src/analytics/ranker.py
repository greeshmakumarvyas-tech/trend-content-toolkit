from pathlib import Path
import json


def latest_hn_snapshot() -> Path:
    raw_dir = Path("data/raw")
    files = sorted(raw_dir.glob("hn_*.json"))
    if not files:
        raise FileNotFoundError("No hn_*.json files found in data/raw")
    return files[-1]


def rank_stories(stories: list[dict]) -> list[dict]:
    scored = []
    for s in stories:
        score = float(s.get("score", 0))
        comments = float(s.get("comments_count", 0))
        # Favor stories with both upvotes and active discussion
        opportunity_score = round(score + (comments * 1.5), 2)
        scored.append({**s, "opportunity_score": opportunity_score})
    return sorted(scored, key=lambda x: x["opportunity_score"], reverse=True)


if __name__ == "__main__":
    snap = latest_hn_snapshot()
    stories = json.loads(snap.read_text(encoding="utf-8"))
    ranked = rank_stories(stories)
    for i, row in enumerate(ranked[:5], start=1):
        print(f"{i}. [{row['opportunity_score']}] {row['topic']}")
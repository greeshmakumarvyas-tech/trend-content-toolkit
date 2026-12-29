import json
import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

# Allow importing from src/analytics and src/collectors
sys.path.append(str(Path(__file__).resolve().parent))
from analytics.ranker import latest_hn_snapshot, rank_stories
from analytics.ga4_matcher import load_ga4_pages, match_ga4_page
from collectors.trends import fetch_hn_comments

load_dotenv()


class HookOption(BaseModel):
    angle: str = Field(description="Contrarian, curiosity, proof, or common mistake")
    hook: str


class ContentPack(BaseModel):
    topic: str
    sentiment_summary: str
    hooks: list[HookOption]
    video_script_30s: str
    social_caption: str
    cta: str


def generate_content_pack(client: genai.Client, prompt: str, retries: int = 3) -> ContentPack:
    for attempt in range(1, retries + 1):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=ContentPack,
                    temperature=0.7,
                ),
            )
            return ContentPack.model_validate_json(response.text)
        except Exception as e:
            if attempt == retries:
                raise
            print(f"API hiccup ({e}); retrying in 5s ({attempt}/{retries})...")
            time.sleep(5)


def save_markdown(pack: ContentPack, top_item: dict, ga4_match: dict | None, out_path: Path) -> None:
    lines = [
        f"# Content Pack: {pack.topic}",
        "",
        f"**Source:** [{top_item['topic']}]({top_item.get('url', '')}) (Opportunity Score: {top_item['opportunity_score']})",
        f"**GA4 Signal:** `{ga4_match['page_path']}` ({ga4_match['match_type']}, demand_score={ga4_match['demand_score']})" if ga4_match else "**GA4 Signal:** None",
        "",
        f"**Sentiment Summary:** {pack.sentiment_summary}",
        "",
        "## Hook Variations",
    ]
    for h in pack.hooks:
        lines.append(f"- **{h.angle}:** {h.hook}")
    lines.extend([
        "",
        "## 30-Second Video Script",
        pack.video_script_30s,
        "",
        "## Social Caption",
        pack.social_caption,
        "",
        f"**CTA:** {pack.cta}",
    ])
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY in .env")
    client = genai.Client(api_key=api_key)

    # 1. Load & rank stories
    snapshot_path = latest_hn_snapshot()
    stories = json.loads(snapshot_path.read_text(encoding="utf-8"))
    ranked = rank_stories(stories)

    # 2. Load GA4 demand signals
    ga4_pages = load_ga4_pages(Path("data/ga4_sample.csv"))

    # 3. Generate packs for top 3 stories
    top_n = 3
    out_dir = Path("outputs")
    out_dir.mkdir(parents=True, exist_ok=True)

    for idx, top_item in enumerate(ranked[:top_n], start=1):
        print(f"\n[{idx}/{top_n}] Generating content pack for: {top_item['topic']}")
        ga4_match = match_ga4_page(top_item["topic"], ga4_pages)
        comments = fetch_hn_comments(top_item["id"], limit=8)
        print(f"Fetched {len(comments)} HN comments for sentiment grounding.")

        prompt = f"""
You are a sharp short-form content strategist.
Create a content pack grounded in this trending Hacker News story and audience comments.

Story: {top_item['topic']}
URL: {top_item.get('url', '')}
Opportunity Score: {top_item['opportunity_score']}
GA4 Match: {json.dumps(ga4_match, indent=2)}
Audience Comments (use these for real sentiment & objections):
{json.dumps(comments, indent=2)}
"""
        pack = generate_content_pack(client, prompt)
        out_path = out_dir / f"pack_{idx}.md"
        save_markdown(pack, top_item, ga4_match, out_path)
        print(f"Saved -> {out_path}")

    print("\nDone! Generated all 3 content packs in outputs/.")


if __name__ == "__main__":
    main()
import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

# Allow importing from src/analytics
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


def main():
    # 1. Load & rank your latest live Hacker News snapshot
    snap = latest_hn_snapshot()
    stories = json.loads(snap.read_text(encoding="utf-8"))
    top_item = rank_stories(stories)[0]
    print(f"Generating content pack for #1 topic: {top_item['topic']}")

    # 2. Match against GA4 CSV data
    ga4_pages = load_ga4_pages()
    ga4_match = match_ga4_page(top_item["topic"], ga4_pages)
    comments = fetch_hn_comments(top_item["id"], limit=8)
    print(f"Fetched {len(comments)} HN comments for sentiment grounding.")

    # 3. Call Gemini with a strict Pydantic output schema
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    prompt = f"""
You are a sharp short-form content strategist.
Turn this live trending topic and GA4 demand signal into a ready-to-shoot content pack.

Topic: {top_item['topic']}
URL: {top_item.get('url', '')}
HN Score: {top_item.get('score', 0)}
Comments Count: {top_item.get('comments_count', 0)}
Opportunity Score: {top_item.get('opportunity_score', 0)}
GA4 Match: {json.dumps(ga4_match, indent=2)}
Audience Comments (use these for real sentiment & objections):
{json.dumps(comments, indent=2)}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ContentPack,
            temperature=0.7,
        ),
    )

    pack = ContentPack.model_validate_json(response.text)

    # 4. Save clean Markdown output
    out_path = Path("outputs/pack.md")
    out_path.parent.mkdir(parents=True, exist_ok=True)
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
    print(f"Done! Saved content pack to {out_path}")


if __name__ == "__main__":
    main()
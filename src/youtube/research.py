"""YouTube research logic using YouTube Data API."""

from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

import anthropic
from googleapiclient.discovery import build
import re


def _is_english_title(title: str) -> bool:
    """Check if title is English (Latin alphabet, allows smart quotes and emojis)."""
    # Normalize smart quotes and common unicode punctuation to ASCII
    title_normalized = title
    # Replace smart quotes with regular quotes
    title_normalized = title_normalized.replace(''', "'").replace(''', "'")
    title_normalized = title_normalized.replace('"', '"').replace('"', '"')
    title_normalized = title_normalized.replace('–', '-').replace('—', '-')

    # Remove emojis and other symbols for the check (keep only letters)
    letters_only = re.sub(r'[^a-zA-Z\u00C0-\u00FF]', '', title_normalized)

    if not letters_only:
        return False

    # Check if letters are Latin alphabet (a-z, A-Z, and extended Latin like é, ñ)
    # Block Arabic, Hebrew, Thai, Chinese, Japanese, Korean, Cyrillic, Turkish special chars
    for char in letters_only:
        code = ord(char)
        # Allow basic Latin (A-Z, a-z) and some extended Latin (accents common in English loanwords)
        # But block Turkish special: ı (0x131), İ (0x130), ş (0x15F), Ş (0x15E), ğ (0x11F), Ğ (0x11E)
        if code > 0x024F:  # Beyond extended Latin
            return False
        if char in 'ıİşŞğĞ':  # Turkish specific
            return False

    return True


@dataclass
class VideoResult:
    """Represents a YouTube video search result."""
    title: str
    channel: str
    views: int
    duration: str
    url: str
    upload_date: str


def run_youtube_search(query: str, max_results: int = 10) -> list[VideoResult]:
    """
    Execute YouTube API search and return video results.

    Args:
        query: Search query string
        max_results: Maximum number of results to return

    Returns:
        List of VideoResult objects
    """
    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        print("DEBUG: YOUTUBE_API_KEY not set")
        return []

    try:
        youtube = build("youtube", "v3", developerKey=api_key)

        # Calculate date 30 days ago for filtering
        date_cutoff = (datetime.now() - timedelta(days=30)).isoformat() + "Z"

        # Search for videos (English only)
        search_response = youtube.search().list(
            q=query,
            part="id,snippet",
            type="video",
            order="viewCount",
            publishedAfter=date_cutoff,
            maxResults=max_results,
            relevanceLanguage="en",  # Prefer English content
            regionCode="US",  # Focus on US region
        ).execute()

        video_ids = [item["id"]["videoId"] for item in search_response.get("items", [])]

        if not video_ids:
            print(f"DEBUG: No videos found for query: {query}")
            return []

        # Get video details (view count, duration)
        videos_response = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            id=",".join(video_ids),
        ).execute()

        videos = []
        for item in videos_response.get("items", []):
            snippet = item.get("snippet", {})
            statistics = item.get("statistics", {})
            content_details = item.get("contentDetails", {})

            title = snippet.get("title", "Unknown")

            # Skip non-English titles
            if not _is_english_title(title):
                continue

            videos.append(VideoResult(
                title=title,
                channel=snippet.get("channelTitle", "Unknown"),
                views=int(statistics.get("viewCount", 0)),
                duration=_parse_duration(content_details.get("duration", "")),
                url=f"https://www.youtube.com/watch?v={item['id']}",
                upload_date=_format_date(snippet.get("publishedAt", "")),
            ))

        print(f"DEBUG: Found {len(videos)} videos for query: {query}")
        return videos

    except Exception as e:
        print(f"DEBUG: YouTube API error: {e}")
        return []


def _parse_duration(duration: str) -> str:
    """Parse ISO 8601 duration to readable format."""
    if not duration:
        return "N/A"

    # Duration format: PT#H#M#S
    duration = duration.replace("PT", "")
    hours = 0
    minutes = 0
    seconds = 0

    if "H" in duration:
        hours, duration = duration.split("H")
        hours = int(hours)
    if "M" in duration:
        minutes, duration = duration.split("M")
        minutes = int(minutes)
    if "S" in duration:
        seconds = int(duration.replace("S", ""))

    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


def _format_date(date_str: str) -> str:
    """Format ISO date to readable format."""
    if not date_str:
        return "Unknown"

    try:
        dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        return dt.strftime("%m/%d/%Y")
    except Exception:
        return date_str[:10] if len(date_str) >= 10 else date_str


def get_jewelry_research() -> dict:
    """
    Run jewelry-related YouTube searches and compile results.

    Returns:
        Dictionary with videos list and analysis insights
    """
    current_year = datetime.now().year
    queries = [
        f"engagement ring {current_year}",
        f"engagement ring trends {current_year}",
        f"custom engagement ring {current_year}",
    ]

    all_videos: list[VideoResult] = []
    seen_urls = set()

    # Run searches in parallel (fetch 25 each to account for non-English filtering)
    with ThreadPoolExecutor(max_workers=len(queries)) as executor:
        futures = {executor.submit(run_youtube_search, query, 25): query for query in queries}
        for future in as_completed(futures):
            results = future.result()
            for video in results:
                if video.url not in seen_urls:
                    seen_urls.add(video.url)
                    all_videos.append(video)

    # Sort by views descending
    all_videos.sort(key=lambda v: v.views, reverse=True)

    # Take top 10
    top_videos = all_videos[:10]

    # Generate insights
    insights = _generate_insights(top_videos)

    # Generate video suggestions
    suggestions = _generate_suggestions(top_videos)

    return {
        "videos": top_videos,
        "insights": insights,
        "suggestions": suggestions,
        "total_searched": len(all_videos),
    }


def _generate_insights(videos: list[VideoResult]) -> list[str]:
    """Generate AI-powered insights from top performing videos."""
    if not videos:
        return ["No videos found to analyze. Make sure YOUTUBE_API_KEY is set."]

    # Basic stats
    insights = []
    avg_views = sum(v.views for v in videos) / len(videos) if videos else 0
    top_views = videos[0].views if videos else 0
    insights.append(f"Top video has {top_views:,} views. Average views in top 10: {avg_views:,.0f}")

    # Try AI analysis
    ai_insights = _get_ai_analysis(videos)
    if ai_insights:
        insights.extend(ai_insights)
    else:
        # Fallback to basic analysis if AI fails
        insights.extend(_generate_basic_insights(videos))

    return insights


def _get_ai_analysis(videos: list[VideoResult]) -> list[str]:
    """Use Claude to analyze trending videos and generate insights."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return []

    # Build video summary for Claude
    video_data = []
    for i, v in enumerate(videos, 1):
        video_data.append(f"{i}. \"{v.title}\" by {v.channel} - {v.views:,} views, {v.duration}")

    video_summary = "\n".join(video_data)

    prompt = f"""Analyze these top-performing YouTube videos about engagement rings from the past 30 days.
Provide specific, actionable insights for Goodstone (a luxury custom engagement ring jeweler) to create competitive content.

TRENDING VIDEOS:
{video_summary}

Respond with insights in this EXACT format (use these exact headers and → bullets):

DATA INSIGHTS:
→ [1-2 observations about view counts, what's getting traction]
→ [Pattern in video lengths that are performing well]

CONTENT TRENDS:
→ [What topics/angles are trending based on these titles]
→ [What content gaps exist that Goodstone could fill]
→ [Any notable channels dominating and why]

STRATEGIC RECOMMENDATIONS:
→ [High-level positioning advice based on what's working]
→ [Target audience insight based on trending content]
→ [Content series or format recommendation]

TACTICAL TIPS:
→ [Specific title formula based on top performers]
→ [Optimal video length based on the data]
→ [Hook or thumbnail strategy based on trends]
→ [CTA recommendation]

Keep each bullet to 1-2 sentences. Be specific to what you see in the data, not generic advice."""

    try:
        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}]
        )

        # Parse the response into our format
        ai_text = response.content[0].text
        return _parse_ai_response(ai_text)

    except Exception as e:
        print(f"AI analysis failed: {e}")
        return []


def _parse_ai_response(text: str) -> list[str]:
    """Parse Claude's response into our insights format."""
    insights = []
    lines = text.strip().split("\n")

    for line in lines:
        line = line.strip()
        if not line:
            insights.append("")  # Spacer
        elif line.endswith(":") and line.isupper():
            # Section header
            insights.append(line)
        elif line.startswith("→") or line.startswith("-"):
            # Bullet point - normalize to →
            if line.startswith("-"):
                line = "→" + line[1:]
            insights.append(line)

    return insights


def _generate_basic_insights(videos: list[VideoResult]) -> list[str]:
    """Fallback basic insights when AI is unavailable."""
    insights = []

    # Analyze common title patterns
    title_words = []
    for v in videos:
        title_words.extend(v.title.lower().split())

    common_themes = []
    theme_keywords = {
        "tips": ["tips", "guide", "how"],
        "shopping": ["shopping", "buy", "buying", "purchase"],
        "custom": ["custom", "bespoke", "personalized"],
        "engagement": ["engagement", "proposal", "wedding"],
        "ring": ["ring", "rings"],
    }

    for theme, keywords in theme_keywords.items():
        if any(kw in title_words for kw in keywords):
            common_themes.append(theme)

    if common_themes:
        insights.append(f"Common themes: {', '.join(common_themes)}")

    # Duration analysis
    durations_sec = []
    for v in videos:
        try:
            parts = v.duration.split(":")
            if len(parts) == 2:
                durations_sec.append(int(parts[0]) * 60 + int(parts[1]))
            elif len(parts) == 3:
                durations_sec.append(int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2]))
        except ValueError:
            continue

    if durations_sec:
        avg_duration = sum(durations_sec) / len(durations_sec)
        mins = int(avg_duration // 60)
        insights.append(f"Average video duration: ~{mins} minutes")

    insights.append("")
    insights.append("RECOMMENDATIONS:")
    insights.append("→ Set ANTHROPIC_API_KEY environment variable for AI-powered insights")
    insights.append("→ AI analysis will provide specific recommendations based on trending content")

    return insights


def _generate_suggestions(videos: list[VideoResult]) -> list[dict]:
    """Generate AI-powered video content suggestions for Goodstone."""
    ai_suggestions = _get_ai_suggestions(videos)
    if ai_suggestions:
        return ai_suggestions

    # Fallback static suggestions
    return [
        {
            "title": "The Complete Guide to Custom Engagement Rings",
            "description": "Walk viewers through Goodstone's bespoke design process from consultation to finished piece. Show real examples and explain pricing transparency.",
            "why": "Educational content builds trust and positions Goodstone as an expert authority.",
        },
        {
            "title": "5 Mistakes to Avoid When Buying an Engagement Ring",
            "description": "Address common concerns: overpaying, wrong sizing, poor quality stones. Subtly highlight how Goodstone solves each problem.",
            "why": "Problem-solution content attracts viewers actively researching purchases.",
        },
        {
            "title": "Behind the Scenes: How a Custom Ring is Made",
            "description": "Document the creation of a real customer's ring from design sketches through final polish. Show craftsmanship and attention to detail.",
            "why": "Process videos humanize the brand and showcase quality that justifies pricing.",
        },
    ]


def _get_ai_suggestions(videos: list[VideoResult]) -> list[dict]:
    """Use Claude to generate video suggestions based on trending content."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key or not videos:
        return []

    # Build video summary for Claude
    video_data = []
    for i, v in enumerate(videos, 1):
        video_data.append(f"{i}. \"{v.title}\" by {v.channel} - {v.views:,} views, {v.duration}")

    video_summary = "\n".join(video_data)

    prompt = f"""Based on these trending YouTube videos about engagement rings, suggest 3 specific video ideas for Goodstone (a luxury custom engagement ring jeweler).

TRENDING VIDEOS:
{video_summary}

For each suggestion, provide:
1. A compelling title (model it after what's working in the trending videos)
2. A 2-sentence description of what the video would cover
3. Why this would work (connect it to the trends you're seeing)

Respond in this EXACT JSON format (no markdown, just raw JSON):
[
  {{
    "title": "Video Title Here",
    "description": "Description of the video content and approach.",
    "why": "Why this will perform well based on current trends."
  }},
  {{
    "title": "Second Video Title",
    "description": "Description here.",
    "why": "Reasoning here."
  }},
  {{
    "title": "Third Video Title",
    "description": "Description here.",
    "why": "Reasoning here."
  }}
]

Make the titles specific and clickable. Reference actual trends from the data. Position Goodstone's unique value: custom/bespoke, luxury craftsmanship, transparent pricing."""

    try:
        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}]
        )

        # Parse the JSON response
        ai_text = response.content[0].text.strip()
        # Handle potential markdown code blocks
        if ai_text.startswith("```"):
            ai_text = ai_text.split("```")[1]
            if ai_text.startswith("json"):
                ai_text = ai_text[4:]
        ai_text = ai_text.strip()

        suggestions = json.loads(ai_text)
        return suggestions

    except Exception as e:
        print(f"AI suggestions failed: {e}")
        return []

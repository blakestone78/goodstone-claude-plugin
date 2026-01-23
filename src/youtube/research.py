"""YouTube research logic using yt-dlp."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional


def _find_ytdlp() -> str:
    """Find yt-dlp executable path."""
    # Check if yt-dlp is in PATH
    ytdlp = shutil.which("yt-dlp")
    if ytdlp:
        return ytdlp

    # Check common locations for user-installed packages
    user_bin = Path.home() / "Library" / "Python" / f"{sys.version_info.major}.{sys.version_info.minor}" / "bin" / "yt-dlp"
    if user_bin.exists():
        return str(user_bin)

    # Fallback to just yt-dlp and hope it works
    return "yt-dlp"


@dataclass
class VideoResult:
    """Represents a YouTube video search result."""
    title: str
    channel: str
    views: int
    duration: str
    url: str
    upload_date: str


def run_youtube_search(query: str, max_results: int = 20) -> list[VideoResult]:
    """
    Execute yt-dlp search and return video results.

    Args:
        query: Search query string
        max_results: Maximum number of results to return

    Returns:
        List of VideoResult objects
    """
    ytdlp_path = _find_ytdlp()

    # Calculate date 30 days ago for filtering
    date_cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y%m%d")

    cmd = [
        ytdlp_path,
        f"ytsearch{max_results}:{query}",
        "--dump-json",
        "--skip-download",
        "--no-warnings",
        "--quiet",
        "--dateafter", date_cutoff,
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
        )

        videos = []
        for line in result.stdout.strip().split("\n"):
            if not line:
                continue
            try:
                data = json.loads(line)
                videos.append(VideoResult(
                    title=data.get("title", "Unknown"),
                    channel=data.get("channel", data.get("uploader", "Unknown")),
                    views=data.get("view_count", 0) or 0,
                    duration=_format_duration(data.get("duration", 0)),
                    url=f"https://www.youtube.com/watch?v={data.get('id', '')}",
                    upload_date=_format_date(data.get("upload_date", "")),
                ))
            except json.JSONDecodeError:
                continue

        return videos

    except subprocess.TimeoutExpired:
        return []
    except Exception:
        return []


def _format_duration(seconds: Optional[int]) -> str:
    """Format duration in seconds to MM:SS or HH:MM:SS."""
    if not seconds:
        return "N/A"

    hours, remainder = divmod(int(seconds), 3600)
    minutes, secs = divmod(remainder, 60)

    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def _format_date(date_str: str) -> str:
    """Format YYYYMMDD to readable date."""
    if not date_str or len(date_str) != 8:
        return "Unknown"

    try:
        return f"{date_str[4:6]}/{date_str[6:8]}/{date_str[:4]}"
    except Exception:
        return date_str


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

    # Run searches in parallel (10 results each for speed)
    with ThreadPoolExecutor(max_workers=len(queries)) as executor:
        futures = {executor.submit(run_youtube_search, query, 10): query for query in queries}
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
    """Generate insights from top performing videos."""
    if not videos:
        return ["No videos found to analyze."]

    insights = []

    # Analyze view counts
    avg_views = sum(v.views for v in videos) / len(videos) if videos else 0
    top_views = videos[0].views if videos else 0
    insights.append(f"Top video has {top_views:,} views. Average views in top 10: {avg_views:,.0f}")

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
        insights.append(f"Average video duration: ~{mins} minutes. Consider 8-15 minute videos for engagement.")

    # Strategic & Tactical Recommendations
    insights.append("")  # Spacer
    insights.append("STRATEGIC RECOMMENDATIONS:")
    insights.append("→ Position Goodstone as the trusted expert—educational content builds credibility before the sale")
    insights.append("→ Target the research phase: viewers searching 'engagement ring tips' are 2-4 weeks from purchase")
    insights.append("→ Create a content series (3-5 videos) to keep viewers in your ecosystem longer")

    insights.append("")  # Spacer
    insights.append("TACTICAL TIPS:")
    insights.append("→ Hook viewers in first 5 seconds with a bold statement or question")
    insights.append("→ Use numbered lists in titles ('5 Mistakes...', '10 Things...') for higher CTR")
    insights.append("→ Include a clear CTA: 'Book a free consultation' or 'DM us your ring idea'")
    insights.append("→ Post consistently (1-2x/week) to build algorithmic momentum")
    insights.append("→ Reply to every comment in the first hour to boost engagement signals")

    return insights


def _generate_suggestions(videos: list[VideoResult]) -> list[dict]:
    """Generate video content suggestions for Goodstone."""
    suggestions = [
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

    return suggestions

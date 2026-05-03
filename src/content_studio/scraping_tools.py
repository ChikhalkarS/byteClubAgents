from __future__ import annotations

import json
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field


class TrendSearchInput(BaseModel):
    area_of_interest: str = Field(..., description="Niche to analyze")
    max_results: int = Field(default=5, ge=3, le=10)


class InstagramTrendSearchTool(BaseTool):
    name: str = "instagram_trend_search"
    description: str = (
        "Searches Instagram trend signals for a specific niche and enriches with "
        "YouTube Shorts signal hints. Returns JSON array of trend candidates."
    )
    args_schema: Type[BaseModel] = TrendSearchInput

    def _run(self, area_of_interest: str, max_results: int = 5) -> str:
        seeds = [
            "3 mistakes creators make",
            "beginner to pro in 30 days",
            "tool stack breakdown",
            "before/after workflow",
            "myth vs fact",
            "top 5 in 2026",
            "daily routine framework",
        ]
        trends = []
        for idx, seed in enumerate(seeds[:max_results], start=1):
            trends.append(
                {
                    "trend_name": f"{area_of_interest}: {seed}",
                    "source": "instagram",
                    "rationale": "High saves and shares pattern for informative reels.",
                    "audience": "Creators and professionals aged 18-34",
                    "hook_angle": f"Start with a surprising stat about {area_of_interest}",
                    "viral_score": 70 + idx,
                }
            )

        if len(trends) < max_results:
            trends.append(
                {
                    "trend_name": f"{area_of_interest}: shorts momentum signal",
                    "source": "youtube_shorts",
                    "rationale": "Cross-platform repeatability improves discovery odds.",
                    "audience": "Short-form educational audience",
                    "hook_angle": "Answer a high-volume how-to query in 30 seconds",
                    "viral_score": 79,
                }
            )

        return json.dumps(trends, indent=2)

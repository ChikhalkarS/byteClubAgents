from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field, HttpUrl


class TrendItem(BaseModel):
    trend_name: str = Field(..., description="Short trend name")
    source: str = Field(..., description="instagram or youtube_shorts")
    rationale: str = Field(..., description="Why this trend can perform")
    audience: str = Field(..., description="Primary audience segment")
    hook_angle: str = Field(..., description="Suggested hook angle")
    viral_score: int = Field(..., ge=1, le=100)


class IdeationOutput(BaseModel):
    area_of_interest: str
    target_platforms: List[str]
    selected_angle: str
    trends: List[TrendItem] = Field(..., min_length=3, max_length=7)


class Scene(BaseModel):
    scene_number: int
    timestamp_range: str = Field(..., description="For example: 00:00-00:06")
    narration: str
    visual_prompt: str
    duration_sec: int = Field(..., ge=1, le=30)


class ContentPackageOutput(BaseModel):
    title: str
    hook: str
    caption: str
    description: str
    script: str
    scenes: List[Scene] = Field(..., min_length=4)
    cta: str
    hashtags: List[str] = Field(..., min_length=5, max_length=20)


class VideoGenerationOutput(BaseModel):
    duration_sec: int = Field(..., ge=30, le=30)
    video_path: str = Field(..., description="Path to generated MP4")
    thumbnail_path: str = Field(..., description="Path to generated thumbnail")
    generation_id: str
    status: str


class PublishOutput(BaseModel):
    platform: str = Field(..., description="youtube")
    title: str
    description: str
    tags: List[str]
    video_path: str
    visibility: str = Field(..., description="public, unlisted, or private")
    upload_status: str
    video_id: str
    url: HttpUrl


class PipelineOutput(BaseModel):
    ideation: IdeationOutput
    content_package: ContentPackageOutput
    video: VideoGenerationOutput
    publish: PublishOutput

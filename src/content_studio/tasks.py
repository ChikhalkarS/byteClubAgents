from __future__ import annotations

import json

from crewai import Task

from .schemas import (
    ContentPackageOutput,
    IdeationOutput,
    PublishOutput,
    VideoGenerationOutput,
)


def _schema_block(schema_obj: dict) -> str:
    return json.dumps(schema_obj, indent=2)


def make_ideation_task(agent, area_of_interest: str, target_platforms: list[str]) -> Task:
    schema = _schema_block(IdeationOutput.model_json_schema())
    return Task(
        agent=agent,
        description=(
            f"Use the instagram_trend_search tool with area_of_interest='{area_of_interest}' to gather trend signals. "
            f"Optimize recommendations for these target platforms: {target_platforms}. "
            "Synthesize the strongest angles and choose one selected angle for short-form informative content. "
            "Return ONLY JSON using the schema below. No markdown, no prose.\n"
            f"Schema:\n{schema}"
        ),
        expected_output="Strict JSON matching the IdeationOutput schema.",
    )


def make_content_task(agent, ideation_json: str) -> Task:
    schema = _schema_block(ContentPackageOutput.model_json_schema())
    return Task(
        agent=agent,
        description=(
            "Create an Instagram-worthy content package from this ideation JSON. "
            "Write a high-retention hook, strong caption, informative description, hashtags, and a complete scene plan. "
            "Total story duration must be designed for 30 seconds.\n"
            f"Ideation JSON:\n{ideation_json}\n\n"
            "Return ONLY JSON using the schema below. No markdown, no prose.\n"
            f"Schema:\n{schema}"
        ),
        expected_output="Strict JSON matching the ContentPackageOutput schema.",
    )


def make_video_task(
    agent,
    content_json: str,
    output_dir: str,
) -> Task:
    schema = _schema_block(VideoGenerationOutput.model_json_schema())
    return Task(
        agent=agent,
        description=(
            "Read this content JSON and generate a 30-second informative video artifact. "
            "Call video_generate_30s exactly once using the content title/script and style notes derived from scenes. "
            f"Set output_dir='{output_dir}'.\n"
            f"Content JSON:\n{content_json}\n\n"
            "Return ONLY JSON using the schema below. No markdown, no prose.\n"
            f"Schema:\n{schema}"
        ),
        expected_output="Strict JSON matching the VideoGenerationOutput schema.",
    )


def make_publish_task(
    agent,
    content_json: str,
    video_json: str,
    visibility: str,
) -> Task:
    schema = _schema_block(PublishOutput.model_json_schema())
    return Task(
        agent=agent,
        description=(
            "Automatically publish the generated video to YouTube. "
            "Call youtube_publish exactly once with title/description/tags/video_path and requested visibility.\n"
            f"Visibility: {visibility}\n"
            f"Content JSON:\n{content_json}\n\n"
            f"Video JSON:\n{video_json}\n\n"
            "Return ONLY JSON using the schema below. No markdown, no prose.\n"
            f"Schema:\n{schema}"
        ),
        expected_output="Strict JSON matching the PublishOutput schema.",
    )

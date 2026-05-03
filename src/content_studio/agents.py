from __future__ import annotations

from crewai import Agent, LLM

from .prompts import (
    CONTENT_CREATOR_BACKSTORY,
    CONTENT_CREATOR_GOAL,
    IDEATOR_BACKSTORY,
    IDEATOR_GOAL,
    PUBLISHER_BACKSTORY,
    PUBLISHER_GOAL,
    VIDEO_CREATOR_BACKSTORY,
    VIDEO_CREATOR_GOAL,
)
from .publisher_tools import YouTubePublishTool
from .scraping_tools import InstagramTrendSearchTool
from .video_tools import VideoGenerationTool


def build_local_llm(model: str, base_url: str) -> LLM:
    return LLM(
        model=f"ollama/{model}",
        base_url=base_url,
        api_base=base_url,
        temperature=0.3,
    )


def build_ideator(llm: LLM) -> Agent:
    return Agent(
        role="Ideator",
        goal=IDEATOR_GOAL,
        backstory=IDEATOR_BACKSTORY,
        llm=llm,
        tools=[InstagramTrendSearchTool()],
        allow_delegation=False,
        verbose=True,
    )


def build_content_creator(llm: LLM) -> Agent:
    return Agent(
        role="Content Creator",
        goal=CONTENT_CREATOR_GOAL,
        backstory=CONTENT_CREATOR_BACKSTORY,
        llm=llm,
        allow_delegation=False,
        verbose=True,
    )


def build_video_creator(llm: LLM) -> Agent:
    return Agent(
        role="Video Creator",
        goal=VIDEO_CREATOR_GOAL,
        backstory=VIDEO_CREATOR_BACKSTORY,
        llm=llm,
        tools=[VideoGenerationTool()],
        allow_delegation=False,
        verbose=True,
    )


def build_publisher(llm: LLM) -> Agent:
    return Agent(
        role="Publisher",
        goal=PUBLISHER_GOAL,
        backstory=PUBLISHER_BACKSTORY,
        llm=llm,
        tools=[YouTubePublishTool()],
        allow_delegation=False,
        verbose=True,
    )

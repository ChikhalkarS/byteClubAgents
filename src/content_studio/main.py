from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from crewai import Crew, Process

from .agents import (
    build_content_creator,
    build_ideator,
    build_local_llm,
    build_publisher,
    build_video_creator,
)
from .parsing import StructuredOutputError, parse_structured_output
from .schemas import ContentPackageOutput, IdeationOutput, PipelineOutput, PublishOutput, VideoGenerationOutput
from .tasks import make_content_task, make_ideation_task, make_publish_task, make_video_task

DEFAULT_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.6-coder")
DEFAULT_OUTPUT_DIR = os.getenv("OUTPUT_DIR", "./output")
DEFAULT_YOUTUBE_VISIBILITY = os.getenv("YOUTUBE_VISIBILITY", "unlisted")


def _extract_task_raw(outputs: Any, index: int) -> str:
    tasks_output = getattr(outputs, "tasks_output", None)
    if tasks_output and len(tasks_output) > index:
        task_item = tasks_output[index]
        raw = getattr(task_item, "raw", None)
        return raw if isinstance(raw, str) else str(task_item)
    return str(outputs)


def _save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(data, "model_dump_json"):
        path.write_text(data.model_dump_json(indent=2), encoding="utf-8")
        return
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


def _extract_json_candidate(text: str) -> str:
    text = text.strip()
    if text.startswith("{") and text.endswith("}"):
        return text
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


def _repair_content_package_output(raw_text: str) -> str | None:
    try:
        candidate = _extract_json_candidate(raw_text)
        payload = json.loads(candidate)
    except Exception:
        return None

    scenes = payload.get("scenes")
    if not isinstance(scenes, list):
        return None

    repaired = False
    for scene in scenes:
        if not isinstance(scene, dict):
            continue
        duration = scene.get("duration_sec")
        if isinstance(duration, int) and duration > 30:
            scene["duration_sec"] = 30
            repaired = True

    if not repaired:
        return None
    return json.dumps(payload)


def run_pipeline(
    area_of_interest: str,
    target_platforms: list[str],
    model: str = DEFAULT_MODEL,
    base_url: str = DEFAULT_BASE_URL,
    output_dir: str = DEFAULT_OUTPUT_DIR,
    visibility: str = DEFAULT_YOUTUBE_VISIBILITY,
) -> None:
    llm = build_local_llm(model=model, base_url=base_url)

    ideator = build_ideator(llm)
    content_creator = build_content_creator(llm)
    video_creator = build_video_creator(llm)
    publisher = build_publisher(llm)

    ideation_task = make_ideation_task(
        agent=ideator,
        area_of_interest=area_of_interest,
        target_platforms=target_platforms,
    )
    ideation_crew = Crew(
        agents=[ideator],
        tasks=[ideation_task],
        process=Process.sequential,
        verbose=True,
    )

    print("\n=== Stage 1: Ideation ===")
    ideation_outputs = ideation_crew.kickoff()
    ideation_raw = _extract_task_raw(ideation_outputs, 0)
    ideation = parse_structured_output(IdeationOutput, ideation_raw)

    content_task = make_content_task(
        agent=content_creator,
        ideation_json=ideation.model_dump_json(indent=2),
    )
    content_crew = Crew(
        agents=[content_creator],
        tasks=[content_task],
        process=Process.sequential,
        verbose=True,
    )

    print("\n=== Stage 2: Content Creation ===")
    content_outputs = content_crew.kickoff()
    content_raw = _extract_task_raw(content_outputs, 0)
    try:
        content = parse_structured_output(ContentPackageOutput, content_raw)
    except StructuredOutputError:
        repaired_content = _repair_content_package_output(content_raw)
        if not repaired_content:
            raise
        print("Applied automatic content JSON repair for scene duration constraints.")
        content = parse_structured_output(ContentPackageOutput, repaired_content)

    video_task = make_video_task(
        agent=video_creator,
        content_json=content.model_dump_json(indent=2),
        output_dir=output_dir,
    )
    video_crew = Crew(
        agents=[video_creator],
        tasks=[video_task],
        process=Process.sequential,
        verbose=True,
    )

    print("\n=== Stage 3: Video Creation ===")
    video_outputs = video_crew.kickoff()
    video_raw = _extract_task_raw(video_outputs, 0)
    video = parse_structured_output(VideoGenerationOutput, video_raw)

    publish_task = make_publish_task(
        agent=publisher,
        content_json=content.model_dump_json(indent=2),
        video_json=video.model_dump_json(indent=2),
        visibility=visibility,
    )
    publish_crew = Crew(
        agents=[publisher],
        tasks=[publish_task],
        process=Process.sequential,
        verbose=True,
    )

    print("\n=== Stage 4: YouTube Publish ===")
    publish_outputs = publish_crew.kickoff()
    publish_raw = _extract_task_raw(publish_outputs, 0)
    publish = parse_structured_output(PublishOutput, publish_raw)

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = Path("runs") / run_id
    _save_json(run_dir / "ideation.json", ideation.model_dump())
    _save_json(run_dir / "content_package.json", content.model_dump())
    _save_json(run_dir / "video.json", video.model_dump())
    _save_json(run_dir / "publish.json", publish.model_dump())

    pipeline = PipelineOutput(
        ideation=ideation,
        content_package=content,
        video=video,
        publish=publish,
    )
    _save_json(run_dir / "pipeline.json", pipeline.model_dump())

    print(f"Run completed. Artifacts saved to: {run_dir}")


def run_pipeline_mock(
    area_of_interest: str,
    target_platforms: list[str],
    output_dir: str = DEFAULT_OUTPUT_DIR,
    visibility: str = DEFAULT_YOUTUBE_VISIBILITY,
) -> None:
    ideation = IdeationOutput(
        area_of_interest=area_of_interest,
        target_platforms=target_platforms,
        selected_angle=f"{area_of_interest}: practical daily workflow wins",
        trends=[
            {
                "trend_name": f"{area_of_interest}: 3 mistakes creators repeat",
                "source": "instagram",
                "rationale": "Short educational formats with mistakes framing perform well.",
                "audience": "Creators and founders",
                "hook_angle": "Start with the most expensive mistake first",
                "viral_score": 82,
            },
            {
                "trend_name": f"{area_of_interest}: before/after stack",
                "source": "youtube_shorts",
                "rationale": "Before-after contrast increases watch completion.",
                "audience": "Productivity-focused creators",
                "hook_angle": "Show old vs new workflow in first 2 seconds",
                "viral_score": 79,
            },
            {
                "trend_name": f"{area_of_interest}: top tools this week",
                "source": "instagram",
                "rationale": "Weekly tool lists are highly saveable.",
                "audience": "Early adopters",
                "hook_angle": "Rank tools by time saved per day",
                "viral_score": 76,
            },
        ],
    )

    content = ContentPackageOutput(
        title=f"{area_of_interest}: 30-Second Creator Upgrade",
        hook="Stop wasting hours. Fix your workflow in 30 seconds.",
        caption="Three quick changes to make your creator workflow faster today.",
        description="A compact breakdown of practical workflow upgrades with clear steps.",
        script=(
            "Hook with the biggest workflow mistake, reveal a better stack, and end with a "
            "simple challenge for viewers to apply today."
        ),
        scenes=[
            {
                "scene_number": 1,
                "timestamp_range": "00:00-00:06",
                "narration": "Most creators lose hours on avoidable setup mistakes.",
                "visual_prompt": "Fast montage of cluttered editing timeline",
                "duration_sec": 6,
            },
            {
                "scene_number": 2,
                "timestamp_range": "00:06-00:14",
                "narration": "Use one capture tool, one script template, and one publish checklist.",
                "visual_prompt": "Clean split-screen of three tools",
                "duration_sec": 8,
            },
            {
                "scene_number": 3,
                "timestamp_range": "00:14-00:22",
                "narration": "Batch your hooks first, then generate variants with AI.",
                "visual_prompt": "Storyboard cards turning into short clips",
                "duration_sec": 8,
            },
            {
                "scene_number": 4,
                "timestamp_range": "00:22-00:30",
                "narration": "Try this workflow today and track how much time you save.",
                "visual_prompt": "Timer and success metrics overlay",
                "duration_sec": 8,
            },
        ],
        cta="Comment your biggest bottleneck and I will map a better stack.",
        hashtags=[
            "#AIProductivity",
            "#CreatorWorkflow",
            "#YouTubeShorts",
            "#InstagramReels",
            "#Automation",
        ],
    )

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    video_path = out_dir / f"mock-video-{run_id}.mp4"
    thumbnail_path = out_dir / f"mock-video-{run_id}.jpg"
    video_path.write_bytes(b"mock-video")
    thumbnail_path.write_bytes(b"mock-thumb")

    video = VideoGenerationOutput(
        duration_sec=30,
        video_path=str(video_path),
        thumbnail_path=str(thumbnail_path),
        generation_id=f"mock-gen-{run_id}",
        status="success",
    )

    digest = hashlib.sha1(f"{content.title}|{video.video_path}".encode("utf-8")).hexdigest()[:12]
    publish = PublishOutput(
        platform="youtube",
        title=content.title,
        description=content.description,
        tags=content.hashtags,
        video_path=video.video_path,
        visibility=visibility,
        upload_status="success",
        video_id=digest,
        url=f"https://youtube.com/watch?v={digest}",
    )

    run_dir = Path("runs") / run_id
    _save_json(run_dir / "ideation.json", ideation.model_dump())
    _save_json(run_dir / "content_package.json", content.model_dump())
    _save_json(run_dir / "video.json", video.model_dump())
    _save_json(run_dir / "publish.json", publish.model_dump())
    pipeline = PipelineOutput(
        ideation=ideation,
        content_package=content,
        video=video,
        publish=publish,
    )
    _save_json(run_dir / "pipeline.json", pipeline.model_dump())
    print(f"Mock run completed. Artifacts saved to: {run_dir}")


def run_pipeline_demo(
    area_of_interest: str,
    target_platforms: list[str],
    output_dir: str = DEFAULT_OUTPUT_DIR,
) -> None:
    ideation = IdeationOutput(
        area_of_interest=area_of_interest,
        target_platforms=target_platforms,
        selected_angle=f"{area_of_interest}: practical daily workflow wins",
        trends=[
            {
                "trend_name": f"{area_of_interest}: 3 mistakes creators repeat",
                "source": "instagram",
                "rationale": "Short educational formats with mistakes framing perform well.",
                "audience": "Creators and founders",
                "hook_angle": "Start with the most expensive mistake first",
                "viral_score": 82,
            },
            {
                "trend_name": f"{area_of_interest}: before/after stack",
                "source": "youtube_shorts",
                "rationale": "Before-after contrast increases watch completion.",
                "audience": "Productivity-focused creators",
                "hook_angle": "Show old vs new workflow in first 2 seconds",
                "viral_score": 79,
            },
            {
                "trend_name": f"{area_of_interest}: top tools this week",
                "source": "instagram",
                "rationale": "Weekly tool lists are highly saveable.",
                "audience": "Early adopters",
                "hook_angle": "Rank tools by time saved per day",
                "viral_score": 76,
            },
        ],
    )

    content = ContentPackageOutput(
        title=f"{area_of_interest}: 30-Second Creator Upgrade",
        hook="Stop wasting hours. Fix your workflow in 30 seconds.",
        caption="Three quick changes to make your creator workflow faster today.",
        description="A compact breakdown of practical workflow upgrades with clear steps.",
        script=(
            "Hook with the biggest workflow mistake, reveal a better stack, and end with a "
            "simple challenge for viewers to apply today."
        ),
        scenes=[
            {
                "scene_number": 1,
                "timestamp_range": "00:00-00:06",
                "narration": "Most creators lose hours on avoidable setup mistakes.",
                "visual_prompt": "Fast montage of cluttered editing timeline",
                "duration_sec": 6,
            },
            {
                "scene_number": 2,
                "timestamp_range": "00:06-00:14",
                "narration": "Use one capture tool, one script template, and one publish checklist.",
                "visual_prompt": "Clean split-screen of three tools",
                "duration_sec": 8,
            },
            {
                "scene_number": 3,
                "timestamp_range": "00:14-00:22",
                "narration": "Batch your hooks first, then generate variants with AI.",
                "visual_prompt": "Storyboard cards turning into short clips",
                "duration_sec": 8,
            },
            {
                "scene_number": 4,
                "timestamp_range": "00:22-00:30",
                "narration": "Try this workflow today and track how much time you save.",
                "visual_prompt": "Timer and success metrics overlay",
                "duration_sec": 8,
            },
        ],
        cta="Comment your biggest bottleneck and I will map a better stack.",
        hashtags=[
            "#AIProductivity",
            "#CreatorWorkflow",
            "#YouTubeShorts",
            "#InstagramReels",
            "#Automation",
        ],
    )

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    video_path = out_dir / f"demo-video-{run_id}.mp4"
    thumbnail_path = out_dir / f"demo-video-{run_id}.jpg"
    video_path.write_bytes(b"demo-video")
    thumbnail_path.write_bytes(b"demo-thumb")

    video = VideoGenerationOutput(
        duration_sec=30,
        video_path=str(video_path),
        thumbnail_path=str(thumbnail_path),
        generation_id=f"demo-gen-{run_id}",
        status="success",
    )

    run_dir = Path("runs") / run_id
    _save_json(run_dir / "ideation.json", ideation.model_dump())
    _save_json(run_dir / "content_package.json", content.model_dump())
    _save_json(run_dir / "video.json", video.model_dump())
    _save_json(run_dir / "demo.json", {"mode": "demo", "publish": False})

    print(f"Demo run completed. No publish step was executed. Artifacts saved to: {run_dir}")


def _parse_platforms(value: str) -> list[str]:
    return [p.strip().lower() for p in value.split(",") if p.strip()]


def _load_input_file(path: str) -> tuple[str, list[str], str, str]:
    content = json.loads(Path(path).read_text(encoding="utf-8"))
    area_of_interest = content["area_of_interest"]
    target_platforms = content.get("target_platforms", ["youtube", "instagram"])
    output_dir = content.get("output_dir", DEFAULT_OUTPUT_DIR)
    visibility = content.get("visibility", DEFAULT_YOUTUBE_VISIBILITY)
    return area_of_interest, target_platforms, output_dir, visibility


def main() -> None:
    parser = argparse.ArgumentParser(description="Automated Content Studio with CrewAI")
    parser.add_argument("--area-of-interest", type=str, default="")
    parser.add_argument("--target-platforms", type=str, default="youtube,instagram")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL)
    parser.add_argument("--base-url", type=str, default=DEFAULT_BASE_URL)
    parser.add_argument("--output-dir", type=str, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--visibility", type=str, default=DEFAULT_YOUTUBE_VISIBILITY)
    parser.add_argument("--input-file", type=str, default="")
    parser.add_argument("--mock", action="store_true", help="Run deterministic pipeline without live LLM calls")
    parser.add_argument("--demo", action="store_true", help="Generate captions, videos, and thumbnails only; skip publishing")

    args = parser.parse_args()

    if args.input_file:
        area_of_interest, target_platforms, output_dir, visibility = _load_input_file(args.input_file)
    else:
        area_of_interest = args.area_of_interest.strip()
        target_platforms = _parse_platforms(args.target_platforms)
        output_dir = args.output_dir
        visibility = args.visibility

    if not area_of_interest:
        raise ValueError("Provide --area-of-interest or --input-file with an area_of_interest value.")

    if not target_platforms:
        raise ValueError("At least one target platform is required.")

    try:
        if args.demo:
            run_pipeline_demo(
                area_of_interest=area_of_interest,
                target_platforms=target_platforms,
                output_dir=output_dir,
            )
            return
        if args.mock:
            run_pipeline_mock(
                area_of_interest=area_of_interest,
                target_platforms=target_platforms,
                output_dir=output_dir,
                visibility=visibility,
            )
        else:
            run_pipeline(
                area_of_interest=area_of_interest,
                target_platforms=target_platforms,
                model=args.model,
                base_url=args.base_url,
                output_dir=output_dir,
                visibility=visibility,
            )
    except StructuredOutputError as exc:
        raise RuntimeError(f"Structured output validation failed: {exc}") from exc


if __name__ == "__main__":
    main()

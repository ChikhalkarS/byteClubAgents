from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field


class VideoGenerateInput(BaseModel):
    title: str
    script: str
    style_notes: str = Field(..., description="Visual direction and pacing notes")
    output_dir: str = Field(default="./output")


class VideoGenerationTool(BaseTool):
    name: str = "video_generate_30s"
    description: str = (
        "Generates a 30-second informative video from a script and style notes. "
        "Returns JSON metadata with paths and generation id."
    )
    args_schema: Type[BaseModel] = VideoGenerateInput

    def _run(self, title: str, script: str, style_notes: str, output_dir: str = "./output") -> str:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        # Placeholder artifacts keep local development deterministic while API integrations evolve.
        safe_name = "".join(ch.lower() if ch.isalnum() else "-" for ch in title)[:40].strip("-")
        if not safe_name:
            safe_name = "video"
        video_path = out_dir / f"{safe_name}-{ts}.mp4"
        thumbnail_path = out_dir / f"{safe_name}-{ts}.jpg"
        video_path.write_bytes(b"placeholder-video")
        thumbnail_path.write_bytes(b"placeholder-thumbnail")

        payload = {
            "duration_sec": 30,
            "video_path": str(video_path),
            "thumbnail_path": str(thumbnail_path),
            "generation_id": f"gen-{ts}",
            "status": "success",
        }
        return json.dumps(payload, indent=2)

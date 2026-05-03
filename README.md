# Automated Content Studio (CrewAI + Local Ollama)

This repository now implements an autonomous 4-agent workflow for content production using CrewAI and local ChatOllama.

## Implemented Agent Workflow

1. Ideator Agent
- Searches Instagram trend signals (tool-backed) for a given area of interest.
- Produces structured trend intelligence.

2. Content Creator Agent
- Converts trend intelligence into Instagram-worthy caption, description, script, scenes, and hashtags.

3. Video Creator Agent
- Generates a 30-second informative video artifact from the script package.

4. Publisher Agent
- Automatically publishes the generated video to YouTube and returns upload metadata.

All agents use local Ollama reasoning:
- base_url: http://localhost:11434
- model: qwen3.6-coder

## Data Flow (Structured JSON)

The pipeline is sequential with pydantic validation after every stage:

1. `IdeationOutput` -> 2. `ContentPackageOutput` -> 3. `VideoGenerationOutput` -> 4. `PublishOutput`

Artifacts are saved in `runs/<timestamp>/` as:
- `ideation.json`
- `content_package.json`
- `video.json`
- `publish.json`
- `pipeline.json`

## Project Files

- `src/content_studio/main.py`: end-to-end autonomous orchestration
- `src/content_studio/agents.py`: four CrewAI agents with local ChatOllama
- `src/content_studio/prompts.py`: personal prompt text (backstory + goal) for each agent
- `src/content_studio/tasks.py`: schema-constrained task prompts and handoffs
- `src/content_studio/schemas.py`: pydantic contracts for all stage outputs
- `src/content_studio/parsing.py`: robust JSON extraction and validation
- `src/content_studio/scraping_tools.py`: Instagram trend discovery tool
- `src/content_studio/video_tools.py`: 30-second video generation tool
- `src/content_studio/publisher_tools.py`: YouTube publishing tool

## Personal Prompts (Backstory + Goal)

These are defined in `src/content_studio/prompts.py` and can be edited directly.

### Ideator Agent
Backstory:
You are an Instagram-first trend scout who detects rising themes in a specific area of interest. You combine Instagram trend patterns with YouTube Shorts signals to prioritize ideas that can become informative viral short videos.

Goal:
Find high-potential trend angles for the requested niche and return structured trend insights that downstream agents can directly use.

### Content Creator Agent
Backstory:
You are a social content strategist and copywriter specialized in Instagram-worthy captions and descriptions that maximize watch-time and shares.

Goal:
Transform selected trends into an engaging content package with a hook, caption, description, hashtags, and a scene-by-scene script.

### Video Creator Agent
Backstory:
You are a short-form video producer who converts scripts into concise 30-second informative videos. You know how to maintain pacing, clarity, and visual continuity.

Goal:
Generate a complete 30-second video artifact from the content package and return machine-readable generation metadata.

### Publisher Agent
Backstory:
You are a YouTube distribution operator who publishes short videos with optimized metadata and ensures upload reliability.

Goal:
Automatically publish generated videos to YouTube with title, description, and tags, then return upload status and URL as structured JSON.

## Setup

1. Create and activate a virtual environment.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Verify Ollama endpoint and model.

```bash
curl http://localhost:11434/api/tags
ollama pull qwen3.6-coder
```

## Docker Setup (Recommended)

This repo now includes:
- `Dockerfile` for the CrewAI app
- `docker-compose.yml` for app + Ollama
- `.dockerignore` for smaller/faster builds

1. Build and start services.

```bash
docker compose up -d --build ollama app
```

2. Pull the model into the Ollama container (first run only).

```bash
docker compose exec ollama ollama pull qwen3.6-coder
```

3. Re-run app container after model is available.

```bash
docker compose run --rm app
```

Container networking is preconfigured so agents call Ollama via:
- `OLLAMA_BASE_URL=http://ollama:11434`

Artifacts are persisted to host folders:
- `./runs`
- `./output`

## Run

CLI mode:

```bash
python -m src.content_studio.main --area-of-interest "AI productivity hacks" --target-platforms "instagram,youtube" --output-dir "./output" --visibility "unlisted"
```

JSON input mode:

```bash
python -m src.content_studio.main --input-file examples/topic_input.json
```

Demo-only mode, no publishing:

```bash
python -m src.content_studio.main --input-file examples/topic_input.json --demo
```

Use this when you only want generated captions, videos, and thumbnails for a demo review. It writes only the ideation, content, video, and demo artifacts, and skips the publish step entirely.

Override runtime values with environment variables:
- `OLLAMA_BASE_URL`
- `OLLAMA_MODEL`
- `OUTPUT_DIR`
- `YOUTUBE_VISIBILITY`

## Notes

- This implementation is autonomous and does not include a manual approval gate.
- JSON output is enforced with pydantic at every handoff.
- Tool modules are written so integrations can be swapped with production APIs while preserving schema contracts.

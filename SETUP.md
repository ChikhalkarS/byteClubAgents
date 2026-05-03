# How to Run the Agentic Content Studio

## Prerequisites

- Docker and Docker Compose installed
- ~10GB free disk space (for Ollama models)
- Internet connection (for initial model downloads)

## Quick Start (3 steps)

### Step 1: Configure Your Content Topic

Edit `examples/topic_input.json` with your area of interest:

```json
{
  "area_of_interest": "Your topic here (e.g., AI Productivity, Web Design, etc.)",
  "target_platforms": ["youtube", "instagram"],
  "output_dir": "./output",
  "visibility": "unlisted"
}
```

**Options:**
- `area_of_interest` — The niche/topic the pipeline will research and create content about
- `target_platforms` — Where to publish (`youtube`, `instagram`, or both)
- `visibility` — YouTube visibility: `public`, `unlisted`, or `private`

### Step 2: Start the Pipeline

```bash
docker-compose up
```

**First run will:**
- Download the Ollama image (~1GB)
- Download the qwen3.6-coder model (~6GB) — this takes 5-10 minutes
- Initialize the Ollama service and wait for it to be ready

**Subsequent runs will:**
- Start immediately since models are cached

### Step 3: Monitor Progress

Watch the Docker output. The pipeline runs in 4 stages:

1. **Stage 1: Ideation** — Researches trends in your topic (1-2 min)
2. **Stage 2: Content Creation** — Writes script and storyboard (1-2 min)
3. **Stage 3: Video Creation** — Generates video clips and audio (2-3 min)
4. **Stage 4: YouTube Publish** — Uploads video (1 min)

### Step 4: Access Results

Outputs are saved in two places:

- **Local directories** (visible on your machine):
  - `./runs/{timestamp}/` — JSON artifacts from each stage
  - `./output/` — Generated video files
  
- **Inside container**:
  - `/app/runs/`
  - `/app/output/`

Example output structure:
```
runs/20260503T103249Z/
├── ideation.json           # Researched trends
├── content_package.json    # Script and scenes
├── video.json              # Video metadata
├── publish.json            # YouTube upload info
└── pipeline.json           # Complete pipeline output
```

## Advanced Options

### Run in Mock Mode (No LLM Calls)

```bash
docker-compose run app python -m src.content_studio.main \
  --area-of-interest "Your Topic" \
  --target-platforms "youtube,instagram" \
  --mock
```

**Use case:** Test the pipeline structure without waiting for LLM inference.

### Run in Demo Mode (No Publishing)

```bash
docker-compose run app python -m src.content_studio.main \
  --area-of-interest "Your Topic" \
  --target-platforms "youtube,instagram" \
  --demo
```

**Use case:** Generate video without uploading to YouTube.

### Use Different LLM Model

```bash
docker-compose run -e OLLAMA_MODEL=llama2 app python -m src.content_studio.main \
  --input-file examples/topic_input.json
```

**Available models in Ollama:**
- `qwen3.6-coder` (default — best for this task)
- `llama2`
- `mistral`
- `neural-chat`

First pull: `docker exec contentstudio-ollama ollama pull llama2`

### Specify Output Directory

```bash
docker-compose run app python -m src.content_studio.main \
  --area-of-interest "Your Topic" \
  --output-dir "/app/output" \
  --demo
```

## Troubleshooting

### Ollama Service Fails to Start
```bash
# Check Ollama logs
docker logs contentstudio-ollama

# Restart Ollama
docker-compose restart ollama
```

### Out of Memory
Ollama models are large. If you get OOM errors:
- Increase Docker memory limit (Desktop app settings)
- Or use a smaller model: `--model llama2`

### Model Download Hangs
```bash
# Inside container, download manually
docker exec contentstudio-ollama ollama pull qwen3.6-coder

# Then run the app
docker-compose up
```

### Clean Up Everything

```bash
# Stop containers
docker-compose down

# Remove Ollama data (will re-download models next time)
docker-compose down -v

# Remove container images
docker-compose down --rmi all
```

## Performance Notes

- **Ideation + Content Creation**: Runs in ~2-4 minutes
- **Video Generation**: Depends on model (local M2 models can take 5-10 min per clip)
- **Publishing**: ~1 minute
- **Total**: ~10-20 minutes for full pipeline on first run

## Environment Variables

Set in `docker-compose.yml` environment section:

- `OLLAMA_BASE_URL` — Ollama API endpoint (default: `http://ollama:11434`)
- `OLLAMA_MODEL` — LLM model name (default: `qwen3.6-coder`)
- `OUTPUT_DIR` — Where to save artifacts (default: `/app/output`)
- `YOUTUBE_VISIBILITY` — Video visibility (default: `unlisted`)

## Next Steps

1. Modify `examples/topic_input.json` with your content topic
2. Run `docker-compose up`
3. Wait for pipeline to complete
4. Check `./runs/` and `./output/` for results
5. View generated JSON files to understand what each agent produced


#!/usr/bin/env python3
"""Create placeholder image and video files in output/ for testing.

Usage: python scripts/create_placeholders.py

Creates:
- output/demo-placeholder.jpg
- output/demo-placeholder.mp4 (via ffmpeg if available)

If ffmpeg is not available, writes a small text file explaining how to generate the MP4.
"""
import os
import shutil
from pathlib import Path
import base64

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output'
OUT.mkdir(parents=True, exist_ok=True)

jpg_path = OUT / 'demo-placeholder.jpg'
mp4_path = OUT / 'demo-placeholder.mp4'

# Minimal 1x1 white JPEG (binary) encoded as base64
jpeg_b64 = (
    '/9j/4AAQSkZJRgABAQAAAQABAAD/2wCEAAkGBxAQEBAPEA8PEA8PDw8PDw8QDw8PFREWFhURExUYHSggGBolGxUVITEhJSkrLi4uFx8zODMsNygtLisBCgoKDg0OGhAQGi0lHyUtLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLS0tLf/AABEIAKABJwMBIgACEQEDEQH/xAAbAAACAwEBAQAAAAAAAAAAAAAEBQMGAAIBB//EADwQAAIBAwIDBQUEBwAAAAAAAECAwAEEQUSIRMxQVEiYXGBkQcjMlKhscHR8RVCUuHhJENicoKS/8QAGgEAAwEBAQEAAAAAAAAAAAAAAAECAwQFBv/EACIRAQEAAgIDAQADAQAAAAAAAAABAhEDIRIxBEFRYRMU/9oADAMBAAIRAxEAPwD6iKIoigqKoqKoqKoqKoqKoqKoqKoqKoqKoqKoqKoqKoqKoqKoqKoqKoqKoqKoqK//2Q=='
)

with open(jpg_path, 'wb') as f:
    f.write(base64.b64decode(jpeg_b64))

print('Wrote', jpg_path)

# Attempt to create MP4 using ffmpeg
if shutil.which('ffmpeg'):
    import subprocess
    cmd = [
        'ffmpeg', '-y',
        '-f', 'lavfi', '-i', 'color=size=640x360:duration=3:rate=25:color=blue',
        '-vf', "drawtext=fontfile=/Library/Fonts/Arial.ttf:text='Demo':fontsize=48:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2",
        '-c:v', 'libx264', '-t', '3', '-pix_fmt', 'yuv420p', str(mp4_path)
    ]
    try:
        subprocess.run(cmd, check=True)
        print('Created', mp4_path)
    except Exception as e:
        print('ffmpeg failed:', e)
        # fallback: write a small text file
        with open(mp4_path, 'wb') as f:
            f.write(b'This is a placeholder. Install ffmpeg to generate a real mp4.')
        print('Wrote placeholder text to', mp4_path)
else:
    with open(mp4_path, 'wb') as f:
        f.write(b'This is a placeholder. Install ffmpeg to generate a real mp4.')
    print('ffmpeg not found; wrote placeholder text to', mp4_path)

# Also update latest run JSON files that reference demo paths to point at these placeholders if present
from glob import glob
import json
runs = glob(str(ROOT / 'runs' / '*'))
for r in runs:
    vidjson = Path(r) / 'video.json'
    if vidjson.exists():
        try:
            data = json.loads(vidjson.read_text())
            # update if path points to demo-* or mock-*
            if 'demo' in str(data.get('video_path', '')) or 'mock' in str(data.get('video_path', '')):
                data['video_path'] = str(mp4_path.relative_to(ROOT))
                data['thumbnail_path'] = str(jpg_path.relative_to(ROOT))
                vidjson.write_text(json.dumps(data, indent=2))
                print('Updated', vidjson)
        except Exception:
            pass

print('\nDone.')

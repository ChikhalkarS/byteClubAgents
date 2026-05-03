from __future__ import annotations

from .schemas import ScriptOutput


def request_publish_approval(script: ScriptOutput, target_platforms: list[str]) -> bool:
    print("\n=== Human Approval Required ===")
    print(f"Title: {script.title}")
    print(f"Hook: {script.hook}")
    print(f"CTA: {script.cta}")
    print(f"Hashtags: {', '.join(script.hashtags)}")
    print(f"Target platforms: {', '.join(target_platforms)}")
    response = input("Approve publishing step? Type 'yes' to continue: ").strip().lower()
    return response == "yes"

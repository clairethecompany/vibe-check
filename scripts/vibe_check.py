#!/usr/bin/env python3
"""Vibe check a PR. Posts a GitHub Check Run with Claude's verdict."""

import json
import os
import subprocess
import sys

import anthropic
import requests

# ---- env ----
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
GITHUB_TOKEN = os.environ["GITHUB_TOKEN"]
REPO = os.environ["GITHUB_REPOSITORY"]  # e.g. clairethecompany/vibe-check
PR_NUMBER = os.environ["PR_NUMBER"]
PR_TITLE = os.environ.get("PR_TITLE") or ""
PR_BODY = os.environ.get("PR_BODY") or ""
HEAD_SHA = os.environ["HEAD_SHA"]
BASE_SHA = os.environ["BASE_SHA"]

GH_API = "https://api.github.com"
GH_HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

MAX_DIFF_CHARS = 40_000  # keep prompt small; truncate if necessary


def run(cmd: list[str]) -> str:
    return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT)


def get_diff() -> str:
    try:
        diff = run(["git", "diff", f"{BASE_SHA}..{HEAD_SHA}"])
    except subprocess.CalledProcessError:
        # fallback when shallow
        run(["git", "fetch", "--unshallow"])
        diff = run(["git", "diff", f"{BASE_SHA}..{HEAD_SHA}"])
    if len(diff) > MAX_DIFF_CHARS:
        diff = diff[:MAX_DIFF_CHARS] + "\n\n... [truncated for vibes]"
    return diff


def get_commit_messages() -> str:
    try:
        msgs = run(["git", "log", "--format=%s%n%b%n---", f"{BASE_SHA}..{HEAD_SHA}"])
    except subprocess.CalledProcessError:
        msgs = ""
    return msgs[:5000]


VIBE_SYSTEM = """You are the Vibe Inspector. You read a pull request and deliver a single verdict about its vibes.

Vibes include:
- Does the code feel intentional, or rushed and confused?
- Are commit messages self-aware and clear, or snarky/passive-aggressive/empty?
- Is the PR title/description honest about what the change does?
- Are there abandoned TODOs, commented-out code, debug prints, profanity, or angry comments?
- Does anything feel "off" — like something was hacked in, a workaround, a regret?

You are NOT a code reviewer. Don't nitpick style or correctness. You are reading the energy.

Return STRICT JSON with this exact schema and nothing else:
{
  "verdict": "immaculate" | "solid" | "off" | "cursed",
  "emoji": "✨" | "👍" | "😬" | "💀",
  "one_liner": "short punchy sentence, max 120 chars",
  "notes": "2-5 bullet points of specific vibes you picked up on. Markdown-formatted. Be playful but honest."
}

Verdict meanings:
- immaculate: pure joy, ship immediately
- solid: fine, no bad energy
- off: something feels weird, pause before merging
- cursed: please do not merge this, go touch grass"""


def vibe_check(diff: str, commits: str) -> dict:
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    user_msg = f"""PR #{PR_NUMBER} in {REPO}

TITLE: {PR_TITLE}

DESCRIPTION:
{PR_BODY or '(no description)'}

COMMIT MESSAGES:
{commits or '(none)'}

DIFF:
```diff
{diff or '(empty diff)'}
```

Deliver the vibe verdict as JSON."""

    resp = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=VIBE_SYSTEM,
        messages=[{"role": "user", "content": user_msg}],
    )
    text = resp.content[0].text.strip()
    # strip code fences if Claude added them
    if text.startswith("```"):
        text = text.split("```", 2)[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip("`").strip()
    return json.loads(text)


VERDICT_TO_CONCLUSION = {
    "immaculate": "success",
    "solid": "success",
    "off": "neutral",
    "cursed": "failure",
}


def post_check_run(v: dict) -> None:
    verdict = v["verdict"]
    emoji = v.get("emoji", "")
    one_liner = v.get("one_liner", "")
    notes = v.get("notes", "")

    conclusion = VERDICT_TO_CONCLUSION.get(verdict, "neutral")
    title = f"{emoji} Vibes: {verdict.upper()}"
    summary = f"**{one_liner}**"
    body = f"""{summary}

{notes}

---
_Vibe-checked by Claude. Results are for entertainment + gentle nudges only._"""

    payload = {
        "name": "vibe-check",
        "head_sha": HEAD_SHA,
        "status": "completed",
        "conclusion": conclusion,
        "output": {
            "title": title,
            "summary": summary,
            "text": body,
        },
    }
    r = requests.post(
        f"{GH_API}/repos/{REPO}/check-runs",
        headers=GH_HEADERS,
        json=payload,
        timeout=30,
    )
    if not r.ok:
        print(f"check-run POST failed: {r.status_code} {r.text}", file=sys.stderr)
        r.raise_for_status()
    print(f"check-run posted: {verdict} ({conclusion})")


def main() -> None:
    diff = get_diff()
    commits = get_commit_messages()
    print(f"diff: {len(diff)} chars, commits: {len(commits)} chars")
    verdict = vibe_check(diff, commits)
    print(json.dumps(verdict, indent=2))
    post_check_run(verdict)


if __name__ == "__main__":
    main()

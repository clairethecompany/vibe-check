# vibe-check

A GitHub check-run agent that vibe-checks your pull requests.

It uses Claude to read the PR diff, commit messages, and title/description,
then reports a GitHub Check Run with a verdict:

- ✨ **Immaculate** — ship it
- 👍 **Solid** — fine, no notes
- 😬 **Off** — something feels weird
- 💀 **Cursed** — please don't merge this

## Setup

1. Add an `ANTHROPIC_API_KEY` repo secret (Settings → Secrets and variables → Actions).
2. That's it. The workflow runs on every PR open/sync and posts a check run called `vibe-check`.

## What it looks at

- Diff hunks (code changes)
- Commit messages (tone, snark, TODOs, profanity)
- PR title + description (is it coherent? lazy? vibes-forward?)

## Files

- `.github/workflows/vibe-check.yml` — triggers on PR
- `scripts/vibe_check.py` — calls Claude, posts check run
- `src/` — sample code to PR against

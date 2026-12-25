# ChaosFactory: working notes

Read PROGRESS.md first. Never restart finished work.

## Rules
- One TypeScript core in `engine/core` decides all motion, comedy and validation. Blender (`engine/blender/render.py`), the browser (`apps/web/src/lib/scene.ts`) and FFmpeg only apply its RenderPlan.
- AI and users supply data (storyboards or beat sheets), never code. `validate.ts`, `schemas.py` and `render.py:check()` are separate trust boundaries. Keep all three.
- New episodes must never need new Blender code.
- Node 22 strips types: no enums, no parameter properties. Import with `.ts` extensions.
- Label deterministic and live output. Never present critic scores as audience data.
- Master aspect is 4:5. Z is up, metres, camera at negative y, characters face negative y.
- Generated media lives in `var/` and `assets/build/`, both git-ignored.

## Commands
- Tests: `npm run test:core`, `python -m pytest tests/api`, `npm run test:e2e`
- Assets: `python engine/blender/build_assets.py characters|props|environments`
- Launch episodes, resumable: `python scripts/launch_episodes.py --quality 720p`
- New episode: `cd apps/api && python -m chaosfactory episode --prompt "..."`
- Everything on one machine: `cd apps/api && python -m chaosfactory all`
- Site: `npm run build` (static files in `apps/web/out`)

## Commits
Do not put personal data, secrets or AI model names in pushed files (a provider's default model setting is the one exception).

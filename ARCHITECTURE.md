# Architecture

```
prompt or schedule
      |
 comedy engine ---- critic ---- originality        engine/core/comedy
      |
 storyboard (data, validated)                      validate.ts, schemas.py
      |
 compiler -> RenderPlan (every pose, prop, camera and cue, per frame)
      |                    |                  |
 Blender render.py     Three.js scene.ts   audio.ts mixer
      |                    |                  |
 frames ---------------- FFmpeg ------------ video + package
```

## The one important idea

Motion is decided once. `engine/core/compile.ts` bakes a storyboard into a RenderPlan: bone, prop and camera transforms for every frame. Blender and the browser apply those numbers and add nothing. So the preview and the render share timing, poses and framing, and only light and shading differ.

The core is TypeScript because it must also run in the browser. Python calls it as a separate process that exchanges JSON (`apps/api/chaosfactory/core.py` to `engine/core/cli.ts`).

## Processes

- **API** (FastAPI): validates, authorises, enqueues, serves media. Never renders.
- **Worker**: claims one job at a time with a lease, renders in a restricted child process, encodes, verifies, registers.
- **Producer**: one row per day, advances the day step by step, safe to restart or run twice.
- **Website**: static files. Optional server address at build time.

They share a relational database (SQLite by default, PostgreSQL through `CF_DATABASE_URL`) and a storage folder (`CF_VAR`).

## Data

Users, sessions, projects, episodes, jobs, job events, workers, runs, ideas, feedback, metrics, reports, audit, settings. Schema in `db.py`, migrations in `apps/api/migrations`. A test fails if they differ.

## Trust boundaries

1. Input shape: `schemas.py` (unknown fields refused).
2. Meaning: `validate.ts` (known assets, bounded counts, reachable props).
3. Renderer: `render.py:check()` re-checks the plan before opening Blender.

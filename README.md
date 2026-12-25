# ChaosFactory by Krisvik

**Normal situations. Ridiculously unexpected endings.**

ChaosFactory writes, animates, scores, films and packages short 3D comedies. Ten recurring characters, twenty places and a hundred moves combine into new episodes from structured storyboards. No episode needs new code.

![The cast](docs/images/cast.jpg)

## What is here

| Part | What it does | Where |
|---|---|---|
| Engine | Writes jokes, criticises them, checks originality, turns storyboards into motion, camera and sound | `engine/core` |
| Blender | Builds every model from code and renders finished plans | `engine/blender` |
| Server | Accounts, projects, durable render queue, workers, daily production, review | `apps/api` |
| Studio and World | Website, video library, Create page, timeline editor with live 3D preview | `apps/web` |

The website works without a server: writing, editing, previewing with sound and recording a preview all run in the browser. Full-quality rendering, accounts and daily production need the server.

## Start

Needs Node 22.18+, Python 3.13 and FFmpeg. On a Mac: `brew install node python@3.13 ffmpeg espeak-ng`.

```bash
npm install
python3.13 -m venv .venv && . .venv/bin/activate && pip install -r apps/api/requirements-worker.txt
```

Build the 3D library once (a few minutes):

```bash
for k in characters props environments; do python engine/blender/build_assets.py $k; done
```

Make an episode:

```bash
cd apps/api && python -m chaosfactory episode --prompt "Boo is afraid of the toaster" --quality draft
```

Run everything on one machine, then open the site:

```bash
cd apps/api && python -m chaosfactory admin you@example.com && python -m chaosfactory all
```

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

On Apple Silicon set `CF_DEVICE=METAL` to render on the GPU. That path is written but has not been tested on a Mac yet.

## Daily production

`python -m chaosfactory all` includes the producer. Turn it on at `/admin`, or run one day and stop:

```bash
cd apps/api && python -m chaosfactory produce-day --target 3
```

To keep it running after login on a Mac: `infrastructure/install-launchd.sh`. On Linux: `infrastructure/chaosfactory.service`. No chat assistant is involved.

## Documents

[Product](PRODUCT_SPEC.md) · [Architecture](ARCHITECTURE.md) · [Storyboards](STORYBOARD_SCHEMA.md) · [Animation](ANIMATION_ENGINE.md) · [Production](PRODUCTION_PIPELINE.md) · [Comedy](COMEDY_BIBLE.md) · [Characters](CHARACTER_BIBLE.md) · [Art direction](ART_DIRECTION.md) · [Security](SECURITY_REPORT.md) · [Tests](TEST_REPORT.md) · [Performance](PERFORMANCE_REPORT.md) · [Deployment](docs/DEPLOYMENT.md) · [Release report](docs/RELEASE_REPORT.md) · [Inventory](docs/INVENTORY.md)

All characters, models, sounds and stories are original. Fonts: Baloo 2 and Figtree, SIL Open Font License.

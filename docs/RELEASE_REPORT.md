# Release report, version 1.0.0

**Live:** https://jigar48.github.io/chaosfactory/ · **Code:** https://github.com/jigar48/chaosfactory (tag not created; see the `main` history)

## Two criteria that mattered most

| Criterion | Status | Evidence |
|---|---|---|
| New episodes from existing assets, with no new Blender code | Verified | All 30 come from data through one renderer, `engine/blender/render.py`. The browser test renders a new storyboard every run |
| Daily production without a chat assistant | Verified on Linux at draft quality | `python -m chaosfactory produce-day`; 40 simulated days in TEST_REPORT.md. Not run on a Mac |

## Verified

| Area | What | Where |
|---|---|---|
| Cast | 10 characters, 24 expressions, mouth shapes, GLB files, turntables, reference sheets | `engine/blender/characters.py`, `assets/reference` |
| Movement | 100 actions, each compiled for every body it supports, one frame of each looked at | `engine/core/actions.ts`, showcase film |
| World | 20 places, 210 props | `docs/INVENTORY.md` |
| Writing | 30 joke shapes, critic, originality, alternative endings, object prompts | `engine/core/comedy` |
| Rendering | Resumable, isolated, checked output, five quality levels up to 1080p used | `apps/api/chaosfactory/pipeline.py` |
| Export | 9 social formats, MP4, WebM, GIF | `apps/api/chaosfactory/media.py` |
| Server | Accounts, projects, queue, quotas, review, feedback, reports; SQLite and PostgreSQL; containers | `apps/api`, `infrastructure` |
| Website | Library, Create, Studio with live 3D, phone layout, basic accessibility | `apps/web` |
| Launch | 30 episodes, trailer, films, copy | `release`, `evaluations/EPISODES.md` |

## Partly done

- **Speech.** English, Hindi and Gujarati audio and subtitles are produced. Nobody has listened, so quality is unknown. No launch episode uses it.
- **Physics.** Falling, throwing, bouncing and stacking are calculated by the engine, not by Blender's physics.
- **Originality.** Compares words and structure, not meaning.
- **4K.** The setting exists. No 4K video was rendered.
- **Episode review.** Still frames only, by an AI.

## Waiting on something outside

Mac and Metal testing, a public server, live AI writers, social posting, payments and human reviewers. See BLOCKERS.md.

## Not built

- Payments, password recovery by email, collaborative editing, a mobile app
- A meaning-based similarity model
- A licensed music library. All music and effects are synthesised

## Results

Tests, benchmarks and costs: TEST_REPORT.md, PERFORMANCE_REPORT.md. Audit: docs/AUDIT.md. Starting it: README.md. Keys: `.env.example`; none are needed for the built-in writer.

## Next

1. Watch the 30 episodes with sound, with five people who do not know the project. Cut the weak ones.
2. Run it on the Mac and benchmark Metal.
3. Decide on a public server.

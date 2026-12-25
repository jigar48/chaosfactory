# Test report

Final code, Linux, 4 processor cores. Run on 25 December 2026.

| Suite | Result | Covers |
|---|---|---|
| Types | pass | whole core and site |
| `npm run test:core` | 21 of 21 | every action on every body type it supports, compiler, audio, critic, originality, storyboard limits |
| `python -m pytest tests/api` | 52 of 52 | accounts, permissions, quotas, queue, crash recovery, daily production, audit fixes. Four use real Blender and FFmpeg |
| Same tests on PostgreSQL 17 | 48 of 48 | everything except the four render tests |
| `npm run test:e2e` | 7 of 7 | real browser, server, worker, Blender and FFmpeg |
| `tests/containers.py` | pass, in CI | builds both images, starts the stack, renders and downloads a clip (15 s) |
| `npm audit`, `pip-audit` | 0 and 1 | see below |

CI repeats all of this except the browser tests, and builds every 3D model from source.

**What the main browser test does:** creates an account, saves a project twice, renders a draft and a 480p video, downloads both, checks size, codec, sound and length, approves the episode and plays it from the public library.

**Daily production, simulated:** 40 days at 12 a day with the real writer, critic and originality check, and no rendering. 480 of 480 episodes produced. Before the audit fix it stalled on day 12. One real day at draft quality also ran unattended from start to finish.

**Live site:** all nine pages load without errors, all 30 episodes and the three films play, and pitching works in the browser.

**Known advisory:** Pillow 13.0.0 can crash when `ImageMath` divides values from a crafted TIFF (CVE-2026-137940, no fixed version yet). ChaosFactory does not use `ImageMath` and accepts no uploaded images.

## Not tested

- macOS: Metal, VideoToolbox and launchd
- Live AI providers. Only stand-ins were used
- Browsers other than Chromium, and screen readers
- Many users at once
- How anything sounds. Levels and lengths are measured; nobody has listened

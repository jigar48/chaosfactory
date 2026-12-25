# Progress

## Done and checked
- Core engine, 10 characters, 100 actions, 24 expressions, 210 props, 20 places, 30 joke blueprints. One real frame of each action inspected.
- API, queue, worker, daily producer, CLI. One unattended draft-quality day finished end to end.
- Website, Create, Studio. Public at https://jigar48.github.io/chaosfactory/ (checked in a browser, desktop and phone).
- Tests: core, API, security, real-Blender pipeline, seven browser journeys. CI builds all assets from source.
- Security self-audit with fixes. Turntables, reference sheets, logo, social art, launch copy.
- Independent audit: 15 findings, all fixed (docs/AUDIT.md). CI also runs PostgreSQL tests and renders a clip through the containers.
- Simulation of 40 production days at 12 a day: 480 of 480, nothing stalled.
- Speech files are generated for English, Hindi and Gujarati. Nobody has listened to them yet.

## In progress
- 720p launch episodes: `var/episodes/`, log `var/launch.log`.
- 18 of 30 episodes looked at, all fine. Action showcase finished.

## Next action
0. When all 30 exist: `python scripts/remix.py` once (the running render still uses the old sound mix).
1. Look at every finished episode's `contact.jpg`; fix weak ones.
2. `scripts/trailer.py` with chosen cuts and `scripts/behind.py`, both into `var/launch/`.
3. `python benchmarks/run.py` on an idle machine, then PERFORMANCE_REPORT.md, TEST_REPORT.md, RELEASE_CHECKLIST.md, BLOCKERS.md, docs/RELEASE_REPORT.md.
4. `scripts/publish_site.sh` after each batch.

# Progress

## Done and checked
- Core engine: 10 characters, 100 actions, 24 expressions, 16 cameras, 10 lighting presets, 16 effects, 49 sounds, compiler, validator, critic, originality, 30 joke blueprints.
- Blender assets: 10 rigs, 210 props, 20 environments. Seen in rendered contact sheets.
- API, durable queue, worker, daily producer, CLI. One unattended production day finished end to end at draft quality.
- Website, Create page and Studio with live 3D preview. Preview compared side by side with a Blender frame.
- Core tests, API tests and queue tests written.

## In progress
- 720p render of the 30 launch episodes. Log: `var/launch.log`. Output: `var/episodes/`.

## Next action
1. `python scripts/launch_episodes.py --quality 720p` if it is not running (finished frames are reused).
2. Run `tests/api/test_pipeline.py`, then the Playwright journey.
3. Trailer, showcase, remaining documents, public deployment, release report.

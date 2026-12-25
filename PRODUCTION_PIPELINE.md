# Production pipeline

`CREATED → VALIDATING → QUEUED → PREPARING → ANIMATING → RENDERING → ENCODING → VERIFYING → COMPLETED`, or `WAITING_FOR_REVIEW`, `FAILED`, `CANCELLED`, `RETRYING`.

1. **Validate and compile** the storyboard; mix the sound.
2. **Render** frames in a child process. Each frame has a content key: finished frames survive a crash and repeated poses are copied, not rendered again.
3. **Encode** H.264 and AAC, make poster, thumbnail and contact sheet.
4. **Verify** with ffprobe: codec, size, frame rate, length, audio, full decode. Nothing is "completed" before this passes.
5. **Register** with fingerprint and picture hash.

| Quality | Width at 4:5 | Use |
|---|---|---|
| draft | 288 | timing |
| 480p | 480 | review |
| 720p | 720 | web, launch set |
| 1080p | 1080 | social master |
| 4k | 2160 | optional |

**Queue rules.** One database update claims a job. Workers renew a lease; a lost lease returns the job to the queue. Three attempts with growing pauses. The same request twice is one job. Lower priority numbers run first.

**Daily production.** Each round: 20 ideas, critic, originality, rotation of situations, storyboard, 16-frame animatic check, render, verify, wait for review. Stops at the target, the render-minute budget, three times the target in failures, or six rounds without a usable idea. Reports: `var/reports/daily-*.md` and `weekly-*.md`.

**Exports.** `python -m chaosfactory export <episode> youtube_shorts instagram_reels` writes a video and a zip with cover, caption text, tags, captions and a checklist. Nothing is posted automatically.

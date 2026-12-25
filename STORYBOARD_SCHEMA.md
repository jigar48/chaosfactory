# Storyboard format 1.1.0

Source of truth: `engine/core/types.ts`. Python mirror: `apps/api/chaosfactory/schemas.py`. `tests/api/test_contract` round-trips every launch storyboard and twenty generated ones through both.

| Field | Meaning |
|---|---|
| `schemaVersion`, `id`, `title`, `premise` | Identity. `id` is a lowercase slug. |
| `category`, `structure`, `audience` | One of 19 categories, 18 joke structures. Audience is always `everyone`. |
| `format` | `aspect`, `fps` (24, 25, 30, 60), `step` (2 animates on twos), `duration` 3 to 60 s |
| `seed`, `loop` | Same seed, same episode. Loops are closed by the compiler and checked. |
| `scenes` | Place, light, colour palette, furniture variant |
| `cast`, `props` | Who and what, where, held by whom, resting on what |
| `shots` | Camera preset, who must be visible, zoom |
| `events` | `act`, `express`, `look`, `place`, `show`, `hide`, `attach`, `detach`, `prop`, `fx`, `sfx`, `say` |
| `beats` | `hook`, `setup`, `escalation`, `silence`, `reveal`, `punchline`, `reaction`, `callback`, `loop` |
| `music`, `subtitles`, `meta` | Mood, captions, how it was written |

Positions are metres: x to the right, y away from the camera, z up. Named anchors (`left`, `far_right`, `off_left`) and entity ids also work.

**Migration.** `migrate()` upgrades 1.0.0 (single `scene`) on read. Add new steps there, never in callers.

**Beat sheets.** `engine/core/comedy/beatsheet.ts` accepts a simpler ordered list of steps and does the timing. Language models write these.

```bash
node engine/core/cli.ts validate storyboard.json
```

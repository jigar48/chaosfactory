# Animation engine

- **Actions** (`actions.ts`): 100 curve sets on semantic channels (lean, reach, squash, hop), not bones. Each lists rig families, duration, parameters and preconditions. The compiler maps channels to each character's proportions and personality (tempo, bounce, exaggeration).
- **Layers**: full body, upper body, face, look-at, blink, breathing and a head-lag spring blend every frame. Actions cross-fade over about 0.2 s.
- **Hands and feet**: two-bone IK for arms and legs. Grabs aim at the prop's grip point. Holding attaches the prop to the hand; throw, drop and hand-over release it.
- **Faces**: 24 expressions as eye, lid, brow, mouth and head values with intensity. Six mouth shape keys. Speech drives simple visemes from the text.
- **Props**: 29 deterministic motions (toss, roll, topple, spring, inflate, open and so on). No rigid-body simulation is used, so every render is repeatable.
- **Camera** (`camera.ts`): 16 presets that frame the real bounds of what must be seen, with checks for faces leaving the picture.
- **Loops**: oscillators are snapped to whole cycles and the last 0.42 s blends into the first pose. Gaps in position or visibility raise warnings.
- **On twos**: 12 poses per second at 24 fps by default, for a handmade feel and half the render cost.

Adding an action: one entry in `actions.ts`. `tests/core/engine.test.ts` then proves it moves on every rig family it claims.

# Decisions

| Decision | Why | Cost |
|---|---|---|
| One TypeScript core for motion, comedy and validation, called from Python as a process | Preview and render cannot drift; Studio runs offline | About 0.3 s process start per call |
| Baked RenderPlan instead of Blender actions | Deterministic, testable without Blender | Large JSON per episode |
| Procedural prop motion, no physics simulation | Repeatable, art-directable | No emergent collisions |
| 4:5 master with framed vertical exports | Characters were too small in native 9:16 | Vertical videos carry a title frame |
| Animate on twos | Handmade feel, half the cost | Fast moves are slightly choppy |
| Cycles, 4 samples plus denoising | Soft light without a GPU; Eevee needs one | Slight texture smoothing |
| SQL queue, no broker | One less service | Polling every 1.5 s |
| Static website, optional server | Free to host, private by default | Two modes to explain |
| `engine/core` and `engine/blender` instead of the ten suggested engine folders | Modules are small and share types | Differs from the suggested tree |
| Built-in writer is the default | No cost, no key, predictable | Finite joke shapes |

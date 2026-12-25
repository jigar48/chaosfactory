/** JSON process boundary used by the Python API, workers and scheduler. No shell, no eval. */
import { readFileSync, writeFileSync } from 'node:fs';
import { compile } from './compile.ts'; import { validate } from './validate.ts'; import { mixdown, wav } from './audio.ts'; import { ENVIRONMENTS } from './data.ts';
const [cmd, ...a] = process.argv.slice(2); const read = (p: string) => JSON.parse(readFileSync(p === '-' ? 0 : p, 'utf8')); const out = (x: unknown) => process.stdout.write(JSON.stringify(x));
if (cmd === 'validate') out(validate(read(a[0])));
else if (cmd === 'compile') { // compile <storyboard> <plan.json> <audio.wav>
  const v = validate(read(a[0])); if (!v.ok) { out(v); process.exit(2); }
  const t = performance.now(), plan = compile(v.storyboard); const ct = performance.now() - t; writeFileSync(a[1], JSON.stringify(plan)); let voices: Record<string, Float32Array> = {};
  if (a[3]) { const { readdirSync } = await import('node:fs'); for (const f of readdirSync(a[3])) if (f.endsWith('.f32')) { const b = readFileSync(`${a[3]}/${f}`); voices[decodeURIComponent(f.slice(0, -4))] = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); } }
  if (a[2]) writeFileSync(a[2], wav(mixdown(plan, v.storyboard.beats, ENVIRONMENTS[v.storyboard.scenes[0].environment].category, voices)));
  out({ ok: true, issues: [...v.issues, ...plan.issues], frames: plan.frames, compileMs: Math.round(ct), stats: plan.stats, subtitles: plan.subtitles, cues: plan.cues.length, plan: { loop: plan.loop, duration: plan.duration, fps: plan.fps, step: plan.step } });
} else { const m = await import('./studio.ts'); out(await m.command(cmd, a, read)); }

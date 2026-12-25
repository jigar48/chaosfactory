/** Independent critic. It scores the staged storyboard, never the generator's claims.
 *  These are craft heuristics (clarity, timing, contrast). They are NOT a measurement of laughter. */
import type { Ev, Storyboard } from '../types.ts'; import { CHARACTERS } from '../data.ts'; import { EXPRESSIONS } from '../expressions.ts'; import { compile } from '../compile.ts'; import { validate } from '../validate.ts';
export interface Critique { score: number; pass: boolean; dims: Record<string, { score: number; note: string }>; weaknesses: string[]; alternatives: { id: string; label: string; why: string }[]; kind: 'heuristic' | 'model' }
export const PASS = 68;
const c01 = (x: number) => Math.max(0, Math.min(1, x));
const valence: Record<string, number> = { happy: 1, excited: 1, proud: .8, laughing: 1, adoring: 1, smug: .6, determined: .2, neutral: 0, curious: .2, confused: -.3, suspicious: -.4, unimpressed: -.5, nervous: -.6, sad: -.8, disappointed: -.8, shocked: -.9, scared: -1, angry: -1, frustrated: -.8, guilty: -.6, embarrassed: -.6, sleepy: -.2, asleep: -.1, surprised: -.4 };
export function critique(sb: Storyboard): Critique {
  const D = sb.format.duration, bt = (n: string) => sb.beats.filter(b => b.name === n).map(b => b.t), acts = sb.events.filter((e): e is Extract<Ev, { kind: 'act' }> => e.kind === 'act'), ex = sb.events.filter((e): e is Extract<Ev, { kind: 'express' }> => e.kind === 'express'); const P = bt('punchline')[0] ?? D * .8, hook = Math.min(...[...acts, ...sb.events.filter(e => e.kind === 'prop')].map(e => e.t), 9);
  const plan = compile(sb), warn = plan.issues.filter(i => i.level === 'warning');
  const dims: Critique['dims'] = {}; const set = (k: string, s: number, note: string) => { dims[k] = { score: Math.round(c01(s) * 100), note }; };
  set('hook', hook <= .6 ? 1 : hook <= 1.5 ? .75 : .3, `first movement at ${hook.toFixed(1)}s`);
  const nAct = acts.length / D; set('clarity', 1 - Math.abs(nAct - 1.25) * .45 - Math.max(0, sb.cast.length - 3) * .12, `${acts.length} actions, ${sb.cast.length} characters`);
  const esc = bt('escalation').length + (bt('setup').length ? 1 : 0); set('escalation', esc >= 2 ? 1 : esc ? .7 : .2, `${esc} build stages before the punchline`);
  const rel = P / D; set('punchline_timing', rel >= .55 && rel <= .92 ? 1 : .45, `punchline at ${Math.round(rel * 100)}% of runtime`);
  const quiet = (() => { let g = 0, last = 0; for (const e of [...sb.events].sort((a, b) => a.t - b.t)) if (e.kind !== 'look') { if (e.t <= P && e.t > P - 3.2) g = Math.max(g, e.t - Math.max(last, P - 3.2)); last = e.t; } return g; })(); set('suspense', sb.loop ? .85 : bt('silence').length ? .75 + Math.min(.25, quiet * .3) : Math.min(.7, quiet * .6), bt('silence').length ? 'has a silence before the turn' : 'no deliberate pause');
  const after = D - P; set('reaction_room', sb.loop ? .9 : after >= 1.2 ? 1 : after / 1.2, `${after.toFixed(1)}s left after the punchline`);
  const vals = [...ex.map(e => valence[e.expression] ?? 0), ...sb.cast.map(c => valence[c.expression ?? 'neutral'] ?? 0)]; const lo = Math.min(...vals), hi = Math.max(...vals), distinct = new Set(ex.map(e => e.expression)).size; set('emotional_contrast', (hi - lo) / 1.6 * .7 + Math.min(1, distinct / 5) * .3, `${distinct} expressions, range ${(hi - lo).toFixed(1)}`);
  const sig = sb.cast.filter(c => acts.some(a => a.who === c.id && a.action === CHARACTERS[c.character].signatureAction)).length; set('character', .62 + .38 * sig / sb.cast.length + (new Set(sb.cast.map(c => CHARACTERS[c.character].family)).size > 1 ? .1 : 0), `${sig} of ${sb.cast.length} use a signature move`);
  const cu = sb.shots.filter(s => /close|zoom/.test(s.camera)).length; set('shot_design', sb.loop ? .85 : (sb.shots.length >= 4 ? .6 : .4) + Math.min(.4, cu * .2), `${sb.shots.length} shots, ${cu} close`);
  set('mute_readable', sb.events.some(e => e.kind === 'say') ? .6 : 1, sb.events.some(e => e.kind === 'say') ? 'relies partly on dialogue' : 'works without sound'); set('feasibility', 1 - warn.length * .12, warn.length ? warn.map(w => w.message).slice(0, 3).join('; ') : 'no staging warnings');
  const W: Record<string, number> = { hook: 1, clarity: 1.2, escalation: 1.2, punchline_timing: 1.4, suspense: 1.2, reaction_room: 1.2, emotional_contrast: 1.2, character: 1, shot_design: .8, mute_readable: 1, feasibility: 1.2 }; const tot = Object.values(W).reduce((a, b) => a + b, 0), score = Math.round(Object.entries(W).reduce((a, [k, w]) => a + w * dims[k].score, 0) / tot * 10) / 10;
  const weaknesses = Object.entries(dims).filter(([, d]) => d.score < 70).sort((a, b) => a[1].score - b[1].score).map(([k, d]) => `${k}: ${d.note}`);
  const lead = sb.cast[0].character; return { score, pass: score >= PASS && dims.feasibility.score >= 50, dims, weaknesses, alternatives: PUNCH.map(p => ({ id: p.id, label: p.label, why: p.why(CHARACTERS[lead].name) })), kind: 'heuristic' };
}
/** Alternative final beats that keep the setup and change only the tag. */
export const PUNCH: { id: string; label: string; why: (n: string) => string; apply: (sb: Storyboard) => Storyboard }[] = [
  { id: 'deadpan', label: 'Deadpan to camera', why: n => `${n} says nothing and lets the audience do the work.`, apply: sb => tag(sb, 1.7, (t, w) => [{ t, kind: 'look', who: w, at: 'camera' }, { t, kind: 'express', who: w, expression: 'unimpressed' }, { t, kind: 'act', who: w, action: 'fourth_wall_stare', dur: 1.5 }]) },
  { id: 'false_pride', label: 'Claims it was the plan', why: n => `${n} pretends all of this was intentional.`, apply: sb => tag(sb, 1.9, (t, w) => [{ t, kind: 'look', who: w, at: 'camera' }, { t, kind: 'express', who: w, expression: 'proud' }, { t, kind: 'act', who: w, action: 'punchline_pose', dur: 1.6 }, { t: t + .3, kind: 'fx', fx: 'sparkle', at: w }]) },
  { id: 'gives_up', label: 'Lies down and sleeps', why: n => `${n} has had enough of today.`, apply: sb => tag(sb, 2.2, (t, w) => [{ t, kind: 'act', who: w, action: 'sleep' }, { t: t + .2, kind: 'express', who: w, expression: 'asleep' }, { t: t + .6, kind: 'fx', fx: 'zzz', at: w }]) },
  { id: 'celebrate', label: 'Celebrates anyway', why: n => `${n} finds a victory nobody else can see.`, apply: sb => tag(sb, 2, (t, w) => [{ t, kind: 'express', who: w, expression: 'excited' }, { t, kind: 'act', who: w, action: 'dance', dur: 1.9 }, { t: t + .1, kind: 'fx', fx: 'confetti', at: w }]) }];
function tag(sb: Storyboard, d: number, mk: (t: number, who: string) => Ev[]): Storyboard { const s = structuredClone(sb), D = s.format.duration, t = Math.round((D - .35) * 1000) / 1000; const f = compile(s), vis = f.characters.filter(c => c.visible[c.visible.length - 1] && Math.abs(c.frames[c.frames.length - 1][0]) < 1.6), who = (vis.find(c => c.id === s.cast[0].id) ?? vis[0])?.id ?? s.cast[0].id; s.loop = false; s.format.duration = Math.round((t + d) * 1000) / 1000; s.events = [...s.events.filter(e => e.t < t), ...mk(t, who)]; const last = s.shots[s.shots.length - 1]; s.shots = [...s.shots.filter(x => x.start < t - .2 || x === s.shots[0]), { start: Math.max(t, last.start + .3), dur: d, camera: 'medium', focus: [who] }]; s.beats.push({ t, name: 'reaction' }); return s; }
/** Bounded revision: only edits the critic can justify, at most `rounds` passes. */
export function revise(input: Storyboard, rounds = 2) {
  let sb = input, best = critique(sb); const log: string[] = [];
  for (let i = 0; i < rounds && (best.weaknesses.length || !best.pass); i++) { const s = structuredClone(sb); const d = best.dims; let note = '';
    if (d.reaction_room.score < 90 && !s.loop) { s.format.duration = Math.min(60, Math.round((s.format.duration + .8) * 10) / 10); note = 'held the ending 0.8s longer'; }
    else if (d.emotional_contrast.score < 70) { const w = s.cast[0].id, t = s.beats.find(b => b.name === 'punchline')?.t ?? s.format.duration * .75; s.events.push({ t, kind: 'express', who: w, expression: 'shocked', intensity: 1.2 }); note = 'pushed the reaction at the punchline'; }
    else if (d.character.score < 70) { const c = s.cast[0], t = s.format.duration - .1; s.format.duration = Math.round((s.format.duration + 1.2) * 10) / 10; s.events.push({ t, kind: 'act', who: c.id, action: CHARACTERS[c.character].signatureAction } as Ev); note = 'closed on a signature move'; } else break;
    const v = validate(s); if (!v.ok) break; const n = critique(v.storyboard); if (n.score <= best.score) break; sb = v.storyboard; best = n; log.push(note); }
  return { storyboard: sb, critique: best, revisions: log };
}
export { EXPRESSIONS };

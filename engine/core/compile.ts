/** Storyboard -> RenderPlan. The only place where semantics become motion. Pure and
 *  deterministic: the browser preview and the Blender renderer consume the same plan. */
import { add, clamp, cross, D, dot, ease, keys, len, lerp, mix3, mul, norm, qax, qc, qfrom, qI, qm, qn, qr, qslerp, qx, qy, qz, rng, sub, type Q4, type V3 } from './math.ts';
import { ACTIONS, type Action, type Curve } from './actions.ts';
import { CHARACTERS, ENVIRONMENTS, LIGHTING, PROPS, RIGS } from './data.ts';
import { EXPRESSIONS, FACE0, viseme, VISEMES, type Face } from './expressions.ts';
import { FX, type FxInst, type Tr } from './fx.ts';
import { frameShot, mixBox, project, type Box, type Cam } from './camera.ts';
import type { Ev, Facing, Issue, Place, Storyboard } from './types.ts';
export const MORPHS = ['smile', 'frown', 'open', 'wide', 'narrow', 'smirk'] as const;
export interface Cue { t: number; sound: string; gain: number; pan: number; dur?: number; who?: string; text?: string; lang?: string }
export interface RenderPlan {
  planVersion: 1; id: string; title: string; seed: number; fps: number; step: number; aspect: string; duration: number; frames: number; loop: boolean;
  scenes: { from: number; to: number; environment: string; lighting: string; light: (typeof LIGHTING)[string]; sky: string; palette: Record<string, string> }[];
  characters: { id: string; character: string; bones: string[]; frames: number[][]; morphs: number[][]; visible: number[] }[];
  props: { id: string; asset: string; first: number; frames: (Tr | null)[]; joints: Record<string, number[]> }[];
  camera: { cut: number; pos: V3; target: V3; fov: number; roll: number; focus: number; dof: number }[]; cues: Cue[]; subtitles: { t: number; dur: number; text: string; who: string; lang: string }[]; issues: Issue[];
  music: Storyboard['music'] | null; stats: { tris: number; drawables: number; complexity: number };
}
type Chs = Record<string, number>;
const CHDEF: Chs = { plant: 1 };
const curve = (c: Curve, u: number, t: number, dur: number): number => {
  if (Array.isArray(c)) return keys(c, u);
  const [a, f, p = 0] = c.o, env = c.env === false ? 1 : Math.min(1, t * 7) * (c.env ? Math.min(1, (dur - t) * 7) : 1);
  return ((c.b ?? 0) + a * Math.sin(2 * Math.PI * (f * t + p))) * Math.max(0, env);
};
interface Act { a: Action; ev: Extract<Ev, { kind: 'act' }>; t0: number; dur: number; from: V3; to: V3 | null; approach: V3 | null; grabbed?: boolean; released?: boolean; travelled: number; dir: V3; cycles: number; stride: number }
interface Ch { id: string; c: string; pos: V3; yaw: number; want: number; vis: boolean; glide: { from: V3; to: V3; t0: number; dur: number } | null; scale: number; full: Act | null; upper: Act | null; fromFull: Chs; fromUpper: Chs; last: Chs; expr: Face; exprFrom: Face; exprT: number; exprTo: Face; look: string | V3 | null; lk: [number, number]; W: Record<string, { p: V3; q: Q4 }>; nextBlink: number; talk: { t0: number; dur: number; text: string } | null; prevHead: V3; ex: number; exv: number; feetPhase: number; r: ReturnType<typeof rng> }
interface Pr { id: string; asset: string; pos: V3; rot: Q4; scale: number; s3: V3; vis: boolean; hold: { who: string; hand: string; t: number; from: V3 } | null; mo: { ev: Extract<Ev, { kind: 'prop' }>; t0: number; dur: number; from: V3; to: V3; rot: Q4 } | null; mods: { ev: Extract<Ev, { kind: 'prop' }>; t0: number; dur: number; from: number }[]; joint: Record<string, number>; run: Record<string, number> }
const r4 = (x: number) => Math.round(x * 1e4) / 1e4;
const angd = (a: number, b: number) => ((b - a + 540) % 360 + 360) % 360 - 180;
export const ASPECT: Record<string, number> = { '9:16': 9 / 16, '16:9': 16 / 9, '1:1': 1, '4:5': .8 };

export function compile(sb: Storyboard): RenderPlan {
  const issues: Issue[] = [], fps = sb.format.fps, step = sb.format.step, dt = step / fps, N = Math.round(sb.format.duration * fps / step), R = rng(sb.seed), aspect = ASPECT[sb.format.aspect];
  const cues: Cue[] = [], subs: RenderPlan['subtitles'] = [];
  const scenes = sb.scenes.map((s, i) => {
    const e = ENVIRONMENTS[s.environment], from = Math.round(s.start / dt), to = i + 1 < sb.scenes.length ? Math.round(sb.scenes[i + 1].start / dt) : N, light = s.lighting ?? e.lighting;
    const palette: Record<string, string> = {}; if (s.palette) for (const [k, a] of Object.entries(e.palettes)) if (a[(s.palette - 1) % a.length]) palette[k] = a[(s.palette - 1) % a.length];
    return { from, to, environment: s.environment, lighting: light, light: LIGHTING[light], sky: e.sky, palette, variant: s.variant ?? 0 };
  });
  const sceneAt = (f: number) => scenes.find(s => f >= s.from && f < s.to) ?? scenes[scenes.length - 1];
  const chars = new Map<string, Ch>(), props = new Map<string, Pr>();
  let frame = 0;
  const W0 = 2 * Math.PI / sb.format.duration, om = (w: number) => sb.loop ? Math.max(1, Math.round(w / W0)) * W0 : w; // idle rhythms close exactly over a loop
  const resolve = (p: Place | undefined, self?: V3): V3 => {
    if (p === undefined) return self ?? [0, 0, 0];
    if (typeof p !== 'string') return [p[0], p[1], p[2] ?? 0];
    const c = chars.get(p); if (c) return [...c.pos];
    const o = props.get(p); if (o) return [...o.pos];
    return [...(ENVIRONMENTS[sceneAt(frame).environment].anchors[p] ?? [0, 0, 0])] as V3;
  };
  const yawTo = (from: V3, to: V3, clampFace = 42) => { const y = Math.atan2(to[0] - from[0], -(to[1] - from[1])) / D; return Math.abs(y) > 120 && to[1] - from[1] > .6 ? y : clamp(y, -clampFace, clampFace); };
  const facing = (f: Facing | undefined, c: { pos: V3 }): number => f === undefined ? 0 : typeof f === 'number' ? f : ({ camera: 0, left: -38, right: 38, back: 180, front: 0 } as Record<string, number>)[f] ?? yawTo(c.pos, resolve(f));
  for (const m of sb.cast) { const e = EXPRESSIONS[m.expression ?? 'neutral'] ?? EXPRESSIONS.neutral, pos = resolve(m.at); chars.set(m.id, { id: m.id, c: m.character, pos, yaw: 0, want: 0, vis: !m.hidden, glide: null, scale: m.scale ?? 1, full: null, upper: null, fromFull: {}, fromUpper: {}, last: {}, expr: e, exprFrom: e, exprTo: e, exprT: -9, look: null, lk: [0, 0], W: {}, nextBlink: .8 + 2 * R(), talk: null, prevHead: [...pos], ex: 0, exv: 0, feetPhase: 0, r: rng(sb.seed + m.id) }); }
  const place = (at: Place | undefined, on: string | undefined): V3 => { if (!on) return resolve(at); const s = props.get(on), o = at && typeof at !== 'string' ? at : [0, 0]; const b: V3 = s ? [s.pos[0], s.pos[1], s.pos[2] + PROPS[s.asset].topZ * s.scale] : resolve(on); return [b[0] + o[0], b[1] + o[1], b[2] + (o[2] ?? 0)]; };
  for (const p of sb.props) props.set(p.id, { id: p.id, asset: p.asset, pos: place(p.at, p.on), rot: qz((p.rot ?? 0) * D), scale: p.scale ?? 1, s3: [1, 1, 1], vis: !p.hidden, hold: p.heldBy ? { who: p.heldBy, hand: p.hand ?? autoHand(p.asset), t: -9, from: [0, 0, 0] } : null, mo: null, mods: [], joint: {}, run: {} });
  for (const m of sb.cast) { const c = chars.get(m.id)!; c.yaw = c.want = facing(m.facing, c); }
  const live: RenderPlan['props'] = [];
  scenes.forEach((s, i) => { const e = ENVIRONMENTS[s.environment], rr = rng(sb.seed * 7 + i + s.variant * 13); e.live.forEach((l, j) => live.push({ id: `live_${i}_${j}`, asset: l.asset, first: s.from, frames: Array.from({ length: s.to - s.from }, () => [...l.at, ...qz(l.rot * D), l.scale, l.scale, l.scale] as Tr), joints: l.part ? { [l.part]: Array.from({ length: s.to - s.from }, (_, f) => r4(((f * dt * (sb.loop ? Math.max(1, Math.round(l.speed * sb.format.duration)) / sb.format.duration : l.speed)) % 1))) } : {} }));
    e.options.forEach((alts, j) => { const o = s.variant ? alts[(s.variant - 1 + j) % alts.length] : rr.pick(alts); if (o) live.push({ id: `opt_${i}_${j}`, asset: o.asset, first: s.from, frames: Array.from({ length: s.to - s.from }, () => [...o.at, ...qz(o.rot * D), 1, 1, 1] as Tr), joints: {} }); }); });
  const evs = sb.events.map((e, i) => ({ e, i })).sort((a, b) => a.e.t - b.e.t || a.i - b.i).map(x => x.e); let ei = 0;
  const outC: RenderPlan['characters'] = sb.cast.map(m => ({ id: m.id, character: m.character, bones: Object.keys(RIGS[m.character].bones), frames: [], morphs: [], visible: [] }));
  const outP = new Map<string, RenderPlan['props'][number]>(sb.props.map(p => [p.id, { id: p.id, asset: p.asset, first: 0, frames: [], joints: Object.fromEntries(Object.keys(PROPS[p.asset].joints).map(j => [j, [] as number[]])) }]));
  const fxLive: { inst: FxInst; t0: number; dur: number; who: string | null; at: V3; foot: V3; out: RenderPlan['props'][number] }[] = []; let fxN = 0;
  const faceYaw: Record<string, number>[] = []; const boxes: Record<string, Box>[] = []; const heads: Record<string, V3>[] = [];
  const pan = (x: number) => clamp(x / 2.6, -.8, .8);
  const cue = (t: number, sound: string, gain = .7, x = 0, extra: Partial<Cue> = {}) => { if (t < sb.format.duration) cues.push({ t: r4(Math.max(0, t)), sound, gain: r4(gain), pan: r4(pan(x)), ...extra }); };

  const start = (c: Ch, ev: Extract<Ev, { kind: 'act' }>, t: number) => {
    const a = ACTIONS[ev.action], sp = CHARACTERS[c.c], target = ev.target ?? ev.prop; let to: V3 | null = null, dur = ev.dur ?? a.dur / sp.style.tempo, cyc = 0, stride = 0;
    if (a.gait && (ev.to !== undefined || ev.action === 'follow' && ev.target)) {
      to = resolve(ev.to ?? ev.target); to[2] = c.pos[2]; if (typeof ev.to === 'string' && (chars.has(ev.to) || props.has(ev.to)) || ev.to === undefined) { const d = sub(to, c.pos), L = len(d), gap = sp.radius + .5; to = L > gap ? add(c.pos, mul(d, (L - gap) / L)) : [...c.pos]; }
      const L = len(sub(to, c.pos)); dur = ev.dur ?? Math.max(.35, L / (a.gait.speed * sp.style.tempo)); stride = a.gait.stride * (.55 + sp.hipZ); cyc = clamp(Math.round(L / stride * 2) / 2, .5, Math.max(1, dur * 3)); stride = L / cyc;
      const y = yawTo(c.pos, to, 56); if (L > .05) c.want = a.gait.back ? yawTo(to, c.pos, 56) : y;
    } else if (a.gait) { cyc = Math.max(1, Math.round(dur * Math.min(2.9, 1.1 + a.gait.speed * .8))); stride = 0; }
    let approach: V3 | null = null;
    if (target && (a.reach || ['hug', 'whisper', 'offer_object', 'argue', 'apologize', 'refuse_object', 'avoid', 'help'].includes(a.id))) {
      const T = resolve(target); if (len(sub(T, c.pos)) > .05) c.want = yawTo(c.pos, T);
      const o = props.get(target), other = chars.get(target);
      if (a.reach && a.id !== 'point' && !(o?.hold)) { const d = sub([T[0], T[1], 0], [c.pos[0], c.pos[1], 0]), L = len(d), gap = sp.radius + (other ? CHARACTERS[other.c].radius + .22 : .12 + Math.min(.6, PROPS[o?.asset ?? 'box'].size[1] / 2)); if (L > gap + .04 && !(o?.mo)) { approach = add(c.pos, mul(d, (L - gap) / L)); approach[2] = c.pos[2]; if (o && o.pos[1] > .95) approach[1] = Math.min(approach[1], .95); if (L > gap + 1.6) issues.push({ level: 'warning', path: `events@${ev.t}`, message: `${c.id} slides ${r4(L - gap)}m to reach ${target}; add a walk first` }); } }
    }
    if (ev.face !== undefined) c.want = facing(ev.face, c); else if (a.id === 'slow_turn_camera' || a.id === 'fourth_wall_stare') c.want = 0;
    if (a.id === 'slow_turn_camera' || a.id === 'fourth_wall_stare') c.look = 'camera';
    const act: Act = { a, ev, t0: t, dur, from: [...c.pos], to, approach, travelled: 0, dir: [Math.sin(c.want * D), -Math.cos(c.want * D), 0], cycles: cyc, stride };
    if (a.mask === 'full') { c.fromFull = pick(c.last, false); c.full = act; if (c.upper && !a.gait) { c.fromUpper = c.last; c.upper = null; } } else { c.fromUpper = { ...c.last }; c.upper = act; }
    if (a.face && !evs.some(x => x.kind === 'express' && x.who === c.id && Math.abs(x.t - ev.t) < .3)) express(c, a.face, t);
    for (const [u, s, g] of a.sfx ?? []) cue(t + u * dur, s, g ?? .6, c.pos[0], s === 'mumble' || s === 'whisper' ? { who: c.c, dur: .5 } : {});
    if (a.gait && CHARACTERS[c.c].family !== 'floating') for (let k = .5; k <= cyc * 2; k++) cue(t + dur * (k / (cyc * 2)), 'footstep', a.id === 'march' ? .5 : a.id === 'tiptoe' ? .12 : .24, c.pos[0], { who: c.c });
  };
  const pick = (h: Chs, upper: boolean) => Object.fromEntries(Object.entries(h).filter(([k]) => /^(a[LR]|tilt)/.test(k) === upper || !upper));
  const express = (c: Ch, e: string, t: number, k = 1) => { c.exprFrom = c.expr; c.exprT = t; const x = EXPRESSIONS[e] ?? FACE0; c.exprTo = Object.fromEntries(Object.keys(FACE0).map(q => [q, x[q as keyof Face] * k])) as unknown as Face; };
  const release = (p: Pr) => { p.hold = null; };
  const moveProp = (p: Pr, ev: Extract<Ev, { kind: 'prop' }>, t: number) => {
    const m = ev.motion, mods = ['inflate', 'deflate', 'shake', 'spin', 'pop', 'appear', 'squash', 'shrink', 'open', 'close', 'run', 'stop', 'wobble', 'pulse'];
    if (mods.includes(m)) { if (m === 'run') { for (const j of Object.keys(PROPS[p.asset].joints)) if (!ev.part || ev.part === j) p.run[j] = ev.amount ?? 1; } else if (m === 'stop') p.run = {}; else p.mods.push({ ev, t0: t, dur: ev.dur ?? ({ open: .45, close: .4, shake: .8, inflate: 1.2, deflate: .9, pop: .15, appear: .35, squash: .5, shrink: .5, spin: 1, wobble: 1.2, pulse: .6 } as Record<string, number>)[m] ?? .6, from: m === 'open' || m === 'close' ? p.joint[ev.part ?? Object.keys(PROPS[p.asset].joints)[0]] ?? 0 : p.scale }); if (m === 'appear') { p.vis = true; } }
    else { if (p.hold) release(p); let to = resolve(ev.to, p.pos); if (typeof ev.to === 'string') { const c = chars.get(ev.to), o = props.get(ev.to); if (c) to = add(c.pos, [0, -.1, CHARACTERS[c.c].height * (m === 'drop_on' ? 1 : .55)]); else if (o) to = add(o.pos, [0, 0, PROPS[o.asset].topZ * o.scale]); }
      if (m === 'drop' && ev.to === undefined) to = [p.pos[0], p.pos[1], 0]; if (['rise', 'hover', 'launch'].includes(m) && ev.to === undefined) to = add(p.pos, [0, 0, ev.height ?? 1.2]);
      const L = len(sub(to, p.pos)); p.mo = { ev, t0: t, from: [...p.pos], to, rot: p.rot, dur: ev.dur ?? ({ toss: .6, drop: .75, roll: Math.max(.5, L / 1.8), slide: Math.max(.4, L / 1.6), rise: 1.2, hover: 2, launch: .8, topple: .6, hop: Math.max(.6, L / 1.1), fly: Math.max(.6, L / 1.6), drop_on: .45, spring: 1.2, bounce: 1.4, follow: 2, swing: 1.2 } as Record<string, number>)[m] ?? .8 }; }
    if (m === 'drop' || m === 'drop_on') cue(t + (p.mo?.dur ?? .5) * (m === 'drop' ? .5 : .95), 'soft_impact', .7, p.pos[0]); if (m === 'pop') cue(t, 'pop', .9, p.pos[0]); if (m === 'open') cue(t, PROPS[p.asset].joints.leaf ? 'door' : 'mechanical', .5, p.pos[0]);
    if (m === 'spring' || m === 'launch') cue(t, 'spring', .7, p.pos[0]); if (m === 'inflate') cue(t, 'inflate', .5, p.pos[0]); if (m === 'topple') cue(t + (p.mo?.dur ?? .6) * .9, 'soft_impact', .7, p.pos[0]); if (m === 'toss') cue(t, 'whoosh', .35, p.pos[0]);
  };

  for (frame = 0; frame < N; frame++) {
    const t = frame * dt;
    while (ei < evs.length && evs[ei].t <= t + 1e-6) {
      const e = evs[ei++];
      if (e.kind === 'act') { const c = chars.get(e.who); if (c && ACTIONS[e.action]) start(c, e, t); }
      else if (e.kind === 'express') { const c = chars.get(e.who); if (c) express(c, e.expression, t, e.intensity ?? 1); }
      else if (e.kind === 'look') { const c = chars.get(e.who); if (c) c.look = e.at === 'front' ? null : e.at; }
      else if (e.kind === 'place') { const c = chars.get(e.id), p = props.get(e.id); if (c && e.dur) { c.glide = { from: [...c.pos], to: resolve(e.at), t0: t, dur: e.dur }; if (e.facing !== undefined) c.want = facing(e.facing, c); } else if (c) { c.glide = null; c.pos = resolve(e.at); c.yaw = c.want = facing(e.facing, c); c.full = c.upper = null; c.last = {}; c.fromFull = {}; c.vis = true; } if (p) { p.pos = resolve(e.at); p.hold = null; p.mo = null; p.vis = true; if (typeof e.facing === 'number') p.rot = qz(e.facing * D); else p.rot = qI; } }
      else if (e.kind === 'show' || e.kind === 'hide') { const o = chars.get(e.id) ?? props.get(e.id); if (o) o.vis = e.kind === 'show'; }
      else if (e.kind === 'attach') { const p = props.get(e.prop); if (p) { p.hold = { who: e.who, hand: e.hand ?? autoHand(p.asset), t, from: [...p.pos] }; p.mo = null; p.vis = true; } }
      else if (e.kind === 'detach') { const p = props.get(e.prop); if (p) release(p); }
      else if (e.kind === 'prop') { const p = props.get(e.prop); if (p) moveProp(p, e, t); }
      else if (e.kind === 'sfx') cue(e.t, e.sound, e.gain ?? .7);
      else if (e.kind === 'say') { const c = chars.get(e.who); const d = e.dur ?? Math.max(.6, e.text.length * .065); if (c) { c.talk = { t0: t, dur: d, text: e.text }; cue(e.t, 'voice', .9, c.pos[0], { who: c.c, text: e.text, lang: e.lang ?? 'en', dur: d }); subs.push({ t: e.t, dur: d, text: e.text, who: c.c, lang: e.lang ?? 'en' }); } }
      else if (e.kind === 'fx') { const d = FX[e.fx]; if (!d) continue; const c = typeof e.at === 'string' ? chars.get(e.at) : undefined, p = typeof e.at === 'string' ? props.get(e.at) : undefined, foot = resolve(e.at), dur = e.dur ?? d.dur; if (d.sfx) cue(e.t, d.sfx, .5, foot[0]);
        for (const inst of d.make(e.amount ?? 1, rng(sb.seed + '' + fxN))) fxLive.push({ inst, t0: t, dur, who: c ? c.id : null, at: p ? add(p.pos, [0, 0, PROPS[p.asset].topZ * p.scale]) : add(foot, [0, 0, .5]), foot, out: { id: `fx_${fxN++}`, asset: inst.asset, first: frame, frames: [], joints: {} } }); }
    }
    // ---- free props
    for (const p of props.values()) {
      const m = p.mo; p.s3 = [1, 1, 1];
      if (m && !p.hold) {
        const u = clamp((t - m.t0) / m.dur), a = m.from, b = m.to, k = m.ev.motion, h = m.ev.height ?? .6;
        if (k === 'toss' || k === 'drop_on') { const g = k === 'toss' ? h : .1; p.pos = mix3(a, b, u); p.pos[2] += 4 * g * u * (1 - u); p.rot = qm(m.rot, qx(u * (m.ev.amount ?? 1) * 2 * Math.PI)); if (u >= 1) p.rot = m.rot; }
        else if (k === 'drop' || k === 'bounce') { const hh = a[2] - b[2]; p.pos = mix3(a, b, clamp(u * 1.5)); const v = u < .45 ? 1 - (u / .45) ** 2 : u < .72 ? .28 * (1 - ((u - .585) / .135) ** 2) : u < .9 ? .08 * (1 - ((u - .81) / .09) ** 2) : 0; p.pos[2] = b[2] + Math.max(k === 'bounce' ? .5 : 0, hh) * v; const s = u > .43 && u < .53 ? .78 : 1; p.s3 = [1 / Math.sqrt(s), 1 / Math.sqrt(s), s]; }
        else if (k === 'roll') { const e = ease('io', u), rad = PROPS[p.asset].size[2] / 2 * p.scale || .1; p.pos = mix3(a, b, e); const d = sub(b, a), L = len(d) * e, ax = norm(cross([0, 0, 1], d)); const q = qax(ax, L / rad); p.rot = qm(q, m.rot); const cz: V3 = [0, 0, rad]; const off = sub(cz, qr(p.rot, cz)); p.pos = add(p.pos, off); }
        else if (k === 'slide') p.pos = mix3(a, b, ease('io', u)); else if (k === 'fly') { p.pos = mix3(a, b, ease('io', u)); p.pos[2] += h * Math.sin(Math.PI * u) + .03 * Math.sin(t * 9); }
        else if (k === 'rise' || k === 'launch') p.pos = mix3(a, b, ease(k === 'rise' ? 'io' : 'out', u)); else if (k === 'hover') { p.pos = mix3(a, b, ease('io', clamp(u * 2))); p.pos[2] += .06 * Math.sin((t - m.t0) * om(5)) * Math.min(1, (1 - u) * 6); }
        else if (k === 'hop') { const n = Math.max(1, Math.round(m.dur / .38)), v = u * n % 1; p.pos = mix3(a, b, u); p.pos[2] += (m.ev.height ?? .16) * 4 * v * (1 - v); const s = 1 + .16 * Math.sin(v * 2 * Math.PI - .6) * (u < 1 ? 1 : 0); p.s3 = [1 / Math.sqrt(s), 1 / Math.sqrt(s), s]; if (len(sub(b, a)) > .1) p.rot = qz(yawTo(a, b, 75) * D); if (Object.keys(PROPS[p.asset].joints).includes('legL')) { p.joint.legL = p.joint.legR = u < 1 ? Math.sin(u * n * Math.PI) : 0; } }
        else if (k === 'topple') { const s = Math.sign(m.ev.amount ?? 1), e = ease('in', clamp(u * 1.15)), w = PROPS[p.asset].size[0] / 2 * p.scale; p.rot = qm(qy(s * 90 * D * e * (Math.abs(m.ev.amount ?? 1))), m.rot); const piv: V3 = [s * w, 0, 0]; p.pos = add(a, sub(piv, qr(qy(s * 90 * D * e * Math.abs(m.ev.amount ?? 1)), piv))); }
        else if (k === 'spring') { p.pos = [...a]; p.pos[2] += h * Math.abs(Math.sin(u * Math.PI * 3)) * (1 - u); const s = 1 + .3 * Math.cos(u * Math.PI * 6) * (1 - u); p.s3 = [1 / Math.sqrt(s), 1 / Math.sqrt(s), s]; }
        else if (k === 'swing') p.rot = qm(m.rot, qy((m.ev.amount ?? 20) * D * Math.sin(u * 4 * Math.PI) * (1 - u)));
        else if (k === 'follow' && m.ev.who) { const c = chars.get(m.ev.who); if (c) { const d = sub(p.pos, c.pos), L = len([d[0], d[1], 0]), gap = CHARACTERS[c.c].radius + .42; if (L > gap && u < 1) { const st = Math.min(L - gap, 2.4 * dt); p.pos = sub(p.pos, mul(norm([d[0], d[1], 0]), st)); p.rot = qz(yawTo(p.pos, c.pos, 75) * D); const lg = Object.keys(PROPS[p.asset].joints); if (lg.includes('legL')) p.joint.legL = p.joint.legR = Math.sin(t * 22); } } }
        if (u >= 1) { if (k !== 'follow' && k !== 'roll' && k !== 'topple' && k !== 'swing') p.pos = [...b]; if (k === 'bounce' || k === 'spring') p.pos = [...a]; p.mo = null; }
      }
      for (const md of p.mods) { const u = clamp((t - md.t0) / md.dur), k = md.ev.motion, am = md.ev.amount; if (t < md.t0) continue;
        if (k === 'inflate' || k === 'shrink' || k === 'deflate') { const g = am ?? (k === 'inflate' ? 1.8 : .4); if (t - md.t0 < md.dur + dt) p.scale = lerp(md.from, g, ease(k === 'inflate' ? 'back' : 'out', u)); }
        else if (k === 'appear') { if (u < 1) p.s3 = mul(p.s3, Math.max(.01, ease('back', u))); } else if (k === 'pop') { if (u < 1) p.s3 = mul(p.s3, 1 + .35 * u); else if (t - md.t0 < md.dur + dt * 1.5) p.vis = false; }
        else if (k === 'squash') { const s = 1 - .45 * Math.exp(-u * 4) * Math.cos(u * 14); if (u < 1) p.s3 = [p.s3[0] / Math.sqrt(s), p.s3[1] / Math.sqrt(s), p.s3[2] * s]; } else if (k === 'pulse') { if (u < 1) p.s3 = mul(p.s3, 1 + (am ?? .15) * Math.sin(u * Math.PI * 4) ** 2); }
        else if (k === 'open' || k === 'close') { for (const j of Object.keys(PROPS[p.asset].joints)) if (!md.ev.part || md.ev.part === j) if (t - md.t0 < md.dur + dt) p.joint[j] = lerp(md.from, k === 'open' ? am ?? 1 : 0, ease('io', u)); } }
      for (const [j, s] of Object.entries(p.run)) p.joint[j] = ((p.joint[j] ?? 0) + s * dt) % 1;
    }
    // ---- characters
    for (const c of chars.values()) {
      const sp = CHARACTERS[c.c], rig = RIGS[c.c].bones, S = sp.style, ch: Chs = { ...CHDEF }; const full = c.full, uT = full ? t - full.t0 : 0; let reachW = 0, still = 0, moving = 0, gaitCrouch = 0;
      const setAll = (src: Record<string, Curve>, a: Act, into: Chs) => { const T = t - a.t0, u = a.a.loop && !a.a.gait ? (a.ev.dur ? clamp(T / a.dur) : T / a.dur % 1) : clamp(T / a.dur), am = a.ev.amp ?? 1; for (const k in src) { const v = curve(src[k], u, T, a.a.hold || a.a.loop ? 1e9 : a.dur); into[k] = k === 'plant' || k === 'gnd' ? v : v * am; } };
      /* an explicit duration ends a held pose, except lying down, which needs a recovery */ const done = (a: Act) => t - a.t0 >= a.dur && !(a.a.hold && (!a.ev.dur || a.a.ch.gnd || a.a.ch.sit)) && !(a.a.loop && !a.ev.dur && !a.a.gait);
      if (full) {
        const u = clamp(uT / full.dur), a = full.a; setAll(a.ch, full, ch);
        const g = a.gait; let p = 0;
        if (g && uT < full.dur + 1e-6) {
          p = full.to ? lerp(u, ease('io', u), .45) : u; if (full.to) c.pos = mix3(full.from, full.to, p); const ph = p * full.cycles, amp = Math.min(1, uT * 8, (full.dur - uT) * 8 + .15); moving = amp; gaitCrouch = g.crouch ?? 0;
          const s = full.stride ? full.stride : .5, leg = Math.max(.12, sp.hipZ), dirS = g.back ? -1 : 1;
          for (const [k, o] of [['L', 0], ['R', .5]] as const) { const q = g.hop ? ph % 1 : (ph + o) % 1, st = q < .5; const f = st ? lerp(.25, -.25, q * 2) : lerp(-.25, .25, ease('io', q * 2 - 1)); ch[`f${k}f`] = dirS * clamp(f * s, -leg * 1.25, leg * 1.25) / leg * amp; ch[`f${k}z`] = st ? 0 : Math.sin((q * 2 - 1) * Math.PI) * g.lift * Math.min(1, .55 + .16 / leg) * amp; }
          const w = 2 * Math.PI * ph; ch.jump = (ch.jump ?? 0) + (g.hop ? Math.max(0, Math.sin(w)) : Math.abs(Math.cos(w))) * g.bob * S.bounce * amp * (g.hop ? 1 : 1.3); ch.pitch = (ch.pitch ?? 0) + g.lean * amp; ch.roll = (ch.roll ?? 0) + Math.sin(w) * 2.6 * S.roll * amp + (g.wobble ?? 0) * Math.sin(w * .7) * amp; ch.sy = (ch.sy ?? 0) + Math.sin(w) * 7 * amp;
          const ap = g.armPose ?? {}; for (const [k, sg] of [['L', 1], ['R', -1]] as const) { ch[`a${k}f`] = (ch[`a${k}f`] ?? 0) + ((ap.f ?? 0) - sg * Math.sin(w + .4) * g.arms) * amp; ch[`a${k}o`] = (ch[`a${k}o`] ?? 0) + (ap.o ?? 10) * amp; ch[`a${k}e`] = (ch[`a${k}e`] ?? 0) + (ap.e ?? 22) * amp; }
          if (sp.family === 'floating') { ch.jump = .02 * Math.sin(t * 5); ch.pitch += g.lean * .6 * amp + 5 * amp; }
          if (g.crouch) ch.sq = (ch.sq ?? 0) - g.crouch * .45 * amp;
        }
        if (full.approach) { const v = clamp(u / .4); c.pos = mix3(full.from, full.approach, ease('io', v)); if (v < 1) { const L = len(sub(full.approach, full.from)), n = Math.max(1, Math.round(L / .35)), q = v * n; for (const [k, o] of [['L', 0], ['R', .5]] as const) { const z = (q + o) % 1; ch[`f${k}z`] = z > .5 ? Math.sin((z * 2 - 1) * Math.PI) * .35 : 0; } } }
        else if (a.travel && !full.to) { const k = keys(a.travel, u) * (full.ev.amp ?? 1); c.pos = add(full.from, mul(full.dir, k)); }
        if (a.reach) reachW = keys(a.ik ?? [[0, 0]], u);
        const b = clamp(uT / (a.blend ?? .16)); if (b < 1) for (const k of new Set([...Object.keys(ch), ...Object.keys(c.fromFull)])) ch[k] = lerp(c.fromFull[k] ?? CHDEF[k] ?? 0, ch[k] ?? 0, ease('io', b));
        if (done(full)) { c.full = null; c.fromFull = {}; }
      }
      const upA = c.upper; if (upA) { const o: Chs = {}; setAll(upA.a.ch, upA, o); const T = t - upA.t0, b = clamp(T / .16); for (const k in o) { const base = /^a[LR]/.test(k) || k === 'hy' || k === 'tilt' ? 0 : ch[k] ?? 0; ch[k] = lerp(c.fromUpper[k] ?? 0, base + o[k], ease('io', b)); } if (upA.a.id !== 'point' && !Object.keys(o).some(k => k.startsWith('aL'))) { /* left arm keeps base pose */ } if (done(upA)) c.upper = null; }
      if (c.glide) { const g = c.glide, u = clamp((t - g.t0) / g.dur); c.pos = mix3(g.from, g.to, ease('io', u)); if (u >= 1) c.glide = null; }
      still = ch.still ?? 0;
      // idle life: breathing, sway, blinks
      const idle = (1 - still) * (1 - moving), br = Math.sin(t * om(2.1 * Math.PI * .55) + c.r.length + sp.voice.base); ch.sq = (ch.sq ?? 0) + .012 * S.bounce * br * idle; ch.sr = (ch.sr ?? 0) + 1.1 * S.roll * Math.sin(t * om(1.25) + sp.voice.base) * idle; for (const k of ['L', 'R']) { ch[`a${k}o`] = (ch[`a${k}o`] ?? 0) + 9 + 2 * br * idle; ch[`a${k}e`] = (ch[`a${k}e`] ?? 0) + 14; }
      c.last = { ...ch }; for (const k of ['L', 'R']) { c.last[`a${k}o`] -= 9 + 2 * br * idle; c.last[`a${k}e`] -= 14; } c.last.sq -= .012 * S.bounce * br * idle; c.last.sr -= 1.1 * S.roll * Math.sin(t * om(1.25) + sp.voice.base) * idle;
      // expression
      const eu = ease('out', clamp((t - c.exprT) / .22)); c.expr = Object.fromEntries(Object.keys(FACE0).map(k => [k, lerp(c.exprFrom[k as keyof Face], c.exprTo[k as keyof Face], eu)])) as unknown as Face; const F: Face = { ...c.expr };
      if (F.jitter) { ch.bx = (ch.bx ?? 0) + .004 * F.jitter * Math.sin(t * 57); }
      if (c.talk && t < c.talk.t0 + c.talk.dur) { const s = c.talk, i = Math.floor((t - s.t0) / s.dur * s.text.length), v = VISEMES[viseme(s.text[i] ?? 'm')]; F.open = Math.max(.05, v.open ?? 0) * (/[\s.,!?]/.test(s.text[i] ?? '') ? .15 : 1); F.wideM = v.wideM ?? F.wideM; F.narrow = v.narrow ?? 0; }
      F.open = clamp(F.open + (ch.mo ?? 0), 0, 1.25);
      let lid = ch.lid ?? 0; if (t >= c.nextBlink) { const b = (t - c.nextBlink) / dt; if (b < 1.5) lid = Math.max(lid, b < .5 ? 1 : .6); else c.nextBlink = t + 1.6 + 2.6 * c.r(); } if (still > .5) lid = ch.lid ?? 0;
      // root
      if (!(full?.to && full.a.gait)) { const T = full?.ev.target ?? full?.ev.prop; if (full && T && !full.a.gait && full.a.id === 'point') void 0; }
      c.yaw += angd(c.yaw, c.want) * (1 - Math.exp(-dt * (full?.a.id === 'slow_turn_camera' ? 2.4 : 11)));
      const H = sp.height, yaw = c.yaw + (ch.yaw ?? 0), W: Ch['W'] = {}, q0 = qz(yaw * D), sq = clamp(ch.sq ?? 0, -.62, .7), pf = 1 + (ch.puff ?? 0), sc: V3 = [pf / Math.sqrt(1 + sq), pf / Math.sqrt(1 + sq), (1 + sq) * (1 + (ch.puff ?? 0) * .35)], K = c.scale;
      // body solved in unscaled root space
      const sit = ch.sit ?? 0, hz = sp.hipZ; let bz = (ch.bz ?? 0) * H + Math.abs(ch.jump ?? 0) * H - gaitCrouch * hz * .5 * moving; if (sit) bz += sp.legs ? lerp(0, -hz * .45, sit) : 0; const hover = sp.family === 'floating' ? .05 + .03 * Math.sin(t * om(2.6)) : 0;
      const bq = qm(qx((ch.pitch ?? 0) * D), qy((ch.roll ?? 0) * D)); let bp: V3 = [(ch.bx ?? 0) * H, 0, hz + bz + hover];
      if (ch.gnd) { const rad = sp.radius * .82, up1 = qr(bq, [0, 0, H - hz - rad]), up0 = qr(bq, [0, 0, rad * .5]); const low = Math.min(up1[2] - rad, up0[2] - rad); bp = [bp[0], bp[1], lerp(bp[2], -low + (ch.bz ?? 0) * H, ch.gnd)]; }
      W.body = { p: bp, q: bq }; const chain = (n: string, par: string, rot: Q4) => { const P = W[par], off = sub(rig[n].rest, rig[par].rest); W[n] = { p: add(P.p, qr(P.q, off)), q: qm(P.q, rot) }; };
      chain('spine', 'body', qm(qm(qz((ch.sy ?? 0) * .6 * D), qx((ch.sp ?? 0) * .62 * D)), qy((ch.sr ?? 0) * .6 * D)));
      // gaze
      let gx = 0, gz = 0; const lookT = c.look ?? null; if (lookT) { let T: V3; if (Array.isArray(lookT)) T = lookT; else if (lookT === 'camera') T = [c.pos[0] * .3, -7, 1.2]; else if (lookT === 'up') T = add(c.pos, [Math.sin(c.want * D), -2, 3.4]); else if (lookT === 'down') T = add(c.pos, [0, -.7, 0]); else { const o = chars.get(lookT), p = props.get(lookT); T = o ? add(o.pos, [0, 0, CHARACTERS[o.c].eye.z * o.scale]) : p ? add(p.pos, [0, 0, PROPS[p.asset].size[2] * p.scale / 2]) : lookT === 'left' ? add(c.pos, [-3, -1.2, 1]) : lookT === 'right' ? add(c.pos, [3, -1.2, 1]) : resolve(lookT); }
        const e: V3 = add(c.pos, [0, 0, sp.eye.z * K]), d = sub(T, e), L = qr(qc(q0), d); gx = clamp(Math.atan2(L[0], -L[1]) / D, -85, 85); gz = clamp(Math.atan2(L[2], Math.hypot(L[0], L[1])) / D, -45, 50); }
      const gk = 1 - Math.exp(-dt * 14); c.lk = [lerp(c.lk[0], gx, gk), lerp(c.lk[1], gz, gk)]; const back = Math.abs(yaw) > 95, hyaw = back ? clamp(c.lk[0] * .5, -40, 40) : clamp(clamp(c.yaw + c.lk[0] * .6, -40, 40) - clamp(c.yaw, -44, 44), -42, 42), hpit = clamp(-c.lk[1] * .45, -20, 18);
      chain('head', 'spine', qm(qm(qz(((ch.hy ?? 0) + hyaw + (ch.sy ?? 0) * .4) * D), qx(clamp((ch.hp ?? 0) + F.headP + hpit + (ch.sp ?? 0) * .38, -34, 19) * D)), qy(((ch.hr ?? 0) + F.headR + (ch.sr ?? 0) * .4) * D)));
      const loc: Record<string, { l: V3; q: Q4; s: V3 }> = {}; const set = (n: string, l: V3, q: Q4, s: V3 = [1, 1, 1]) => { if (rig[n]) loc[n] = { l, q, s }; };
      const toLocal = (n: string, par: string) => { const P = W[par], off = par === 'root' ? rig[n].rest : sub(rig[n].rest, rig[par].rest); set(n, sub(qr(qc(P.q), sub(W[n].p, P.p)), off), qm(qc(P.q), W[n].q)); };
      W.root = { p: [0, 0, 0], q: qI };
      const world = (v: V3): V3 => add(c.pos, qr(q0, [v[0] * sc[0] * K, v[1] * sc[1] * K, v[2] * sc[2] * K])), unworld = (v: V3): V3 => { const d = qr(qc(q0), sub(v, c.pos)); return [d[0] / sc[0] / K, d[1] / sc[1] / K, d[2] / sc[2] / K]; };
      // limbs
      const solve = (S0: V3, T: V3, a: number, b: number, pole: V3) => { let d = sub(T, S0), L = len(d); const mx = (a + b) * 2.1; if (L > mx) { d = mul(d, mx / L); L = mx; } const st = Math.max(1, L / ((a + b) * .995)), A = a * st, B = b * st, dir = norm(d), x = clamp((A * A + L * L - B * B) / (2 * A * L || 1), -1, 1); let pl = sub(pole, mul(dir, dot(pole, dir))); if (len(pl) < 1e-3) pl = [1, 0, 0]; pl = norm(pl); const E = add(S0, add(mul(dir, A * x), mul(pl, A * Math.sqrt(Math.max(0, 1 - x * x))))); return { E, T: add(S0, d) }; };
      const headPt = (v: V3): V3 => add(W.head.p, qr(W.head.q, sub(v, rig.head.rest)));
      const act = [c.upper, c.full].find(a => a && (a.a.reach || a.a.ik)) ?? null; let handT: Partial<Record<'L' | 'R', { p: V3; w: number }>> = {};
      if (act) { const u = clamp((t - act.t0) / act.dur), w = keys(act.a.ik ?? [[0, 0]], u), id = act.a.id, tg = act.ev.target ?? act.ev.prop, fY = -(sp.radius + .08);
        if (w > .001) {
          if (id === 'facepalm') handT.R = { p: headPt([-.05, rig.eyeL.rest[1] - .13, sp.eye.z]), w }; else if (id === 'hide_face') { for (const [k, s] of [['L', 1], ['R', -1]] as const) handT[k] = { p: headPt([s * sp.eye.x, rig.eyeL.rest[1] - .13, sp.eye.z - .01]), w }; } else if (id === 'scratch_head') handT.R = { p: headPt([-.2, -.05, sp.height + .02 + .02 * Math.sin(t * 28)]), w };
          else if (id === 'put_down') { const T = unworld(place(act.ev.to ?? [c.pos[0] + act.dir[0] * .6, c.pos[1] + act.dir[1] * .6, 0], undefined)); for (const [k, s] of [['L', .1], ['R', -.1]] as const) handT[k] = { p: add(T, [s, 0, .12]), w }; }
          else if (tg) { const o = chars.get(tg), p = props.get(tg);
            if (id === 'point') { const T = unworld(o ? add(o.pos, [0, 0, CHARACTERS[o.c].headZ]) : p ? add(p.pos, [0, 0, PROPS[p.asset].size[2] / 2 * p.scale]) : resolve(tg)), S0 = add(W.spine.p, qr(W.spine.q, sub(rig.armR.rest, rig.spine.rest))), sd = T[0] > S0[0] + .15 ? 'L' : 'R', S1 = sd === 'L' ? add(W.spine.p, qr(W.spine.q, sub(rig.armL.rest, rig.spine.rest))) : S0; handT[sd] = { p: add(S1, mul(norm(sub(T, S1)), (sp.armU + sp.armF) * 1.12)), w }; if (sd === 'L') { ch.aRf = 0; ch.aRe = 14; } }
            else if (o && (id === 'high_five' || id === 'handshake' || id === 'help')) { const os = CHARACTERS[o.c], mid = mix3(c.pos, o.pos, .5), z = (sp.shoulder[1] + os.shoulder[1]) / 2 + (id === 'high_five' ? .34 : 0), T = unworld([mid[0], mid[1] - .12, z + (id === 'handshake' ? .05 * Math.sin((t - act.t0) * 16) : 0)]); handT[c.pos[0] < o.pos[0] ? 'L' : 'R'] = { p: T, w }; }
            else if (p) { const pm = PROPS[p.asset], hw = Math.min(.42, pm.size[0] / 2 * p.scale), two = pm.size[0] * p.scale > .27 || id === 'push' || id === 'pull' || id === 'catch', cp = unworld(p.pos), cz = pm.weight === 'fixed' ? clamp(sp.shoulder[1], .3, 1) : clamp(pm.size[2] * p.scale * .5, .02, sp.shoulder[1] + .1), dy = pm.weight === 'fixed' || id === 'push' ? fY : cp[1]; if (two) for (const [k, s] of [['L', 1], ['R', -1]] as const) handT[k] = { p: [cp[0] * (id === 'push' ? .3 : 1) + s * hw, dy, cp[2] + cz], w }; else handT.R = { p: [cp[0], cp[1], cp[2] + cz], w }; } }
        }
      }
      // two-handed and overhead carries drive the hands
      const held = [...props.values()].filter(p => p.hold?.who === c.id); for (const p of held) { const h = p.hold!.hand, pm = PROPS[p.asset], w = pm.size[0] / 2 * p.scale; if (h === 'both' || h === 'over') { const off = act?.a.id === 'offer_object' ? .22 : 0; const cz = h === 'over' ? H + .08 : sp.shoulder[1] * .86 - pm.size[2] * p.scale * .5, cy = h === 'over' ? 0 : -(rig.eyeL ? sp.radius * .92 : .3) - pm.size[1] * p.scale / 2 - .02 - off - (c.full?.a.id === 'offer_object' ? .16 : 0); const base: V3 = add(W.spine.p, qr(W.spine.q, sub([0, cy, Math.max(.02, cz)], rig.spine.rest))); const wp = world(base), k = ease('io', clamp((t - p.hold!.t) / .2)); p.pos = mix3(p.hold!.from, wp, p.hold!.t < 0 ? 1 : k); p.rot = qm(q0, W.spine.q); const lift = h === 'over' ? .03 : pm.size[2] * p.scale * .42; for (const [s, g] of [['L', 1], ['R', -1]] as const) handT[s] = { p: add(unworld(p.pos), qr(W.spine.q, [g * (w + .03), -.0, lift])), w: 1 }; } }
      for (const [k, sg] of [['L', 1], ['R', -1]] as const) {
        const up = `arm${k}`, fo = `fore${k}`, ha = `hand${k}`; if (!rig[up]) continue; const P = W.spine, S0 = add(P.p, qr(P.q, sub(rig[up].rest, rig.spine.rest))), a = sp.armU, b = sp.armF;
        const f = ch[`a${k}f`] ?? 0, o = ch[`a${k}o`] ?? 0, e = ch[`a${k}e`] ?? 0, inn = ch[`a${k}i`] ?? 0; const uq = qm(P.q, qm(qx(-f * D), qy(-sg * o * D))), dn: V3 = [0, 0, -1], E1 = add(S0, mul(qr(uq, dn), a)), fq = qm(uq, qm(qy(sg * inn * D), qx(-e * D))); let E = E1, T = add(E1, mul(qr(fq, dn), b));
        const ht = handT[k]; if (ht && ht.w > 0) { const tt = mix3(T, ht.p, clamp(ht.w, 0, 1.05)), s = solve(S0, tt, a, b, [sg * .8, .35, -.75]); E = mix3(E, s.E, clamp(ht.w)); T = s.T; if (ht.w < 1) { const s2 = solve(S0, T, a, b, sub(E, S0)); E = s2.E; T = s2.T; } }
        const dU = norm(sub(E, S0)), dF = norm(sub(T, E)); const uQ = qm(qfrom(qr(P.q, dn), dU), P.q), fQ = qm(qfrom(qr(uQ, dn), dF), uQ);
        W[up] = { p: S0, q: uQ }; W[fo] = { p: E, q: fQ }; W[ha] = { p: T, q: fQ }; toLocal(up, 'spine'); toLocal(fo, up); toLocal(ha, fo);
      }
      if (sp.legs) for (const [k, sg] of [['L', 1], ['R', -1]] as const) { const lg = `leg${k}`, sh = `shin${k}`, ft = `foot${k}`, B = W.body, S0 = add(B.p, qr(B.q, sub(rig[lg].rest, rig.body.rest))), fz = rig[ft].rest[2], pl = clamp(ch.plant ?? 1), leg = Math.max(.12, hz);
        const gT: V3 = [sg * sp.legs.x * (1 + (ch.fw ?? 0)) + (sit ? 0 : 0), -(ch[`f${k}f`] ?? 0) * leg - sit * (sp.legs.u + sp.legs.l) * .95, fz + (ch[`f${k}z`] ?? 0) * leg + Math.max(0, (ch.bz ?? 0) * H + Math.abs(ch.jump ?? 0) * H * (c.full?.a.gait && !c.full.a.gait.hop ? 0 : 1) - .02) * (sit ? 0 : .92)], air = add(B.p, qr(B.q, [sg * sp.legs.x * 1.2, -(ch[`f${k}f`] ?? 0) * leg * .6, fz - hz])), T = mix3(air, gT, pl), s = solve(S0, T, sp.legs.u, sp.legs.l, qr(B.q, [sg * .25, -1, 0]));
        const dn: V3 = [0, 0, -1], dU = norm(sub(s.E, S0)), dF = norm(sub(s.T, s.E)), uQ = qm(qfrom(qr(B.q, dn), dU), B.q), fQ = qm(qfrom(qr(uQ, dn), dF), uQ); W[lg] = { p: S0, q: uQ }; W[sh] = { p: s.E, q: fQ }; const lift = ch[`f${k}z`] ?? 0; W[ft] = { p: s.T, q: qslerp(B.q, qx(clamp(lift * 40, 0, 32) * D), pl) }; toLocal(lg, 'body'); toLocal(sh, lg); toLocal(ft, sh); }
      set('root', c.pos, q0, mul(sc, K)); toLocal('body', 'root'); toLocal('spine', 'body'); toLocal('head', 'spine');
      // face bones
      const ey = clamp(clamp(c.lk[0] - hyaw, -24, 24) + (ch.eyeX ?? 0) * 24, back ? -30 : -30 - clamp(yaw + hyaw + 45, -30, 0), 30), ep = clamp(-c.lk[1] * .5 + (ch.eyeY ?? 0) * 20, -24, 24), eq = qm(qz(ey * D), qx(ep * D)), es = 1 + F.wide * .75;
      for (const [k, sg] of [['L', 1], ['R', -1]] as const) { set(`eye${k}`, [0, 0, 0], eq, [es, es, es]); const ps = clamp(1 + F.pupil * .8, .45, 1.4); set(`pupil${k}`, [0, 0, 0], qI, [ps, 1, ps]); const asym = sg > 0 ? F.browAsym : 0, lu = clamp(Math.max(F.lidU - (sg > 0 ? F.browAsym * .15 : 0), lid), 0, 1), ld = clamp(F.lidD * (1 - lid * .5)); set(`lidU${k}`, [0, -.0, 0], qm(qy(-sg * F.browA * 9 * D * (lu > .05 ? 1 : 0)), qx(lu * 152 * D)), [es, es, es]); set(`lidD${k}`, [0, 0, 0], qx(-ld * 104 * D), [es, es, es]);
        set(`brow${k}`, [-sg * Math.max(0, F.browA) * .02, 0, clamp(F.browZ * .03 + asym * .045 - Math.max(0, F.browA) * .016 + F.wide * .04, -.03, .052)], qy(-sg * F.browA * 24 * D)); }
      // secondary motion on antenna / tail / cape
      const hw = world(W.head.p), acc = (hw[0] - c.prevHead[0]) / dt * (frame ? 1 : 0); c.prevHead = hw; c.exv += (-acc * 14 - c.ex) * dt * 60 - c.exv * dt * 9; c.ex = clamp(c.ex + c.exv * dt, -38, 38); set('extra', [0, 0, 0], qm(qy(c.ex * D + .07 * Math.sin(t * om(3.1) + sp.voice.base)), qz(c.c === 'sir_meow' ? .5 * Math.sin(t * om(2.2)) : 0)));
      c.W = W; const o = outC.find(x => x.id === c.id)!; o.frames.push(o.bones.flatMap(b => { const L = loc[b] ?? { l: [0, 0, 0], q: qI, s: [1, 1, 1] }, q = qn(L.q); return [...L.l, ...q, ...L.s].map(r4); }));
      o.morphs.push([F.smile, F.frown, F.open, F.wideM, F.narrow, F.smirk].map(r4)); o.visible.push(c.vis ? 1 : 0);
      const hd = world(headPt([0, 0, H])), ct = world(add(W.body.p, qr(W.body.q, [0, 0, (H - hz) * .5]))), rr = sp.radius * K * .95 * Math.max(1, sc[0]); boxes[frame] ??= {}; heads[frame] ??= {}; (faceYaw[frame] ??= {})[c.id] = yaw + hyaw; const lo = Math.min(ct[2] - (H - hz) * .5 * K - hz * K, c.pos[2] + 9); boxes[frame][c.id] = { min: [Math.min(ct[0], hd[0]) - rr, ct[1] - rr, Math.max(0, lo)], max: [Math.max(ct[0], hd[0]) + rr, ct[1] + rr, Math.max(hd[2], ct[2] + rr) + .04] }; heads[frame][c.id] = world(headPt([0, 0, (H + sp.mouth.z) / 2]));
      if (!c.vis) delete boxes[frame][c.id];
      // grabs and releases
      for (const a of [c.full, c.upper, full, upA]) if (a) { const u = (t - a.t0) / a.dur, pr = a.ev.prop ? props.get(a.ev.prop) : undefined; if (!pr) continue;
        if (a.a.grab !== undefined && !a.grabbed && u >= a.a.grab) { a.grabbed = true; pr.hold = { who: c.id, hand: a.ev.hand ?? autoHand(pr.asset), t, from: [...pr.pos] }; pr.mo = null; }
        if (a.a.release !== undefined && !a.released && u >= a.a.release && pr.hold?.who === c.id) { a.released = true; pr.hold = null; pr.rot = q0; if (a.a.id === 'throw') moveProp(pr, { t, kind: 'prop', prop: pr.id, motion: 'toss', to: a.ev.to ?? [c.pos[0] + a.dir[0] * 1.8, c.pos[1] + a.dir[1] * 1.8, 0], height: .7 }, t); else moveProp(pr, { t, kind: 'prop', prop: pr.id, motion: a.a.id === 'put_down' ? 'slide' : 'drop', to: a.a.id === 'put_down' ? a.ev.to ?? [c.pos[0] + a.dir[0] * (sp.radius + .3), c.pos[1] + a.dir[1] * (sp.radius + .3), 0] : undefined, dur: a.a.id === 'put_down' ? .16 : .5 }, t); } }
    }
    // ---- one-hand & head attachments, after poses are known
    for (const p of props.values()) {
      const h = p.hold; if (h && (h.hand === 'R' || h.hand === 'L' || h.hand === 'head')) { const c = chars.get(h.who); if (c?.W.head) { const sp = CHARACTERS[c.c], b = h.hand === 'head' ? 'head' : `hand${h.hand}`, w = c.W[b], root = c.last, sq = clamp(root.sq ?? 0, -.62, .7), sc: V3 = [1 / Math.sqrt(1 + sq), 1 / Math.sqrt(1 + sq), 1 + sq], q0 = qz((c.yaw + (root.yaw ?? 0)) * D), g = PROPS[p.asset].grip;
        const lp: V3 = h.hand === 'head' ? add(c.W.head.p, qr(c.W.head.q, sub([0, 0, sp.height - .05], RIGS[c.c].bones.head.rest))) : add(w.p, [0, -.05, -.03]); p.rot = h.hand === 'head' ? qm(q0, c.W.head.q) : qm(q0, qm(qx((root.tilt ?? 0) * D), qslerp(qI, c.W.spine.q, .7))); const wp = add(c.pos, qr(q0, [lp[0] * sc[0] * c.scale, lp[1] * sc[1] * c.scale, lp[2] * sc[2] * c.scale])); const tp = h.hand === 'head' ? wp : sub(wp, qr(p.rot, mul(g as V3, p.scale))); p.pos = mix3(h.from, tp, h.t < 0 ? 1 : ease('io', clamp((t - h.t) / .18))); } }
      const o = outP.get(p.id)!; let rq = p.rot, ps: V3 = [...p.pos]; for (const md of p.mods) { const u = (t - md.t0) / md.dur; if (u < 0 || u >= 1) continue; if (md.ev.motion === 'shake') { ps = add(ps, [Math.sin(t * 61) * .02, 0, Math.abs(Math.sin(t * 47)) * .015]); rq = qm(rq, qy(Math.sin(t * 53) * .07 * (md.ev.amount ?? 1))); } if (md.ev.motion === 'spin') rq = qm(rq, qz(ease('io', u) * 2 * Math.PI * (md.ev.amount ?? 1))); if (md.ev.motion === 'wobble') rq = qm(rq, qy(Math.sin(u * 20) * .16 * (1 - u) * (md.ev.amount ?? 1))); }
      o.frames.push(p.vis ? [...ps, ...qn(rq), ...mul(p.s3, p.scale)].map(r4) as Tr : null); for (const j in o.joints) o.joints[j].push(r4(p.joint[j] ?? 0));
      const m = PROPS[p.asset], rx = Math.max(m.size[0], m.size[1]) / 2 * p.scale; if (p.vis) (boxes[frame] ??= {})[p.id] = { min: [ps[0] - rx, ps[1] - rx, ps[2]], max: [ps[0] + rx, ps[1] + rx, ps[2] + m.topZ * p.scale] };
    }
    for (const f of fxLive) { const u = (t - f.t0) / f.dur; if (u > 1 || t < f.t0) continue; let head = f.at, foot = f.foot; if (f.who && boxes[frame][f.who]) { const b = boxes[frame][f.who], h = heads[frame][f.who]; head = [h[0], h[1] - .1, b.max[2]]; foot = chars.get(f.who)!.pos; } const s = f.inst.at(clamp(u), head, foot); while (f.out.frames.length < frame - f.out.first) f.out.frames.push(null); f.out.frames.push(s && (typeof s.s === 'number' ? s.s : s.s[2]) > .01 ? [...s.p, ...(s.q ?? qI), ...(typeof s.s === 'number' ? [s.s, s.s, s.s] : s.s)].map(r4) as Tr : null); }
  }
  if (sb.loop) { // close the loop: ease the last frames into frame 0 and flag any jump too large to hide
    const K = Math.max(2, Math.round(.42 / dt)), blend = (a: number[], b: number[], w: number) => { for (let i = 0; i < a.length; i += 10) { const q = qslerp(a.slice(i + 3, i + 7) as Q4, b.slice(i + 3, i + 7) as Q4, w); for (const k of [0, 1, 2, 7, 8, 9]) a[i + k] = r4(lerp(a[i + k], b[i + k], w)); for (let k = 0; k < 4; k++) a[i + 3 + k] = r4(q[k]); } };
    const gap = (a: number[], b: number[]) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
    for (const c of outC) { if (c.visible[N - 1] !== c.visible[0]) issues.push({ level: 'warning', path: 'loop', message: `${c.id} visibility differs across the loop point` }); else if (c.visible[0]) { const g = gap(c.frames[N - 1], c.frames[0]); if (g > .12) issues.push({ level: 'warning', path: 'loop', message: `${c.id} is ${r4(g)}m from its start position at the loop point` }); for (let f = N - K; f < N; f++) { const w = ease('io', (f - N + K + 1) / (K + .5)); blend(c.frames[f], c.frames[0], w); c.morphs[f] = c.morphs[f].map((v, i) => r4(lerp(v, c.morphs[0][i], w))); } } }
    for (const p of outP.values()) { const a = p.frames[N - 1], b = p.frames[0]; if (!a !== !b) issues.push({ level: 'warning', path: 'loop', message: `${p.id} visibility differs across the loop point` }); else if (a && b) { const g = gap(a, b); if (g > .12) issues.push({ level: 'warning', path: 'loop', message: `${p.id} is ${r4(g)}m from its start position at the loop point` }); for (let f = N - K; f < N; f++) if (p.frames[f]) { const w = ease('io', (f - N + K + 1) / (K + .5)); blend(p.frames[f]!, b, w); for (const j in p.joints) if (PROPS[p.asset].joints[j].kind !== 'spin') p.joints[j][f] = r4(lerp(p.joints[j][f], p.joints[j][0], w)); } } }
  }
  // ---- camera pass: static shots frame the union of everything their subjects do
  const cams: RenderPlan['camera'] = []; const shots = [...sb.shots].sort((a, b) => a.start - b.start);
  shots.forEach((s, si) => { const f0 = Math.round(s.start / dt), f1 = si + 1 < shots.length ? Math.round(shots[si + 1].start / dt) : N; const ids = s.focus.length ? s.focus : sb.cast.map(c => c.id); const at = (f: number): Box | null => ids.map(i => boxes[f]?.[i]).filter(b => b && Math.abs((b.min[0] + b.max[0]) / 2) < 1.85).reduce((a, b) => (a ? mixBox(a, b!) : b!), null as Box | null | undefined) ?? null;
    // robust bounds: brief excursions (an exit, a leap) must not shrink everybody else in the frame
    const all: Box[] = []; for (let f = f0; f < f1; f++) { const b = at(f); if (b) all.push(b); } const qt = (g: (b: Box) => number, q: number) => all.map(g).sort((a, b) => a - b)[Math.round((all.length - 1) * q)];
    let U: Box | null = all.length ? { min: [qt(b => b.min[0], .13), qt(b => b.min[1], .3), qt(b => b.min[2], .1)], max: [qt(b => b.max[0], .87), qt(b => b.max[1], .7), qt(b => b.max[2], .96)] } : null; const solo = ids.length === 1 && chars.has(ids[0]) && /close|zoom|medium|dolly_in/.test(s.camera), ay = solo ? clamp((faceYaw.slice(f0, f1).map(x => x?.[ids[0]] ?? 0).sort((a, b) => a - b)[(f1 - f0) >> 1] ?? 0) * .6, -30, 30) : 0; const shot = ay ? { ...s, azimuth: (s.azimuth ?? 0) + ay } : s; U ??= { min: [-1, -.3, 0], max: [1, .3, 1.2] }; let sm: Box | null = null;
    for (let f = f0; f < f1; f++) { let b = U; if (s.track || s.camera === 'tracking') { const n = at(f) ?? U; sm = sm ? { min: mix3(sm.min, n.min, .35), max: mix3(sm.max, n.max, .35) } : n; b = sm; } const c: Cam = frameShot(shot, b, (f - f0) / Math.max(1, f1 - f0 - 1), aspect); if (s.dof === false) c.dof = 0; cams[f] = { cut: f === f0 ? 1 : 0, pos: c.pos.map(r4) as V3, target: c.target.map(r4) as V3, fov: r4(c.fov), roll: c.roll, focus: r4(c.focus), dof: c.dof }; }
    for (const i of ids) for (const q of [.15, .5, .9]) { const f = Math.min(f1 - 1, Math.round(lerp(f0, f1, q))), h = heads[f]?.[i]; if (h && boxes[f]?.[i] && Math.abs(h[0]) < 2.4) { const [x, y] = project(cams[f] as Cam, h, aspect); if (Math.abs(x) > .98 || Math.abs(y) > .98) issues.push({ level: 'warning', path: `shots[${si}]`, message: `${i} face leaves frame at ${r4(f * dt)}s` }); } } });
  for (let f = 0; f < N; f++) cams[f] ??= cams[f - 1] ?? cams.find(Boolean)!;
  const P = [...outP.values(), ...live, ...fxLive.map(f => f.out)].filter(p => p.frames.some(Boolean)); const tris = Math.max(...scenes.map(s => ENVIRONMENTS[s.environment].tris)) + sb.cast.reduce((a, c) => a + RIGS[c.character].tris, 0) + P.reduce((a, p) => a + PROPS[p.asset].tris, 0);
  return { planVersion: 1, id: sb.id, title: sb.title, seed: sb.seed, fps, step, aspect: sb.format.aspect, duration: sb.format.duration, frames: N, loop: sb.loop, scenes: scenes.map(({ variant: _v, ...s }) => s), characters: outC, props: P, camera: cams, cues: cues.sort((a, b) => a.t - b.t), subtitles: subs, issues, music: sb.music ?? null, stats: { tris, drawables: P.length + sb.cast.length, complexity: r4(tris / 1e5 + N / 120) } };
}
export function autoHand(asset: string): 'R' | 'both' { const m = PROPS[asset]; return m && Math.max(m.size[0], m.size[1]) > .3 && m.weight !== 'light' || m && m.size[0] > .36 ? 'both' : 'R'; }

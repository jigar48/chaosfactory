/** Small storyboard builder. Produces plain data; blueprints use it to stage a joke. */
import { SCHEMA_VERSION, type CastMember, type Ev, type Facing, type Place, type PropRef, type Shot, type Storyboard, type Beat } from '../types.ts';
import { CHARACTERS, PROPS } from '../data.ts'; import type { Rng } from '../math.ts';
type Opt<T> = Partial<Omit<T, 't' | 'kind'>>;
export class Director {
  cast: CastMember[] = []; props: PropRef[] = []; shots: Shot[] = []; ev: Ev[] = []; beats: Beat[] = []; mood: NonNullable<Storyboard['music']>['mood'] = 'sneaky'; scenes: Storyboard['scenes'];
  env: string; r: Rng;
  constructor(env: string, r: Rng, scene: Partial<Storyboard['scenes'][0]> = {}) { this.env = env; this.r = r; this.scenes = [{ start: 0, environment: env, palette: Math.floor(r() * 3), variant: 1 + Math.floor(r() * 3), ...scene }]; }
  C(id: string, at: Place, facing: Facing = 0, expression = 'neutral', o: Partial<CastMember> = {}) { this.cast.push({ id, character: id, at, facing, expression, ...o }); return this; }
  P(id: string, asset: string, at?: Place, o: Partial<PropRef> = {}) { this.props.push({ id, asset, ...(at !== undefined ? { at } : {}), ...o }); return this; }
  S(start: number, camera: string, focus: string[], o: Partial<Shot> = {}) { this.shots.push({ start, dur: 0, camera, focus, ...o }); return this; }
  A(t: number, who: string, action: string, o: Opt<Extract<Ev, { kind: 'act' }>> = {}) { this.ev.push({ t, kind: 'act', who, action, ...o } as Ev); return this; }
  X(t: number, who: string | string[], expression: string, intensity?: number) { for (const w of [who].flat()) this.ev.push({ t, kind: 'express', who: w, expression, ...(intensity ? { intensity } : {}) }); return this; }
  L(t: number, who: string | string[], at: string | [number, number, number]) { for (const w of [who].flat()) this.ev.push({ t, kind: 'look', who: w, at }); return this; }
  M(t: number, prop: string, motion: string, o: Opt<Extract<Ev, { kind: 'prop' }>> = {}) { this.ev.push({ t, kind: 'prop', prop, motion, ...o } as Ev); return this; }
  F(t: number, fx: string, at: Place, o: { dur?: number; amount?: number } = {}) { this.ev.push({ t, kind: 'fx', fx, at, ...o }); return this; }
  N(t: number, sound: string, gain = .7) { this.ev.push({ t, kind: 'sfx', sound, gain }); return this; }
  G(t: number, prop: string, who: string, hand?: 'L' | 'R' | 'both' | 'over' | 'head') { this.ev.push({ t, kind: 'attach', prop, who, ...(hand ? { hand } : {}) }); return this; }
  U(t: number, prop: string) { this.ev.push({ t, kind: 'detach', prop }); return this; }
  At(t: number, id: string, at: Place, facing?: Facing, dur?: number) { this.ev.push({ t, kind: 'place', id, at, ...(facing !== undefined ? { facing } : {}), ...(dur ? { dur } : {}) }); return this; }
  V(t: number, id: string, show: boolean) { this.ev.push({ t, kind: show ? 'show' : 'hide', id }); return this; }
  Say(t: number, who: string, text: string, dur?: number, lang?: 'en' | 'hi' | 'gu') { this.ev.push({ t, kind: 'say', who, text, ...(dur ? { dur } : {}), ...(lang ? { lang } : {}) }); return this; }
  B(t: number, name: Beat['name']) { this.beats.push({ t, name }); return this; }
  music(m: typeof this.mood) { this.mood = m; return this; }
  h(id: string) { return CHARACTERS[id].height; } rad(id: string) { return CHARACTERS[id].radius; } top(asset: string) { return PROPS[asset].topZ; }
  end(m: { id: string; title: string; premise: string; category: string; structure: string; duration: number; seed: number; loop?: boolean; blueprint?: string; aspect?: Storyboard['format']['aspect'] }): Storyboard {
    const s = [...this.shots].sort((a, b) => a.start - b.start); s.forEach((x, i) => { x.dur = Math.round(((s[i + 1]?.start ?? m.duration) - x.start) * 1000) / 1000; });
    return { schemaVersion: SCHEMA_VERSION, id: m.id, title: m.title, premise: m.premise, category: m.category, structure: m.structure, audience: 'everyone', format: { aspect: m.aspect ?? '4:5', fps: 24, step: 2, duration: m.duration }, seed: m.seed, loop: !!m.loop, scenes: this.scenes, cast: this.cast, props: this.props, shots: s, events: this.ev.sort((a, b) => a.t - b.t), beats: this.beats, music: { mood: this.mood }, subtitles: false, meta: { mode: 'deterministic', blueprint: m.blueprint } };
  }
}

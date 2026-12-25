/** Creative layer entry points. All functions are pure apart from provider calls in providers.ts. */
import { ACTIONS } from './actions.ts'; import { CAMERAS } from './camera.ts'; import { CHARACTERS, ENVIRONMENTS, LIGHTING, PROPS } from './data.ts'; import { EXPRESSIONS } from './expressions.ts'; import { FX } from './fx.ts'; import { SOUNDS } from './audio.ts';
import { compile } from './compile.ts'; import { validate } from './validate.ts'; import { CATEGORIES, STRUCTURES } from './types.ts'; import { BLUEPRINTS } from './comedy/blueprints.ts';
import { candidates, launchSet, matched } from './comedy/generate.ts'; import { critique, revise } from './comedy/critic.ts'; import { fingerprint, compare, type Print } from './comedy/originality.ts';
export function registry() { return { characters: CHARACTERS, environments: Object.fromEntries(Object.entries(ENVIRONMENTS).map(([k, e]) => [k, { name: e.name, category: e.category, lighting: e.lighting, anchors: e.anchors, tris: e.tris }])), props: PROPS, actions: Object.fromEntries(Object.values(ACTIONS).map(a => [a.id, { category: (a as any).category, dur: a.dur, params: a.params, pre: a.pre, families: a.families, loop: !!a.loop }])), expressions: Object.keys(EXPRESSIONS), cameras: Object.keys(CAMERAS), lighting: Object.keys(LIGHTING), fx: Object.keys(FX), sounds: Object.keys(SOUNDS), categories: CATEGORIES, structures: STRUCTURES, blueprints: BLUEPRINTS.map(b => ({ id: b.id, structure: b.structure, category: b.category, roles: b.roles, envs: b.envs, slots: b.slots ?? {}, titles: b.titles, loop: !!b.loop })) }; }
/** Produce scored, validated, compiled-checked candidates and pick a winner. */
export function direct(o: { prompt?: string; seed: number; count?: number; character?: string; environment?: string; category?: string; loop?: boolean; aspect?: any; history?: Print[]; threshold?: number }) {
  const hist = o.history ?? []; const list = candidates(o).map(sb => { const r = revise(sb, 2), fp = fingerprint(r.storyboard), orig = compare(fp, hist, o.threshold); return { ...r, fingerprint: fp, originality: orig, match: matched(o.prompt ?? '', r.storyboard), total: Math.round((r.critique.score * .8 + orig.score * 20) * 10) / 10 }; });
  list.sort((a, b) => b.total + 10 * b.match - a.total - 10 * a.match); const usable = list.filter(x => x.critique.pass && x.originality.accepted);
  return { mode: 'deterministic', candidates: list, winner: usable[0] ?? null };
}
export async function command(cmd: string, a: string[], read: (p: string) => any): Promise<unknown> {
  switch (cmd) {
    case 'registry': return registry();
    case 'launch': return launchSet().map(x => { const v = validate(x.storyboard), p = v.ok ? compile(v.storyboard) : null; return { ...x, ok: v.ok, issues: [...v.issues, ...(p?.issues ?? [])], critique: v.ok ? critique(v.storyboard) : null, fingerprint: v.ok ? fingerprint(v.storyboard) : null }; });
    case 'direct': return direct(read(a[0]));
    case 'critique': { const v = validate(read(a[0])); return v.ok ? { ok: true, critique: critique(v.storyboard), fingerprint: fingerprint(v.storyboard) } : v; }
    case 'sheet': { const { fromSheet } = await import('./comedy/beatsheet.ts'), r = read(a[0]); try { const v = validate(fromSheet(r.sheet, { seed: r.seed ?? 1, id: r.id, aspect: r.aspect, mode: 'authored' })); return v.ok ? { ok: true, storyboard: v.storyboard, issues: v.issues, critique: critique(v.storyboard) } : v; } catch (e) { return { ok: false, issues: [{ level: 'error', path: 'sheet', message: (e as Error).message }] }; } }
    case 'live': { const m = await import('./comedy/providers.ts'); return m.generateLive(read(a[0])); }
    case 'providers': { const m = await import('./comedy/providers.ts'); return m.availability(); }
    default: throw new Error(`unknown command: ${cmd}`);
  }
}

// storyboard that shows every expression on a given character, one per half second
import { EXPRESSIONS } from '../engine/core/expressions.ts'; import { writeFileSync } from 'node:fs';
const [,, out, ...ids] = process.argv; const ex = Object.keys(EXPRESSIONS), cast = ids.map((c, i) => ({ id: c, character: c, at: [(i - (ids.length - 1) / 2) * .95, 0], facing: 0 }));
writeFileSync(out, JSON.stringify({ schemaVersion: '1.1.0', id: 'expr', title: 'Expressions', premise: 'test', category: 'Absurd comedy', structure: 'rule_of_three', audience: 'everyone', format: { aspect: '1:1', fps: 24, step: 2, duration: ex.length / 2 }, seed: 1, loop: false, scenes: [{ start: 0, environment: 'living_room', lighting: 'soft_studio' }], cast, props: [], shots: [{ start: 0, camera: 'close_up', focus: ids }], events: ex.flatMap((e, i) => ids.map(who => ({ t: i / 2, kind: 'express', who, expression: e }))), beats: [] }));
console.log(ex.map((_, i) => i * 6 + 5).join(','));

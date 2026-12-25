export type V3 = [number, number, number];
export type Q4 = [number, number, number, number]; // w,x,y,z (Blender order)
export const D = Math.PI / 180;
export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const mul = (a: V3, k: number): V3 => [a[0] * k, a[1] * k, a[2] * k];
export const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const len = (a: V3) => Math.hypot(...a);
export const norm = (a: V3): V3 => mul(a, 1 / (len(a) || 1e-9));
export const mix3 = (a: V3, b: V3, t: number): V3 => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
export const qI: Q4 = [1, 0, 0, 0];
export const qax = (ax: V3, a: number): Q4 => { const s = Math.sin(a / 2); return [Math.cos(a / 2), ax[0] * s, ax[1] * s, ax[2] * s]; };
export const qx = (a: number) => qax([1, 0, 0], a), qy = (a: number) => qax([0, 1, 0], a), qz = (a: number) => qax([0, 0, 1], a);
export const qm = (a: Q4, b: Q4): Q4 => [
  a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3], a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
  a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1], a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0]];
export const qc = (q: Q4): Q4 => [q[0], -q[1], -q[2], -q[3]];
export const qr = (q: Q4, v: V3): V3 => { const u: V3 = [q[1], q[2], q[3]], t = mul(cross(u, v), 2); return add(add(v, mul(t, q[0])), cross(u, t)); };
export const qn = (q: Q4): Q4 => { const l = Math.hypot(...q) || 1; return [q[0] / l, q[1] / l, q[2] / l, q[3] / l]; };
export const qslerp = (a: Q4, b: Q4, t: number): Q4 => { const s = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3] < 0 ? -1 : 1; return qn([0, 1, 2, 3].map(i => lerp(a[i], b[i] * s, t)) as Q4); };
/** shortest rotation taking unit a to unit b */
export const qfrom = (a: V3, b: V3): Q4 => { const d = dot(a, b); if (d < -0.9999) return qax([1, 0, 0], Math.PI); return qn([1 + d, ...cross(a, b)] as Q4); };
export const EASE: Record<string, (t: number) => number> = {
  lin: t => t, io: t => t * t * (3 - 2 * t), in: t => t * t * t, out: t => 1 - (1 - t) ** 3, hold: () => 0, snap: t => (t < 0.999 ? 1 - (1 - t) ** 6 : 1),
  back: t => { const c = 1.9; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2; },
  el: t => (t <= 0 ? 0 : t >= 1 ? 1 : 1 + 2 ** (-8 * t) * Math.sin((t * 8 - 0.75) * (2 * Math.PI) / 3)),
};
export const ease = (e: string | undefined, t: number) => (EASE[e ?? 'io'] ?? EASE.io)(clamp(t));
export type Key = [number, number, string?];
export const keys = (k: Key[], t: number): number => {
  if (t <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) if (t <= k[i][0]) return lerp(k[i - 1][1], k[i][1], ease(k[i][2], (t - k[i - 1][0]) / (k[i][0] - k[i - 1][0] || 1e-9)));
  return k[k.length - 1][1];
};
/** deterministic PRNG */
export const rng = (seed: number | string) => {
  let h = 2166136261; for (const c of String(seed)) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  const f = () => { h = (h + 0x6d2b79f5) | 0; let t = Math.imul(h ^ (h >>> 15), 1 | h); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  return Object.assign(f, { pick: <T>(a: readonly T[]): T => a[Math.floor(f() * a.length)], range: (a: number, b: number) => a + (b - a) * f(), shuffle: <T>(a: readonly T[]): T[] => { const r = [...a]; for (let i = r.length - 1; i > 0; i--) { const j = Math.floor(f() * (i + 1)); [r[i], r[j]] = [r[j], r[i]]; } return r; } });
};
export type Rng = ReturnType<typeof rng>;

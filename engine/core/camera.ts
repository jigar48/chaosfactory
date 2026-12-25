import { add, clamp, D, ease, lerp, mix3, mul, norm, sub, cross, dot, len, type V3 } from './math.ts';
import type { Shot } from './types.ts';
export interface Cam { pos: V3; target: V3; fov: number; roll: number; focus: number; dof: number }
interface Preset { z: [number, number]; margin: number; el: number; az: number; fov: number; push?: [number, number]; orbit?: [number, number]; e?: string; lift?: number; roll?: number; track?: boolean; pan?: [number, number]; dof?: number; one?: boolean; minW?: number }
/** z = visible slice of the subject's height; push = distance multiplier over the shot */
export const CAMERAS: Record<string, Preset> = {
  wide: { z: [0, 1.15], margin: 1.16, el: 9, az: 0, fov: 30, minW: 2.2, push: [1.03, 1] }, medium: { z: [.05, 1.08], margin: 1.16, el: 6, az: -8, fov: 27, push: [1.02, .98] },
  close_up: { z: [.38, 1.1], margin: 1.12, el: 3, az: -9, fov: 24, dof: 1, push: [1.03, .97], one: true }, extreme_close_up: { z: [.55, 1.0], margin: .92, el: 2, az: -4, fov: 22, dof: 1.3, push: [1.02, .95], one: true },
  over_shoulder: { z: [.1, 1.2], margin: 1.4, el: 9, az: 34, fov: 27, dof: .8 }, low_angle: { z: [0, 1.15], margin: 1.2, el: -5, az: -12, fov: 34, push: [1.05, .97] }, high_angle: { z: [0, 1.1], margin: 1.4, el: 33, az: 8, fov: 30, push: [1, 1.05] },
  tracking: { z: [0, 1.15], margin: 1.22, el: 7, az: 0, fov: 28, track: true }, dolly_in: { z: [.1, 1.1], margin: 1.1, el: 5, az: -5, fov: 28, push: [1.55, 1], e: 'io', dof: .7 }, dolly_out: { z: [.1, 1.12], margin: 1.15, el: 6, az: 0, fov: 28, push: [.8, 1.7], e: 'io' },
  orbit: { z: [0, 1.12], margin: 1.15, el: 8, az: 0, fov: 28, orbit: [-26, 24] }, whip_pan: { z: [.05, 1.1], margin: 1.2, el: 5, az: 0, fov: 28, pan: [-1.6, 0], e: 'out' }, sudden_zoom: { z: [.3, 1.08], margin: 1, el: 3, az: 0, fov: 26, push: [2.1, 1], e: 'snap', dof: .8, one: true },
  static: { z: [0, 1.15], margin: 1.1, el: 7, az: 0, fov: 28, minW: 1.6 }, pov: { z: [.1, 1.05], margin: 1.15, el: 1, az: 0, fov: 42 }, reveal: { z: [0, 1.15], margin: 1.12, el: 8, az: 0, fov: 28, push: [.62, 1.12], e: 'io', lift: .3 },
};
export interface Box { min: V3; max: V3 }
export function frameShot(shot: Shot, box: Box, p: number, aspect: number): Cam {
  const c = CAMERAS[shot.camera] ?? CAMERAS.medium, h = box.max[2] - box.min[2];
  const z0 = box.min[2] + h * c.z[0], z1 = box.min[2] + h * c.z[1], e = ease(c.e ?? 'lin', p), fov = c.fov;
  let w = Math.max(box.max[0] - box.min[0], c.minW ?? 0) * 1.06; const vh = z1 - z0, m = c.margin / (shot.zoom ?? 1), tv = Math.tan(fov * D / 2);
  const dist = Math.max(vh * m / 2 / tv, w * (m * .93) / 2 / (tv * aspect), 1.5) * lerp(...(c.push ?? [1, 1]), e) + (box.max[1] - box.min[1]) / 2;
  const az = (c.az + (shot.azimuth ?? 0) + (c.orbit ? lerp(...c.orbit, p) : 0)) * D, el = c.el * D;
  const cx = (box.min[0] + box.max[0]) / 2 + (c.pan ? lerp(...c.pan, ease('out', clamp(p * 3))) : 0);
  // sit the subject slightly below centre on tall formats so captions and headroom both work
  const lift = aspect < .8 ? clamp(tv * dist * .14, 0, .55) : tv * dist * .05;
  const target: V3 = [cx, (box.min[1] + box.max[1]) / 2, (z0 + z1) / 2 + lift * (c.z[0] < .3 ? 1 : .4)];
  const pos: V3 = [target[0] + Math.sin(az) * Math.cos(el) * dist, target[1] - Math.cos(az) * Math.cos(el) * dist, Math.max(.16, target[2] + Math.sin(el) * dist)];
  return { pos, target, fov, roll: c.roll ?? 0, focus: len(sub(target, pos)), dof: c.dof ?? .35 };
}
/** normalised device coords; |x|,|y| <= 1 is inside frame */
export function project(cam: Cam, p: V3, aspect: number): [number, number, number] {
  const f = norm(sub(cam.target, cam.pos)), r = norm(cross(f, [0, 0, 1])), u = cross(r, f), d = sub(p, cam.pos), z = dot(d, f), t = Math.tan(cam.fov * D / 2);
  return [dot(d, r) / (z * t * aspect), dot(d, u) / (z * t), z];
}
export const mixBox = (a: Box, b: Box): Box => ({ min: a.min.map((v, i) => Math.min(v, b.min[i])) as V3, max: a.max.map((v, i) => Math.max(v, b.max[i])) as V3 });
void add; void mix3; void mul;

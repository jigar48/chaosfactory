import characters from '../data/characters.json' with { type: 'json' };
import rigs from '../data/rigs.json' with { type: 'json' };
import props from '../data/props.json' with { type: 'json' };
import environments from '../data/environments.json' with { type: 'json' };
import type { V3 } from './math.ts';
export interface CharSpec { name: string; tag: string; family: string; height: number; hipZ: number; spineZ: number; headZ: number; shoulder: number[]; armU: number; armF: number; legs: { x: number; u: number; l: number } | null; eye: { x: number; z: number; r: number }; mouth: { z: number; w: number }; radius: number; color: string; accent: string; personality: string; strengths: string[]; weaknesses: string[]; flaw: string; signature: string; signatureAction: string; style: { tempo: number; bounce: number; roll: number; snap: number }; voice: { base: number; wave: string; rate: number; pitch: number }; relationships: Record<string, string> }
export interface PropMeta { id: string; category: string; weight: string; movable: boolean; holdable: boolean; breakable: boolean; collision: string; size: number[]; min: number[]; max: number[]; grip: number[]; topZ: number; joints: Record<string, { pivot: number[]; kind: string; axis: string; amt: number }>; actions: string[]; tris: number; glb: string }
export interface EnvMeta { id: string; name: string; category: string; lighting: string; sky: string; anchors: Record<string, V3>; nav: { x: number[]; y: number[] }; live: { asset: string; at: V3; rot: number; scale: number; part: string | null; speed: number }[]; options: ({ asset: string; at: V3; rot: number } | null)[][]; palettes: Record<string, string[]>; tris: number; glb: string }
export const CHARACTERS = characters as unknown as Record<string, CharSpec>;
export const RIGS = rigs as unknown as Record<string, { bones: Record<string, { parent: string | null; rest: V3 }>; glb: string; tris: number }>;
export const PROPS = props as unknown as Record<string, PropMeta>;
export const ENVIRONMENTS = environments as unknown as Record<string, EnvMeta>;
export const LIGHTING: Record<string, { key: [string, number, V3, number]; fill: [string, number, V3, number]; rim: [string, number, V3, number]; sky: number; exposure: number }> = {
  // [colour, watts, position, size]
  warm_indoor: { key: ['#FFE3B8', 330, [-2.6, -3.6, 4.6], 2.2], fill: ['#BFD6FF', 110, [3.4, -3.8, 2.6], 3], rim: ['#FFC98A', 74, [2.4, .9, 4.2], 1.5], sky: .55, exposure: 1 },
  bright_daytime: { key: ['#FFF4DC', 430, [-3, -3.4, 5.4], 1.6], fill: ['#BFE3FF', 150, [3.6, -4, 2.6], 3], rim: ['#FFFFFF', 68, [2.6, .9, 4.4], 1.6], sky: .8, exposure: 1 },
  soft_studio: { key: ['#FFFFFF', 300, [-2.6, -4, 4.4], 3.4], fill: ['#FFFFFF', 160, [3, -4, 3], 3.4], rim: ['#FFFFFF', 62, [2, .9, 4.2], 2], sky: .7, exposure: 1 },
  dramatic_spotlight: { key: ['#FFE9C4', 520, [-.6, -2.2, 5.6], .7], fill: ['#5B6BD6', 45, [3.4, -3.6, 2.4], 3], rim: ['#FF9F6B', 105, [2.4, .9, 3.8], 1.2], sky: .14, exposure: 1 },
  office_lighting: { key: ['#F6FAFF', 340, [-1.8, -3, 5.2], 3], fill: ['#DCE8FF', 150, [3.2, -4, 2.8], 3], rim: ['#FFFFFF', 62, [2.4, .9, 4.4], 2], sky: .7, exposure: 1 },
  cozy_evening: { key: ['#FFC987', 330, [-2.8, -3.2, 4.2], 1.8], fill: ['#8FA5F2', 110, [3.4, -3.8, 2.6], 3], rim: ['#FF9E66', 105, [2.4, .9, 3.8], 1.4], sky: .36, exposure: 1 },
  night: { key: ['#9DB4FF', 240, [-2.8, -3, 5], 1.6], fill: ['#5661C9', 90, [3.4, -3.8, 2.6], 3], rim: ['#BFD0FF', 130, [2.4, .9, 4.2], 1.2], sky: .16, exposure: 1 },
  laboratory_lighting: { key: ['#EFFFFC', 340, [-2.2, -3.2, 5], 2.4], fill: ['#A8F0E4', 140, [3.4, -3.8, 2.6], 3], rim: ['#7DF0DC', 93, [2.4, .9, 4.0], 1.6], sky: .6, exposure: 1 },
  space_environment: { key: ['#FFEFE0', 380, [-3, -3, 4.8], 1.3], fill: ['#8F7BFF', 150, [3.6, -3.8, 2.4], 3], rim: ['#5FE0F0', 143, [2.4, .9, 4.0], 1.2], sky: .3, exposure: 1 },
  haunted_comedy: { key: ['#C9B6FF', 290, [-2.8, -3, 4.6], 1.4], fill: ['#5FD1B0', 100, [3.4, -3.8, 1.8], 3], rim: ['#FF9A4D', 136, [2.4, .9, 3.6], 1.2], sky: .22, exposure: 1 },
};

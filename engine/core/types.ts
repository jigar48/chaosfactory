/** Canonical storyboard contract v1. Declarative data only: nothing here is ever executed. */
import type { V3 } from './math.ts';
export const SCHEMA_VERSION = '1.1.0';
export type Place = string | [number, number] | V3;            // anchor, entity id, or coordinates
export type Facing = number | string;                           // degrees, 'camera'|'left'|'right'|'back', or entity id
export interface CastMember { id: string; character: string; at: Place; facing?: Facing; expression?: string; scale?: number; hidden?: boolean }
export interface PropRef { id: string; asset: string; at?: Place; on?: string; rot?: number; scale?: number; hidden?: boolean; heldBy?: string; hand?: 'L' | 'R' | 'both' | 'over' | 'head' }
export interface Scene { start: number; environment: string; lighting?: string; palette?: number; variant?: number }
export interface Shot { start: number; dur: number; camera: string; focus: string[]; zoom?: number; azimuth?: number; track?: boolean; dof?: boolean }
export type Ev =
  | { t: number; kind: 'act'; who: string; action: string; dur?: number; to?: Place; target?: string; prop?: string; hand?: 'L' | 'R' | 'both' | 'over'; amp?: number; face?: Facing }
  | { t: number; kind: 'express'; who: string; expression: string; intensity?: number }
  | { t: number; kind: 'look'; who: string; at: string | V3 }
  | { t: number; kind: 'place'; id: string; at: Place; facing?: Facing; dur?: number }
  | { t: number; kind: 'show' | 'hide'; id: string }
  | { t: number; kind: 'attach'; prop: string; who: string; hand?: 'L' | 'R' | 'both' | 'over' | 'head' }
  | { t: number; kind: 'detach'; prop: string }
  | { t: number; kind: 'prop'; prop: string; motion: string; dur?: number; to?: Place; amount?: number; height?: number; part?: string; who?: string }
  | { t: number; kind: 'fx'; fx: string; at: Place; dur?: number; amount?: number }
  | { t: number; kind: 'sfx'; sound: string; gain?: number }
  | { t: number; kind: 'say'; who: string; text: string; lang?: 'en' | 'hi' | 'gu'; dur?: number };
export interface Beat { t: number; name: 'hook' | 'setup' | 'escalation' | 'reveal' | 'punchline' | 'reaction' | 'callback' | 'silence' | 'loop' }
export interface Storyboard {
  schemaVersion: string; id: string; title: string; premise: string; category: string; structure: string; audience: 'everyone';
  format: { aspect: '9:16' | '16:9' | '1:1' | '4:5'; fps: 24 | 25 | 30 | 60; step: 1 | 2; duration: number };
  seed: number; loop: boolean; scenes: Scene[]; cast: CastMember[]; props: PropRef[]; shots: Shot[]; events: Ev[]; beats: Beat[];
  music?: { mood: 'sneaky' | 'bouncy' | 'grand' | 'calm' | 'tense' | 'none'; from?: number; to?: number }; subtitles?: boolean;
  meta?: { description?: string; hashtags?: string[]; mode?: 'deterministic' | 'live' | 'authored'; blueprint?: string; provider?: string };
}
export interface Issue { level: 'error' | 'warning' | 'repaired'; path: string; message: string }
export const CATEGORIES = ['Silent visual comedy', 'Relatable everyday comedy', 'Office comedy', 'Technology comedy', 'Indian family comedy', 'Animal-inspired comedy', 'Object comedy', 'Science comedy', 'Absurd comedy', 'Harmless slapstick', 'Social misunderstandings', 'Parenting-inspired comedy', 'Food comedy', 'Travel comedy', 'Workplace comedy', 'Character rivalry', 'Unexpected inventions', 'Fantasy comedy', 'Loop-based comedy'];
export const STRUCTURES = ['rule_of_three', 'expectation_reversal', 'literal_interpretation', 'escalating_misunderstanding', 'role_reversal', 'dramatic_irony', 'visual_contradiction', 'delayed_reaction', 'callback', 'absurd_logic', 'false_victory', 'unexpected_competence', 'unnecessary_complexity', 'overconfidence', 'object_rebellion', 'character_contrast', 'physical_comedy', 'seamless_loop'];

/** One clock for picture and sound. Audio is synthesised by the same mixer the final render uses. */
import { compile, type RenderPlan } from '@core/compile.ts'; import { mixdown, SR } from '@core/audio.ts'; import { ENVIRONMENTS } from '@core/data.ts'; import type { Storyboard } from '@core/types.ts';
export class Player {
  plan: RenderPlan; sb: Storyboard; t = 0; playing = false; muted = false; loop = false; private ctx: AudioContext | null = null; private src: AudioBufferSourceNode | null = null; private buf: AudioBuffer | null = null; private t0 = 0; private from = 0; private subs = new Set<() => void>(); tap: MediaStreamAudioDestinationNode | null = null;
  constructor(sb: Storyboard) { this.sb = sb; this.plan = compile(sb); this.loop = sb.loop; }
  on(f: () => void) { this.subs.add(f); return () => { this.subs.delete(f); }; } private tell() { this.subs.forEach(f => f()); }
  private now() { return this.ctx ? this.ctx.currentTime : performance.now() / 1000; }
  audio() { const C = (globalThis as any).AudioContext; if (!C) return null; this.ctx ??= new C({ sampleRate: SR }) as AudioContext; if (!this.buf) { const [l, r] = mixdown(this.plan, this.sb.beats, ENVIRONMENTS[this.sb.scenes[0].environment].category); this.buf = this.ctx.createBuffer(2, l.length, SR); this.buf.copyToChannel(l as any, 0); this.buf.copyToChannel(r as any, 1); } return this.ctx; }
  async play(record = false) { this.halt(); if (this.t >= this.plan.duration - .05) this.t = 0; const c = this.audio(); if (c) { await c.resume(); this.src = c.createBufferSource(); this.src.buffer = this.buf; const g = c.createGain(); g.gain.value = this.muted ? 0 : 1; this.src.connect(g).connect(c.destination); if (record) { this.tap = c.createMediaStreamDestination(); this.src.connect(this.tap); } this.src.start(0, this.t); } this.from = this.t; this.t0 = this.now(); this.playing = true; this.tell(); }
  private halt() { try { this.src?.stop(); } catch { /* already stopped */ } this.src = null; } pause() { this.tick(); this.playing = false; this.halt(); this.tell(); }
  seek(t: number) { const p = this.playing; if (p) this.pause(); this.t = Math.max(0, Math.min(this.plan.duration - .001, t)); if (p) void this.play(); else this.tell(); }
  mute(m: boolean) { this.muted = m; if (this.playing) this.seek(this.t); this.tell(); }
  tick() { if (!this.playing) return this.t; this.t = this.from + this.now() - this.t0; if (this.t >= this.plan.duration) { this.t = 0; this.playing = false; this.halt(); if (this.loop) void this.play(); else { this.t = this.plan.duration - .001; this.tell(); } } return this.t; }
  close() { this.playing = false; this.halt(); void this.ctx?.close(); this.ctx = null; this.subs.clear(); }
}

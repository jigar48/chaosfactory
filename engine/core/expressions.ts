/** Facial states. lids 0..1 closed · browA + = angry · browZ + = raised · mouth weights 0..1 */
export interface Face { lidU: number; lidD: number; wide: number; pupil: number; browZ: number; browA: number; browAsym: number; smile: number; frown: number; open: number; wideM: number; narrow: number; smirk: number; headP: number; headR: number; jitter: number }
export const FACE0: Face = { lidU: 0, lidD: 0, wide: 0, pupil: 0, browZ: 0, browA: 0, browAsym: 0, smile: 0, frown: 0, open: 0, wideM: 0, narrow: 0, smirk: 0, headP: 0, headR: 0, jitter: 0 };
const f = (o: Partial<Face>): Face => ({ ...FACE0, ...o });
export const EXPRESSIONS: Record<string, Face> = {
  neutral: f({ smile: .35, lidU: .08 }), happy: f({ smile: 1, open: .25, lidD: .28, browZ: .3 }), excited: f({ smile: 1, open: .85, wide: .16, browZ: .8, wideM: .3 }),
  proud: f({ smile: .9, lidU: .38, browZ: .55, headP: -9, wideM: .2 }), confused: f({ browAsym: .9, frown: .35, smirk: -.3, headR: 11, narrow: .35 }), suspicious: f({ lidU: .48, lidD: .34, browA: .45, browAsym: .35, frown: .3, narrow: .2 }),
  surprised: f({ wide: .2, browZ: 1, open: .55, narrow: .75, pupil: -.15 }), shocked: f({ wide: .34, browZ: 1.3, open: 1.05, narrow: .25, pupil: -.45, headP: -5 }), frustrated: f({ lidU: .25, browA: .7, frown: .8, wideM: .4, lidD: .2 }),
  angry: f({ browA: 1.15, browZ: -.45, lidU: .28, frown: 1, wideM: .3, open: .15 }), disappointed: f({ browA: -.6, lidU: .36, frown: .75, headP: 9 }), embarrassed: f({ browA: -.7, browZ: .35, lidU: .2, lidD: .22, smile: .45, wideM: .5, headP: 7, headR: -6 }),
  nervous: f({ browA: -.85, browZ: .4, wide: .1, pupil: -.25, frown: .35, wideM: .75, open: .12, jitter: .5 }), scared: f({ browA: -1.1, browZ: .9, wide: .3, pupil: -.5, open: .5, frown: .6, wideM: .5, jitter: 1 }), curious: f({ wide: .12, browAsym: .55, browZ: .45, smile: .3, headR: 9, narrow: .25, pupil: .15 }),
  smug: f({ lidU: .45, lidD: .12, smile: .5, smirk: .9, browAsym: .5, headP: -6 }), sleepy: f({ lidU: .68, browZ: -.1, open: .1, headP: 8, headR: 5, frown: .1 }), determined: f({ browA: .75, browZ: -.2, lidU: .18, lidD: .18, smile: .25, wideM: .25 }),
  guilty: f({ browA: -.95, browZ: .5, smile: .25, wideM: .6, lidU: .12, headP: 10, pupil: .1 }), unimpressed: f({ lidU: .52, browZ: -.15, frown: .22, wideM: .2 }), asleep: f({ lidU: 1, smile: .2, headP: 10 }), adoring: f({ browA: -.5, browZ: .6, wide: .14, pupil: .3, smile: .9, open: .15 }),
  laughing: f({ lidU: .55, lidD: .5, smile: 1, open: 1, wideM: .4, browZ: .6, headP: -8 }), crying: f({ browA: -1.1, browZ: .4, lidU: .45, lidD: .3, open: .75, frown: .9, wideM: .3 }),
};
/** Visemes for optional dialogue */
export const VISEMES: Record<string, Partial<Face>> = { A: { open: .8 }, E: { open: .35, wideM: .6 }, I: { open: .22, wideM: .8 }, O: { open: .6, narrow: .8 }, U: { open: .3, narrow: 1 }, M: { open: 0 }, F: { open: .12, wideM: .2 }, L: { open: .3 } };
export const viseme = (c: string) => /[aआअ]/i.test(c) ? 'A' : /[eएऐ]/i.test(c) ? 'E' : /[iyइई]/i.test(c) ? 'I' : /[oओऔ]/i.test(c) ? 'O' : /[uwउऊ]/i.test(c) ? 'U' : /[mbp]/i.test(c) ? 'M' : /[fv]/i.test(c) ? 'F' : 'L';

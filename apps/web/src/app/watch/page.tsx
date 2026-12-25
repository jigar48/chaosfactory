import type { Metadata } from 'next'; import { Library } from '@/components/Library'; export const metadata: Metadata = { title: 'Watch' };
export default function Page() { return <section className="band"><div className="in"><div className="head"><h1>Watch</h1></div><Library /></div></section>; }

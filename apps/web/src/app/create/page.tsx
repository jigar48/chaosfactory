import type { Metadata } from 'next'; import { Maker } from '@/components/Maker'; export const metadata: Metadata = { title: 'Create' };
export default function Page() { return <section className="band"><div className="in"><Maker /></div></section>; }

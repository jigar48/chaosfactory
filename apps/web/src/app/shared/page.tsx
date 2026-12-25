import type { Metadata } from 'next'; import { Suspense } from 'react'; import { Shared } from '@/components/Shared'; export const metadata: Metadata = { title: 'Watch', robots: { index: false } };
export default function Page() { return <section className="band"><div className="in"><Suspense fallback={<p role="status">Loading</p>}><Shared /></Suspense></div></section>; }

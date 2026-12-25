import type { Metadata, Viewport } from 'next'; import localFont from 'next/font/local'; import type { ReactNode } from 'react'; import './globals.css'; import { Top, End } from '@/components/Chrome'; import { SITE, asset } from '@/lib/site';
const baloo = localFont({ src: './fonts/Baloo2.woff2', weight: '400 800', variable: '--baloo', display: 'swap' });
const figtree = localFont({ src: './fonts/Figtree.woff2', weight: '300 900', variable: '--figtree', display: 'swap' });
const title = 'ChaosFactory by KrisVik', description = 'Short 3D animated comedies. Normal situations. Ridiculously unexpected endings.';
export const metadata: Metadata = { metadataBase: new URL(SITE), title: { default: title, template: '%s | ChaosFactory' }, description, icons: { icon: asset('/brand/favicon.svg') }, openGraph: { title, description, images: [`${SITE}/brand/og.jpg`], type: 'website', siteName: 'ChaosFactory' }, twitter: { card: 'summary_large_image', images: [`${SITE}/brand/og.jpg`] } };
export const viewport: Viewport = { themeColor: '#ffd23f', width: 'device-width', initialScale: 1 };
export default function Layout({ children }: { children: ReactNode }) { return <html lang="en" className={`${baloo.variable} ${figtree.variable}`}><body><a className="skip" href="#main">Skip to content</a><Top /><main id="main">{children}</main><End /></body></html>; }

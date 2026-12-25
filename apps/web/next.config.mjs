import path from 'node:path';
const root = path.resolve(import.meta.dirname, '../..');
/** Static export: the site needs no server. Set NEXT_PUBLIC_API_URL to connect a ChaosFactory server. */
export default { output: 'export', basePath: process.env.NEXT_PUBLIC_BASE_PATH || '', trailingSlash: true, images: { unoptimized: true }, turbopack: { root }, outputFileTracingRoot: root, devIndicators: false };

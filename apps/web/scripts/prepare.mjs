/** Collects built 3D models and finished episodes for the site. Only episodes that really exist are listed. */
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync, copyFileSync, statSync } from 'node:fs'; import path from 'node:path';
import { launchSet } from '../../../engine/core/comedy/generate.ts';
const web = path.resolve(import.meta.dirname, '..'), root = path.resolve(web, '../..'), pub = path.join(web, 'public'), store = process.env.CF_EPISODES || path.join(root, 'var/episodes');
const models = path.join(pub, 'models'); mkdirSync(models, { recursive: true });
for (const k of ['characters', 'props', 'environments']) { const s = path.join(root, 'assets/build', k); if (existsSync(s)) cpSync(s, path.join(models, k), { recursive: true, filter: f => statSync(f).isDirectory() || f.endsWith('.glb') }); else console.warn(`missing ${s}: run engine/blender/build_assets.py`); }
const group = new Map(launchSet().map((x, i) => [x.storyboard.id, { group: x.group, order: i }])), media = path.join(pub, 'media'), list = []; rmSync(media, { recursive: true, force: true }); mkdirSync(media, { recursive: true });
for (const id of existsSync(store) ? readdirSync(store) : []) {
  const d = path.join(store, id), f = path.join(d, 'manifest.json'); if (!existsSync(f) || !existsSync(path.join(d, 'video.mp4')) || !group.has(id)) continue; const m = JSON.parse(readFileSync(f, 'utf8')); mkdirSync(path.join(media, id));
  for (const n of ['video.mp4', 'poster.jpg', 'thumb.jpg', 'storyboard.json', 'subtitles.srt']) if (existsSync(path.join(d, n))) copyFileSync(path.join(d, n), path.join(media, id, n));
  list.push({ id, title: m.title, premise: m.premise, category: m.category, structure: m.structure, loop: m.loop, duration: m.duration, aspect: m.aspect, cast: m.cast, environment: m.environment, width: m.media.width, height: m.media.height, bytes: statSync(path.join(d, 'video.mp4')).size, ...group.get(id) });
}
list.sort((a, b) => a.order - b.order); mkdirSync(path.join(web, 'src/content'), { recursive: true }); writeFileSync(path.join(web, 'src/content/episodes.json'), JSON.stringify(list, null, 1));
const films = ['trailer', 'behind-the-scenes', 'action-showcase'].filter(n => existsSync(path.join(root, 'var/launch', `${n}.mp4`)) && existsSync(path.join(root, 'var/launch', `${n}.jpg`)));
for (const n of films) for (const x of ['mp4', 'jpg']) copyFileSync(path.join(root, 'var/launch', `${n}.${x}`), path.join(media, `${n}.${x}`));
writeFileSync(path.join(web, 'src/content/films.json'), JSON.stringify(films));
console.log(`${list.length} episodes ready for the site`);

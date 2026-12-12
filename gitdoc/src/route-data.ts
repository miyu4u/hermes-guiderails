import { defineRouteMiddleware } from '@astrojs/starlight/route-data';
import { getCollection } from 'astro:content';

export const onRequest = defineRouteMiddleware(async (context) => {
  const { head, lang, id, isFallback } = context.locals.starlightRoute;
  if (!context.site || isFallback) return;
  const base = import.meta.env.BASE_URL.replace(/\/?$/, '/');
  const absolute = (path: string) => new URL(base + path, context.site).href;
  const normalize = (value: string) => value.replace(/(?:^|\/)index$/, '').replace(/\/$/, '');
  const slug = normalize(id).replace(/^ko(?:\/|$)/, '');
  const korean = slug ? 'ko/' + slug : 'ko';
  const entries = new Set((await getCollection('docs')).map((entry) => normalize(entry.id)));
  // Only advertise actual translations; retain Starlight's self-canonical URL.
  if (entries.has(slug) && entries.has(korean)) {
    const en = absolute(slug ? slug + '/' : '');
    const ko = absolute(korean + '/');
    for (let i = head.length - 1; i >= 0; i--) {
      if (head[i].tag === 'link' && head[i].attrs?.rel === 'alternate' && head[i].attrs?.hreflang) head.splice(i, 1);
    }
    for (const [hreflang, href] of [['en', en], ['ko', ko], ['x-default', en]]) {
      head.push({ tag: 'link', attrs: { rel: 'alternate', hreflang, href } });
    }
  }
  const image = absolute('og.png');
  const metadata = {
    'og:image': image,
    'og:image:width': '1200',
    'og:image:height': '630',
    'og:image:alt': lang === 'ko' ? 'Hermes Agent용 Guiderails' : 'Guiderails for Hermes Agent',
    'og:locale': lang === 'ko' ? 'ko_KR' : 'en_US',
    'twitter:card': 'summary_large_image',
    'twitter:image': image,
  };
  for (const [key, content] of Object.entries(metadata)) {
    const attr = key.startsWith('twitter:') ? 'name' : 'property';
    for (let i = head.length - 1; i >= 0; i--) {
      if (head[i].tag === 'meta' && (head[i].attrs?.name === key || head[i].attrs?.property === key)) head.splice(i, 1);
    }
    head.push({ tag: 'meta', attrs: { [attr]: key, content } });
  }
});

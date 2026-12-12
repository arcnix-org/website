import { getCollection } from 'astro:content';

import { locales, sitePath, type Locale } from './site';
export const guidePath = (locale: Locale, slug = '') =>
  sitePath(locale, 'docs/' + (slug ? slug + '/' : ''));

export async function guideRoutes() {
  const entries = await getCollection('guides');
  const byId = new Map(entries.map(entry => [entry.id, entry]));
  const slugs = new Set(['quick-start', 'install']);
  for (const { id } of entries) slugs.add(id.slice(id.indexOf('/') + 1));

  return locales.flatMap(locale => {
    const pages = Array.from(slugs, slug => {
      const article = byId.get(`${locale}/${slug}`);
      if (!article) throw new Error(`Missing guide: docs/guide/${locale}/${slug}.md`);
      return { slug, article };
    }).sort((a, b) => a.article.data.order - b.article.data.order || a.slug.localeCompare(b.slug, 'en'));
    const topics = pages.map(({ slug, article: { data } }) => ({
      slug, title: data.title, description: data.description,
    }));
    const route = (slug: string, article?: (typeof entries)[number]) => ({
      params: { path: guidePath(locale, slug).slice(1, -1) },
      props: { locale, slug, topics, article },
    });
    return [route(''), ...pages.map(({ slug, article }) => route(slug, article))];
  });
}

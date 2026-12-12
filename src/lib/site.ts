import release from '../data/release.json';

export const locales = ['en', 'zh-cn'] as const;
export type Locale = typeof locales[number];
export const sections = ['workspace', 'operations', 'videos', 'docs', 'downloads'] as const;
export type Section = typeof sections[number];

export interface ReleaseHighlight {
  anchor: Record<Locale, string>;
  label: Record<Locale, string>;
}

export const repo = 'https://github.com/arcnix-org/arcnix';
export const version = release.version;
export const tag = `v${version}`;
export const releaseGuide = `docs/release-${version.replaceAll('.', '-')}/`;
export const releaseHighlights: readonly ReleaseHighlight[] = release.highlights;
export const sitePath = (locale: Locale, path = '') => (locale === 'en' ? '/' : `/${locale}/`) + path;
export const translate = (locale: Locale) => (en: string, zh: string) => locale === 'en' ? en : zh;
export function sectionNames(locale: Locale): Record<Section, string> {
  const t = translate(locale);
  return { workspace: t('Workspace', '工作台'), operations: t('Operations', '运维'), videos: t('Videos', '操作实录'), docs: t('Docs', '使用文档'), downloads: t('Downloads', '下载') };
}

import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';
import { locales } from './lib/site';

const guides = defineCollection({
  loader: glob({
    base: './docs/guide',
    pattern: locales.map(locale => `${locale}/**/*.md`),
  }),
  schema: z.object({
    title: z.string().min(1),
    description: z.string().min(1),
    order: z.number().int().positive(),
  }),
});

export const collections = { guides };

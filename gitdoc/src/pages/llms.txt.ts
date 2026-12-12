import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import reference from '../generated/reference.json';

export const prerender = true;

export const GET: APIRoute = async ({ site }) => {
  const base = import.meta.env.BASE_URL.replace(/\/?$/, '/');
  const docs = (await getCollection('docs')).sort((a, b) => a.id.localeCompare(b.id, 'en'));
  const sections = [
    '# Guiderails for Hermes Agent',
    '',
    '> Open-source Hermes Agent plugin for profile-specific YAML rules, pre-tool inspection, correction guidance, and audit history.',
    '',
    'The strict tool mode has a per-rule session rejection budget; calls can proceed after that budget or when inspection fails. Supported model-output paths are documented separately.',
    '',
    'Source: https://github.com/miyu4u/hermes-guiderails',
    '',
    'Verified native output environment: Hermes ' + reference.verifiedOutputEnvironment.hermes_sha + ', Python ' + reference.verifiedOutputEnvironment.python_version + '. See the support pages for scope and limitations.',
  ];
  for (const ko of [false, true]) {
    sections.push('', ko ? '## 한국어' : '## English', '');
    for (const entry of docs.filter((doc) => /^ko(?:\/|$)/.test(doc.id) === ko)) {
      const slug = entry.id.replace(/(?:^|\/)index$/, '').replace(/\/$/, '');
      const url = new URL(base + (slug ? slug + '/' : ''), site).href;
      sections.push('- [' + entry.data.title + '](' + url + '): ' + (entry.data.description ?? ''));
    }
  }
  return new Response(sections.join('\n') + '\n', { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};

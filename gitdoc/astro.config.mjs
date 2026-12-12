import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import { unified } from '@astrojs/markdown-remark';
import { renderMermaidSVG } from 'beautiful-mermaid';

function remarkFlows() {
  return (tree) => {
    function visit(node) {
      if (node.type !== 'code' || node.lang !== 'mermaid') {
        for (const child of node.children ?? []) visit(child);
        return;
      }

      const svg = renderMermaidSVG(node.value, {
        bg: 'var(--sl-color-bg)',
        fg: 'var(--sl-color-white)',
        muted: 'var(--sl-color-text)',
        line: 'var(--sl-color-gray-3)',
        accent: 'var(--sl-color-text-accent)',
        surface: 'var(--sl-color-accent-low)',
        font: 'system-ui',
        padding: 16,
        layerSpacing: 34,
        transparent: true,
      });
      // The renderer emits a web font import even for the system font.
      const localSvg = svg.replace(/@import url\([^)]+\);/g, '');
      node.type = 'html';
      const label = /[가-힣]/u.test(node.value) ? '검사 흐름도' : 'Inspection flowchart';
      node.value = `<figure class="guide-flow" role="img" aria-label="${label}">${localSvg}</figure>`;
      delete node.lang;
      delete node.meta;
    }
    visit(tree);
  };
}

export default defineConfig({
  site: 'https://miyu4u.github.io',
  base: '/hermes-guiderails',
  trailingSlash: 'always',
  output: 'static',
  markdown: { processor: unified({ remarkPlugins: [remarkFlows] }) },
  integrations: [starlight({
    title: { en: 'Guiderails for Hermes Agent', ko: 'Hermes Agent용 Guiderails' },
    description: 'Open-source runtime rule enforcement for Hermes Agent: inspect tool calls, validate custom YAML rules, and guide corrections.',
    routeMiddleware: './src/route-data.ts',
    logo: { src: './public/favicon.svg' },
    favicon: '/favicon.svg',
    defaultLocale: 'root',
    locales: { root: { label: 'English', lang: 'en' }, ko: { label: '한국어' } },
    social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/miyu4u/hermes-guiderails' }],
    customCss: ['./src/theme.css'],
    components: { Header: './src/components/Header.astro' },
    sidebar: [
      'documentation',
      { label: 'Get started', translations: { ko: '시작하기' }, items: ['support', 'install', 'first-rule'] },
      { label: 'Guides', translations: { ko: '사용 가이드' }, items: ['architecture', 'tools', 'responses', 'rule-management', 'use-cases'] },
      { label: 'Reference', translations: { ko: '참조' }, items: ['yaml-spec', 'config-spec', 'configuration', 'operations'] },
    ],
  })],
});

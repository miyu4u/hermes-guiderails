import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import { unified } from '@astrojs/markdown-remark';
import { renderMermaidSVG } from 'beautiful-mermaid';

function remarkFlows() {
  return (tree) => {
    for (const node of tree.children) {
      if (node.type !== 'code' || node.lang !== 'mermaid') {
        continue;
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
      node.value = `<figure class="guide-flow">${localSvg}</figure>`;
    }
  };
}

export default defineConfig({
  site: 'https://miyu4u.github.io',
  base: '/hermes-guide-rails',
  trailingSlash: 'always',
  output: 'static',
  markdown: { processor: unified({ remarkPlugins: [remarkFlows] }) },
  integrations: [starlight({
    title: 'Guiderails',
    logo: { src: './public/favicon.svg' },
    favicon: '/favicon.svg',
    defaultLocale: 'root',
    locales: { root: { label: 'English', lang: 'en' }, ko: { label: '한국어' } },
    social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/miyu4u/hermes-guide-rails' }],
    customCss: ['./src/theme.css'],
    components: { Header: './src/components/Header.astro' },
    sidebar: [
      'documentation',
      { label: 'Get started', translations: { ko: '시작하기' }, items: ['support', 'install', 'first-rule'] },
      { label: 'Guides', translations: { ko: '사용 가이드' }, items: ['architecture', 'tools', 'responses'] },
      { label: 'Reference', translations: { ko: '참조' }, items: ['yaml-spec', 'config-spec', 'configuration', 'operations'] },
    ],
  })],
});

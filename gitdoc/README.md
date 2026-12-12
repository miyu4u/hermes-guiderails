# Guiderails documentation

This is the bilingual Astro/Starlight user documentation for the Hermes Agent plugin.
Production project URL: https://miyu4u.github.io/hermes-guiderails/

## Local development

Use the Node.js version in `.node-version` and npm. The reference generator also uses
Python 3.11+ and the plugin's runtime dependencies. From this directory:

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install 'regex>=2026.1.15,<2027' 'PyYAML>=6.0.3,<7' 'jsonschema>=4.26.0,<5'
npm ci
npm run dev
```

Use `npm run build` for production and `npm run preview` to inspect the output.
The npm predev/prebuild hooks generate `src/generated/reference.json`; restart the
dev server after changing a Python contract. The generated file is ignored by Git.
The source docs and runtime require no CI or deployment changes to work locally.

## Source of truth

| Concern | Authoritative source | Published projection |
| --- | --- | --- |
| Config defaults, validation, limits | `src/guiderails/config.py` (repository root) | Shared generated config reference |
| Rule keys, types, constraints | `src/guiderails/schemas/pattern-set.v1.schema.json` | Shared generated YAML reference |
| Loader and matcher behavior | `src/guiderails/rules.py`, `engine.py`, runtime tests | Verified examples and explanatory guides |
| Verified native output environment | Root `docs/verified-output-environment.json` | Shared EN/KO environment notice and reproduction instructions |
| Runtime behavior and compatibility contracts | Root `docs/CONTRACT.md`, `RESPONSES.md`, `REASONING.md`, `VALIDATION.md` and implementation/tests | User-oriented guides |
| Worked examples | Root `examples/` | Guides link to the original examples |
| Public prose and localization | `src/content/docs/` and `ko/` | English and Korean pages |
| Site routes and metadata | `astro.config.mjs` and `src/route-data.ts` | HTML, sitemap, `llms.txt` |

Do not manually copy contract tables into translations. The shared reference component
renders both locales from the Python defaults/schema and the rule JSON Schema.
When changing the runtime, update its contract and tests first, then explain the
changed behavior in both guides. Numeric settings shown in worked examples are
example inputs, not a replacement for the generated reference.
Update `docs/verified-output-environment.json` only after native output acceptance has passed for both the final-reply and plaintext-reasoning paths. This is a tested environment, not a minimum Python requirement or a substitute for runtime host fingerprints. Preserve historical exact-SHA evidence and update the current manifest only from new validation results.
Keep historical validation records and architecture documents in root `docs/`.
The root READMEs are discovery/quick-start entry points; link to the site for the full guide.

## Verification

GitDoc CI runs on branch pushes and pull requests that change `gitdoc/**`.
Run it manually from **Actions → GitDoc CI → Run workflow** to check changes
outside that directory, such as updates to the plugin schema.
The build validates the bilingual pages and YAML examples during `prebuild`,
then CI checks the generated site. Use `npm run check:docs` for a source-only check.

After checks pass on a push to `main` or a manual run on `main`, GitDoc CI
publishes the verified `gitdoc/dist/` artifact to GitHub Pages. Pull requests
and other branches run checks only.

```sh
npm run check:docs
npm run build
npm run check:site
```

The source check compares EN/KO page sets and runs complete YAML snippets through the
actual rule engine or config validator. The built-site check validates links, language,
canonical URLs, hreflang, social metadata, sitemap entries, and the generated llms.txt.

Browser smoke checklist, using the production base path in preview:

- Desktop and narrow viewport: open/close the docs popover; use keyboard Tab and Escape; ensure focus remains usable.
- Switch EN/KO on the landing page, guides, and reference pages; check page counterpart, language, navigation and code samples.
- Check dark/light theme and narrow-screen scrolling of Mermaid diagrams and reference tables.
- Exercise the first-rule guide with a disposable Hermes profile; inspect actual output and audit.
- After deployment verify the Pages URL, sitemap-index.xml, favicon, og.png and llms.txt return successfully.
- Set the GitHub repository Website link and submit the sitemap URL in Google Search Console after deployment. A project-local robots.txt does not control crawling at the host root; manage any host-wide robots rules separately.
- Check Search Console indexing and social previews after the site is public. llms.txt is a discoverability aid, not a guarantee of indexing or AI citations.

# Arcnix website

The bilingual Astro site for [arcnix.org](https://arcnix.org). Arcnix desktop development and downloads live in [arcnix-org/arcnix](https://github.com/arcnix-org/arcnix).

## Development

Use Node.js 24 LTS and npm. Run `npm ci` and `npm run dev`. Run `npm run build` for a production build and `npm run preview` to serve it locally.

Edit the user guides in [docs/guide/en](docs/guide/en) and [docs/guide/zh-cn](docs/guide/zh-cn). Give matching translations the same relative path, including any subdirectories, and set the title, description and navigation order in frontmatter. Guides with the same order are sorted by their full slug. Use `npm run dev` to preview edits at `/docs/` and `/zh-cn/docs/`. Merging a guide change into this repository’s `main` automatically builds and publishes the site.

## Release sync

For releases with a `release-manifest.json`, the sync checks the manifest against GitHub and `SHA256SUMS`, verifies package names, sizes and digests, and stores the verified metadata for offline site builds. Earlier releases use the six legacy downloads.

Before merging the sync PR, check both translations against the package table in the **Sync Arcnix release** run summary or the output of an online `python3 tools/sync_release.py --check`. **None selected** means the package explicitly lists no optional features. **Not reported** means the manifest omitted the field, as in v0.8.0. In that case, follow the link to the build matrix at the recorded commit when available. The table reports build flags only. Verify user-visible behavior separately.

The active version and homepage release highlights live in [src/data/release.json](src/data/release.json). Run `python3 tools/sync_release.py` to check the latest stable Arcnix release, verify platform asset digests against `SHA256SUMS`, update `src/data/release.json`, and scaffold bilingual release notes. Run `python3 tools/sync_release.py --check` to verify the current website version and the upstream downloads.

`.github/workflows/sync-release.yml` automates this by opening a pull request when:

- `arcnix-org/arcnix` sends an `arcnix-release` `repository_dispatch` event after publishing a stable release,
- a maintainer triggers the workflow manually with `workflow_dispatch`, or
- the daily scheduled check detects a newer stable release.

Install a private GitHub App on `arcnix-org/website` only, with read and write access to repository contents and pull requests. Set the Actions variable `WEBSITE_SYNC_APP_CLIENT_ID` and secret `WEBSITE_SYNC_APP_PRIVATE_KEY` in both repositories. The sync workflow leaves open PRs available for human edits and review. A maintainer merges the PR to publish the site.

English is served at `/` and Simplified Chinese at `/zh-cn/`. Both have independent workspace, operations, video, download and guide pages. Each walkthrough has its own URL, MP4, poster and bilingual captions. Video transcripts are built from the captions. Product screenshots in `public/media` come from the Arcnix desktop test fixtures.

## Deployment

GitHub Actions builds and checks both locales for pull requests. Pushes to `main` also deploy the checked `dist/` to the Cloudflare Pages project `arcnix` using the Wrangler version in the lockfile. You can rerun a production deployment from the Actions tab on `main`.

Set the Actions repository variable `CLOUDFLARE_ACCOUNT_ID` and the Actions repository secret `CLOUDFLARE_API_TOKEN`. The token needs **Account → Cloudflare Pages → Edit** for the account hosting the project. The project serves [arcnix.pages.dev](https://arcnix.pages.dev) and its custom domain is managed under **Workers & Pages → arcnix → Custom domains**.

Source and Arcnix assets are licensed under Apache-2.0. Inter is distributed under the SIL Open Font License (see `public/fonts/Inter-LICENSE.txt`).

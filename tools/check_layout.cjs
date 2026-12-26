// Optional browser regression test. With Chrome installed, run from the project root:
// npm install --no-save --package-lock=false playwright-core@1.66.1
// npm run build && node --test tools/check_layout.cjs
const assert = require('node:assert/strict');
const { test } = require('node:test');
const { chromium } = require('playwright-core');

test('header reflows and guides remain keyboard accessible in both languages', async t => {
  const { preview } = await import('astro');
  const server = await preview({ server: { host: '127.0.0.1', port: 0 }, logLevel: 'silent' });
  t.after(() => server.stop());
  const browser = await chromium.launch({ channel: 'chrome' });
  t.after(() => browser.close());
  const page = await browser.newPage({ baseURL: `http://127.0.0.1:${server.port}` });
  const resize = width => page.setViewportSize({ width, height: 800 });

  for (const prefix of ['/', '/zh-cn/']) {
    for (const path of ['', 'workspace/', 'operations/', 'videos/', 'downloads/', 'docs/', 'docs/release-0-3-4/']) {
      await page.goto(prefix + path);
      await page.evaluate(() => document.fonts.ready);
      for (const size of [16, 20]) {
        await page.evaluate(px => { document.documentElement.style.fontSize = px + 'px'; }, size);
        for (const width of [320, 375, 680, 681, 682, 683, 736, 737, 768, 850, 851, 901, 1024, 1280]) {
          await resize(width);
          const overflow = await page.evaluate(() => {
            if (document.documentElement.scrollWidth > innerWidth) return ['horizontal scrollbar'];
            const links = [...document.querySelectorAll('header a')];
            return links.filter(link => {
              const rect = link.getBoundingClientRect();
              return !rect.width || rect.x < 0 || rect.right > innerWidth;
            }).map(link => link.href);
          });
          assert.deepEqual(overflow, [], `${prefix + path} at ${width}px, font ${size}px`);
        }
      }
    }

    const sidebar = page.locator('aside nav');
    assert.equal(await sidebar.count(), 1);
    assert.ok(await sidebar.isVisible());
    await resize(375);
    await sidebar.waitFor({ state: 'hidden' });
    await page.locator('aside summary').press('Enter');
    await sidebar.waitFor({ state: 'visible' });
    assert.equal(await sidebar.locator('[aria-current="page"]').getAttribute('href'), prefix + 'docs/release-0-3-4/');
    await page.locator('aside summary').press('Space');
    await sidebar.waitFor({ state: 'hidden' });
    await resize(1024);
    await sidebar.waitFor({ state: 'visible' });
  }
});

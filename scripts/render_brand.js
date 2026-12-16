// Render the brand PNGs from brand-src/*.svg into custom_components/luminaire/brand/.
// Usage: node scripts/render_brand.js   (needs Playwright with Chromium)
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const root = path.resolve(__dirname, '..');
const out = path.join(root, 'custom_components', 'luminaire', 'brand');
const dark = (svg) =>
  svg.replace(/#37474F/g, '#ECEFF1').replace('stroke="#FFFFFF"', 'stroke="#263238"');

(async () => {
  const browser = await chromium.launch();
  for (const kind of ['icon', 'logo']) {
    const svg = fs.readFileSync(path.join(root, 'brand-src', `${kind}.svg`), 'utf8');
    for (const [suffix, size] of [['', 256], ['@2x', 512]]) {
      for (const [prefix, source] of [['', svg], ['dark_', dark(svg)]]) {
        const page = await browser.newPage({ viewport: { width: size, height: size } });
        const sized = source.replace('width="256" height="256"', `width="${size}" height="${size}"`);
        await page.setContent(`<html><body style="margin:0;background:transparent">${sized}</body></html>`);
        await page.screenshot({
          path: path.join(out, `${prefix}${kind}${suffix}.png`),
          omitBackground: true,
          clip: { x: 0, y: 0, width: size, height: size },
        });
        await page.close();
      }
    }
  }
  await browser.close();
})();

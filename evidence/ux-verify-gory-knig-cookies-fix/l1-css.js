const L = require('./lib');
// какие правила задают font-size .cookies__text и в каком порядке (кто побеждает)
(async () => {
  const browser = await L.launch();
  const { ctx, page } = await L.freshPage(browser, { width: 812, height: 375 }, { dsf: 1, isMobile: true, hasTouch: true });
  await L.gotoFresh(page, L.MOBILE);
  const rules = await page.evaluate(() => {
    const out = [];
    for (const ss of Array.from(document.styleSheets)) {
      const walk = (list, media) => {
        for (const r of Array.from(list)) {
          if (r.cssRules) { walk(r.cssRules, r.conditionText || media); continue; }
          if (r.selectorText && /cookies__(text|actions)|^\.cookies$|is-cookies-open/.test(r.selectorText)) {
            out.push({ sheet: ss.ownerNode.getAttribute('data-inlined'), media: media || null, sel: r.selectorText, css: r.style.cssText.slice(0, 200) });
          }
        }
      };
      walk(ss.cssRules, null);
    }
    const t = document.querySelector('.cookies__text');
    return { rules: out, computedFontSize: getComputedStyle(t).fontSize, bannerPadding: getComputedStyle(document.querySelector('[data-cookies]')).padding };
  });
  L.log({ scenario: 'l1-css', rules });
  await ctx.close();
  await browser.close();
})();

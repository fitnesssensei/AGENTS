const L = require('./lib');
// Почему в ландшафте не 11.5px: проверяем, что даёт удаление правила .cookies__text
// из инлайн-листа mobile.css (правим только runtime-CSSOM, исходники не трогаем).
(async () => {
  const browser = await L.launch();
  const { ctx, page } = await L.freshPage(browser, { width: 812, height: 375 }, { dsf: 1, isMobile: true, hasTouch: true });
  await L.gotoFresh(page, L.MOBILE);
  const info = await page.evaluate(() => {
    const before = {
      fontSize: getComputedStyle(document.querySelector('.cookies__text')).fontSize,
      bannerPadding: getComputedStyle(document.querySelector('[data-cookies]')).padding,
      sheetNames: Array.from(document.styleSheets).map(s => s.ownerNode.getAttribute('data-inlined')),
      ruleCounts: Array.from(document.styleSheets).map(s => { try { return s.cssRules.length; } catch (e) { return 'x'; } }),
    };
    // найти и убрать правило .cookies__text { font-size: 12px } из mobile.css
    let removed = null;
    const sheet = Array.from(document.styleSheets).find(s => s.ownerNode.getAttribute('data-inlined') === 'assets/css/mobile.css');
    if (sheet) {
      for (let i = 0; i < sheet.cssRules.length; i++) {
        const r = sheet.cssRules[i];
        if (r.selectorText === '.cookies__text') { removed = r.style.cssText; sheet.deleteRule(i); break; }
      }
    }
    const after = {
      fontSize: getComputedStyle(document.querySelector('.cookies__text')).fontSize,
      bannerPadding: getComputedStyle(document.querySelector('[data-cookies]')).padding,
    };
    return { before, removed, after, maxHeight480: window.matchMedia('(max-height: 480px)').matches };
  });
  const p = await L.shot(page, 'l03-812x375-after-removing-mobile-cookies-text-rule.png');
  L.log({ scenario: 'l1-override-proof', info, screenshot: p });
  await ctx.close();
  await browser.close();
})();

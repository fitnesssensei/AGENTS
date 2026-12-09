const L = require('./lib');

(async () => {
  const browser = await L.launch();
  const { ctx, page } = await L.freshPage(browser, { width: 390, height: 844 }, { dsf: 2, isMobile: true, hasTouch: true });
  await L.gotoFresh(page, L.MOBILE);
  const hints = await L.skipHints(page);

  const bannerBefore = await L.bannerState(page);
  const lsBefore = await page.evaluate(() => Object.fromEntries(Object.keys(localStorage).map(k => [k, localStorage.getItem(k)])));

  await page.locator('[data-cookies-more]').click();
  await page.waitForTimeout(500);

  const opened = await page.evaluate(() => {
    const m = document.querySelector('[data-modal]');
    const cs = getComputedStyle(m);
    const title = document.getElementById('modal-title');
    const close = m.querySelector('.modal__close');
    const text = m.innerText.replace(/\s+/g, ' ').trim();
    const keys = (m.innerText.match(/gory-knig:[a-z]+:v1/g) || []);
    return {
      ariaLabelledby: m.getAttribute('aria-labelledby'),
      ariaHidden: m.getAttribute('aria-hidden'),
      visibility: cs.visibility,
      titleId: title ? title.id : null,
      titleText: title ? title.textContent.trim() : null,
      titleTag: title ? title.tagName : null,
      closeAriaLabel: close.getAttribute('aria-label'),
      keysUnique: Array.from(new Set(keys)),
      keysCount: Array.from(new Set(keys)).length,
      text: text.slice(0, 700),
      bannerCls: document.querySelector('[data-cookies]').className,
      activeElement: document.activeElement.tagName + '.' + document.activeElement.className,
    };
  });
  const pOpen = await L.shot(page, 'm05a-390x844-cookies-info-modal-open.png');

  await page.keyboard.press('Escape');
  await page.waitForTimeout(500);
  const afterEscape = await page.evaluate(() => {
    const m = document.querySelector('[data-modal]');
    const b = document.querySelector('[data-cookies]');
    const cs = getComputedStyle(b);
    const r = b.getBoundingClientRect();
    return {
      modalAriaHidden: m.getAttribute('aria-hidden'), modalVisibility: getComputedStyle(m).visibility,
      bannerCls: b.className, bannerAriaHidden: b.getAttribute('aria-hidden'), bannerVisibility: cs.visibility,
      bannerRect: { top: +r.top.toFixed(1), bottom: +r.bottom.toFixed(1), height: +r.height.toFixed(1) },
      localStorage: Object.fromEntries(Object.keys(localStorage).map(k => [k, localStorage.getItem(k)])),
      cookieFlag: localStorage.getItem('gory-knig:cookies:v1'),
      acceptClickable: (() => { const a = document.querySelector('[data-cookies-accept]'); const rr = a.getBoundingClientRect(); const el = document.elementFromPoint(rr.left + rr.width / 2, rr.top + rr.height / 2); return { hit: el ? el.tagName + '.' + el.className : null, isAccept: !!(el && el.closest('[data-cookies-accept]')) }; })(),
    };
  });
  const pAfter = await L.shot(page, 'm05b-390x844-cookies-modal-closed-banner-stays.png');

  L.log({ scenario: 'm5', hints, lsBefore, bannerBefore, opened, afterEscape, screenshots: [pOpen, pAfter], errors: page.errors });
  await ctx.close();
  await browser.close();
})();

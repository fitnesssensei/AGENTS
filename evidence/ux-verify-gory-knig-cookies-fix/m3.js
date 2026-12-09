const L = require('./lib');

(async () => {
  const browser = await L.launch();
  const { ctx, page } = await L.freshPage(browser, { width: 390, height: 844 }, { dsf: 2, isMobile: true, hasTouch: true });
  await L.gotoFresh(page, L.MOBILE);
  const hints = await L.skipHints(page);

  // доступность кнопки и фокус
  const pre = await page.evaluate(() => {
    const b = document.querySelector('[data-cookies-accept]');
    const r = b.getBoundingClientRect();
    return { rect: { top: +r.top.toFixed(1), bottom: +r.bottom.toFixed(1), height: +r.height.toFixed(1) }, visible: getComputedStyle(b).visibility };
  });
  await page.locator('[data-cookies-accept]').focus();
  // чтобы кольцо фокуса было видно (как у клавиатурного пользователя), доходим
  // до «Принять» клавиатурой: фокус на «Подробнее» -> Shift+Tab
  await page.locator('[data-cookies-more]').focus();
  await page.keyboard.press('Shift+Tab');
  await page.waitForTimeout(200);
  const focusBefore = await page.evaluate(() => {
    const a = document.activeElement;
    return { tag: a.tagName, cls: a.className, isAccept: !!a.closest('[data-cookies-accept]'), text: a.textContent.trim().slice(0, 30) };
  });
  const pBefore = await L.shot(page, 'm03a-390x844-accept-focused-before.png');

  // Enter — как клавиатурный пользователь
  await page.keyboard.press('Enter');
  const immediate = await page.evaluate(() => {
    const a = document.activeElement;
    const logo = document.querySelector('.logo');
    const b = document.querySelector('[data-cookies]');
    return {
      activeTag: a.tagName, activeClass: a.className, activeHref: a.getAttribute ? a.getAttribute('href') : null,
      activeIsLogo: a === logo, activeIsBody: a === document.body,
      logoCount: document.querySelectorAll('.logo').length,
      logoIndexFocused: Array.from(document.querySelectorAll('.logo')).indexOf(a),
      bannerClass: b.className, bannerAriaHidden: b.getAttribute('aria-hidden'), bannerVisibility: getComputedStyle(b).visibility,
      cookieFlag: localStorage.getItem('gory-knig:cookies:v1'),
    };
  });
  await page.waitForTimeout(400);
  const after400 = await page.evaluate(() => {
    const a = document.activeElement;
    const b = document.querySelector('[data-cookies]');
    const cs = getComputedStyle(b);
    const r = b.getBoundingClientRect();
    return {
      activeTag: a.tagName, activeClass: a.className, activeIsLogo: a === document.querySelector('.logo'), activeIsBody: a === document.body,
      bannerClass: b.className, bannerAriaHidden: b.getAttribute('aria-hidden'), bannerVisibility: cs.visibility,
      bannerRect: { top: +r.top.toFixed(1), bottom: +r.bottom.toFixed(1) },
      pageScrollY: window.scrollY,
      cookieFlag: localStorage.getItem('gory-knig:cookies:v1'),
      focusVisibleOnLogo: a.matches ? a.matches(':focus-visible') : null,
    };
  });
  const pAfter = await L.shot(page, 'm03b-390x844-focus-on-logo-after-accept.png');

  L.log({ scenario: 'm3', hints, pre, focusBefore, immediate, after400, screenshots: [pBefore, pAfter], errors: page.errors });
  await ctx.close();
  await browser.close();
})();

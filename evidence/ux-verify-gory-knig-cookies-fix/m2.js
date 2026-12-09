const L = require('./lib');

(async () => {
  const browser = await L.launch();
  const { ctx, page } = await L.freshPage(browser, { width: 390, height: 844 }, { dsf: 2, isMobile: true, hasTouch: true });
  await L.gotoFresh(page, L.MOBILE);
  const hints = await L.skipHints(page);

  // 1. «Купить» на первой книге каталога
  const buy = page.locator('[data-add]').first();
  const buyInfo = await buy.evaluate(el => ({ label: el.getAttribute('aria-label'), text: el.textContent.trim(), visible: !!(el.offsetParent) }));
  await buy.scrollIntoViewIfNeeded();
  await page.waitForTimeout(300);
  await buy.click();
  await page.waitForTimeout(450);

  const state = await page.evaluate(() => {
    const r = el => { const x = el.getBoundingClientRect(); return { top: +x.top.toFixed(1), bottom: +x.bottom.toFixed(1), left: +x.left.toFixed(1), right: +x.right.toFixed(1), width: +x.width.toFixed(1), height: +x.height.toFixed(1) }; };
    const stack = document.querySelector('.toast-stack');
    const toast = stack.querySelector('.toast');
    const accept = document.querySelector('[data-cookies-accept]');
    const more = document.querySelector('[data-cookies-more]');
    const tr = toast ? r(toast) : null, ar = r(accept);
    let inter = null;
    if (tr) {
      const t = Math.max(tr.top, ar.top), b = Math.min(tr.bottom, ar.bottom);
      const l = Math.max(tr.left, ar.left), rr = Math.min(tr.right, ar.right);
      if (b > t && rr > l) inter = { top: +t.toFixed(1), bottom: +b.toFixed(1), left: +l.toFixed(1), right: +rr.toFixed(1), width: +(rr - l).toFixed(1), height: +(b - t).toFixed(1) };
    }
    const csStack = getComputedStyle(stack);
    return {
      toastText: toast ? toast.textContent.trim() : null,
      toast: tr, accept: ar, more: r(more), intersectionToastAccept: inter,
      stackPointerEvents: csStack.pointerEvents,
      stackZ: csStack.zIndex,
      acceptZ: getComputedStyle(accept).zIndex,
      bannerPointerEvents: getComputedStyle(document.querySelector('[data-cookies]')).pointerEvents,
      scrollY: window.scrollY,
    };
  });

  const pBefore = await L.shot(page, 'm02a-390x844-toast-over-accept-before-click.png');

  // 2. клик точно в зоне пересечения тоста и «Принять»
  let clickPoint = null;
  if (state.intersectionToastAccept) {
    clickPoint = {
      x: +(state.intersectionToastAccept.left + state.intersectionToastAccept.width / 2).toFixed(1),
      y: +(state.intersectionToastAccept.top + state.intersectionToastAccept.height / 2).toFixed(1),
    };
  } else {
    clickPoint = { x: state.accept.left + state.accept.width / 2, y: state.accept.top + state.accept.height / 2 };
  }
  const hitTarget = await page.evaluate(pt => {
    const el = document.elementFromPoint(pt.x, pt.y);
    if (!el) return null;
    return { tag: el.tagName, cls: el.className, closestAccept: !!el.closest('[data-cookies-accept]'), closestToast: !!el.closest('.toast') };
  }, clickPoint);

  await page.mouse.click(clickPoint.x, clickPoint.y);
  await page.waitForTimeout(600);

  const after = await page.evaluate(() => {
    const b = document.querySelector('[data-cookies]');
    return {
      bannerClass: b.className,
      bannerAriaHidden: b.getAttribute('aria-hidden'),
      bannerVisibility: getComputedStyle(b).visibility,
      bodyClass: document.body.className,
      localStorage: Object.fromEntries(Object.keys(localStorage).map(k => [k, localStorage.getItem(k)])),
      cookieFlag: localStorage.getItem('gory-knig:cookies:v1'),
      toastStillThere: !!document.querySelector('.toast'),
    };
  });
  const pAfter = await L.shot(page, 'm02b-390x844-after-click-through-toast.png');

  L.log({ scenario: 'm2', hints, buyInfo, state, clickPoint, hitTarget, after, screenshots: [pBefore, pAfter], errors: page.errors });
  await ctx.close();
  await browser.close();
})();

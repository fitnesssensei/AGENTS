const L = require('./lib');

(async () => {
  const browser = await L.launch();
  const { ctx, page } = await L.freshPage(browser, { width: 812, height: 375 }, { dsf: 2, isMobile: true, hasTouch: true });
  await L.gotoFresh(page, L.MOBILE);
  const hints = await L.skipHints(page);

  const data = await page.evaluate(() => {
    const r = el => { const x = el.getBoundingClientRect(); return { top: +x.top.toFixed(1), bottom: +x.bottom.toFixed(1), left: +x.left.toFixed(1), right: +x.right.toFixed(1), width: +x.width.toFixed(1), height: +x.height.toFixed(1) }; };
    const b = document.querySelector('[data-cookies]');
    const txt = b.querySelector('.cookies__text');
    const acc = b.querySelector('[data-cookies-accept]');
    const more = b.querySelector('[data-cookies-more]');
    const cs = getComputedStyle(b);
    const doc = document.documentElement;
    const br = r(b), ar = r(acc), mr = r(more), tr = r(txt);
    return {
      viewport: { w: window.innerWidth, h: window.innerHeight },
      banner: { ...br, cls: b.className, visibility: cs.visibility, padding: cs.padding, zIndex: cs.zIndex },
      bannerShareOfViewport: +(br.height / window.innerHeight * 100).toFixed(1),
      textFontSize: getComputedStyle(txt).fontSize,
      textLineHeight: getComputedStyle(txt).lineHeight,
      textRect: tr,
      accept: { ...ar, text: acc.textContent.trim() },
      more: { ...mr, text: more.textContent.trim() },
      buttonsInViewport: ar.top >= 0 && ar.bottom <= window.innerHeight && mr.top >= 0 && mr.bottom <= window.innerHeight,
      acceptHit: (() => { const el = document.elementFromPoint(ar.left + ar.width / 2, ar.top + ar.height / 2); return el ? el.tagName + '.' + el.className + '|accept=' + !!el.closest('[data-cookies-accept]') : null; })(),
      moreHit: (() => { const el = document.elementFromPoint(mr.left + mr.width / 2, mr.top + mr.height / 2); return el ? el.tagName + '.' + el.className + '|more=' + !!el.closest('[data-cookies-more]') : null; })(),
      horizontalOverflow: doc.scrollWidth - doc.clientWidth,
      scrollWidth: doc.scrollWidth, clientWidth: doc.clientWidth,
      bodyClass: document.body.className,
      bodyPaddingBottom: getComputedStyle(document.body).paddingBottom,
      cookiesVar: document.body.style.getPropertyValue('--cookies-h'),
      tabbar: r(document.querySelector('.tabbar')),
      toastStackPE: getComputedStyle(document.querySelector('.toast-stack')).pointerEvents,
      matchMaxHeight480: window.matchMedia('(max-height: 480px)').matches,
    };
  });

  const p = await L.shot(page, 'l01-812x375-landscape-banner.png');
  // плюс скриншот с прокруткой в самый низ (проверить, что плашка не занимает полэкрана и подвал виден)
  for (let i = 0; i < 6; i++) {
    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
    await page.waitForTimeout(300);
    const st = await page.evaluate(() => ({ y: Math.round(window.scrollY), max: document.documentElement.scrollHeight - window.innerHeight }));
    if (st.y === st.max) break;
  }
  const pBottom = await L.shot(page, 'l02-812x375-landscape-scrolled-bottom.png');
  const atBottom = await page.evaluate(() => {
    const r = el => { const x = el.getBoundingClientRect(); return { top: +x.top.toFixed(1), bottom: +x.bottom.toFixed(1) }; };
    return { footer: r(document.querySelector('footer#contacts')), banner: r(document.querySelector('[data-cookies]')), scrollY: window.scrollY, max: document.documentElement.scrollHeight - window.innerHeight };
  });

  L.log({ scenario: 'l1', hints, data, atBottom, screenshots: [p, pBottom], errors: page.errors });
  await ctx.close();
  await browser.close();
})();

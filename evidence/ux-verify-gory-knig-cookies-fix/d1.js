const L = require('./lib');

(async () => {
  const browser = await L.launch();
  const { ctx, page } = await L.freshPage(browser, { width: 1280, height: 800 }, { dsf: 1 });
  await L.gotoFresh(page, L.DESKTOP);
  const hints = await L.skipHints(page);

  for (let i = 0; i < 6; i++) {
    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
    await page.waitForTimeout(350);
    const st = await page.evaluate(() => ({ y: Math.round(window.scrollY), max: document.documentElement.scrollHeight - window.innerHeight }));
    if (st.y === st.max) break;
  }

  const data = await page.evaluate(() => {
    const r = el => { const x = el.getBoundingClientRect(); return { top: +x.top.toFixed(1), bottom: +x.bottom.toFixed(1), left: +x.left.toFixed(1), right: +x.right.toFixed(1), width: +x.width.toFixed(1), height: +x.height.toFixed(1) }; };
    const b = document.querySelector('[data-cookies]');
    const f = document.querySelector('footer#contacts');
    const notes = Array.from(f.querySelectorAll('.footer__bottom span'));
    const last = notes[notes.length - 1];
    const acc = document.querySelector('[data-cookies-accept]');
    const more = document.querySelector('[data-cookies-more]');
    const doc = document.documentElement;
    const br = r(b), fr = r(f), lr = r(last), ar = r(acc), mr = r(more);
    return {
      scrollY: window.scrollY, maxScroll: doc.scrollHeight - window.innerHeight,
      innerWidth: window.innerWidth, docScrollWidth: doc.scrollWidth, clientWidth: doc.clientWidth,
      horizontalOverflow: doc.scrollWidth - doc.clientWidth,
      bodyClass: document.body.className, bodyPaddingBottom: getComputedStyle(document.body).paddingBottom,
      cookiesVar: document.body.style.getPropertyValue('--cookies-h'),
      banner: { ...br, cls: b.className, visibility: getComputedStyle(b).visibility, ariaHidden: b.getAttribute('aria-hidden'), zIndex: getComputedStyle(b).zIndex },
      footer: fr, lastNote: { ...lr, text: last.textContent.trim() },
      footerAboveBanner: +(br.top - fr.bottom).toFixed(1),
      lastNoteAboveBanner: +(br.top - lr.bottom).toFixed(1),
      accept: { ...ar, text: acc.textContent.trim(), minHeightCss: getComputedStyle(acc).minHeight },
      more: { ...mr, text: more.textContent.trim(), minHeightCss: getComputedStyle(more).minHeight },
      toastStackPointerEvents: getComputedStyle(document.querySelector('.toast-stack')).pointerEvents,
      hitAtLastNote: (() => { const el = document.elementFromPoint(lr.left + 5, lr.top + lr.height / 2); return el ? el.tagName + '.' + el.className : null; })(),
      footerTexts: notes.map(n => n.textContent.trim()),
    };
  });

  const pBottom = await L.shot(page, 'd01-1280x800-footer-bottom-banner-open.png');

  // тост поверх кнопок плашки: клик должен проходить сквозь тост
  const buy = page.locator('[data-add]').first();
  const buyInfo = await buy.evaluate(el => ({ label: el.getAttribute('aria-label'), text: el.textContent.trim() }));
  await buy.click();
  await page.waitForTimeout(450);

  const toastState = await page.evaluate(() => {
    const r = el => { const x = el.getBoundingClientRect(); return { top: +x.top.toFixed(1), bottom: +x.bottom.toFixed(1), left: +x.left.toFixed(1), right: +x.right.toFixed(1), width: +x.width.toFixed(1), height: +x.height.toFixed(1) }; };
    const t = document.querySelector('.toast');
    const acc = document.querySelector('[data-cookies-accept]');
    const tr = t ? r(t) : null, ar = r(acc);
    let inter = null;
    if (tr) {
      const top = Math.max(tr.top, ar.top), bot = Math.min(tr.bottom, ar.bottom), l = Math.max(tr.left, ar.left), rr = Math.min(tr.right, ar.right);
      if (bot > top && rr > l) inter = { top: +top.toFixed(1), bottom: +bot.toFixed(1), left: +l.toFixed(1), right: +rr.toFixed(1), width: +(rr - l).toFixed(1), height: +(bot - top).toFixed(1) };
    }
    return { toastText: t ? t.textContent.trim() : null, toast: tr, accept: ar, intersection: inter };
  });
  const pToast = await L.shot(page, 'd02-1280x800-toast-over-banner-buttons.png');

  let clickPoint = null, hit = null, afterClick = null;
  if (toastState.intersection) {
    clickPoint = { x: +(toastState.intersection.left + toastState.intersection.width / 2).toFixed(1), y: +(toastState.intersection.top + toastState.intersection.height / 2).toFixed(1) };
    hit = await page.evaluate(pt => { const el = document.elementFromPoint(pt.x, pt.y); return el ? { tag: el.tagName, cls: el.className, isAccept: !!el.closest('[data-cookies-accept]'), isToast: !!el.closest('.toast') } : null; }, clickPoint);
    await page.mouse.click(clickPoint.x, clickPoint.y);
    await page.waitForTimeout(600);
    afterClick = await page.evaluate(() => ({ bannerCls: document.querySelector('[data-cookies]').className, ariaHidden: document.querySelector('[data-cookies]').getAttribute('aria-hidden'), cookieFlag: localStorage.getItem('gory-knig:cookies:v1'), horizontalOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth }));
  }
  const pAfter = await L.shot(page, 'd03-1280x800-after-click-through-toast.png');

  L.log({ scenario: 'd1', hints, data, buyInfo, toastState, clickPoint, hit, afterClick, screenshots: [pBottom, pToast, pAfter], errors: page.errors });
  await ctx.close();
  await browser.close();
})();

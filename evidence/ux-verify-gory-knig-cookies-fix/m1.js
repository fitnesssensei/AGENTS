const L = require('./lib');

(async () => {
  const browser = await L.launch();
  const { ctx, page } = await L.freshPage(browser, { width: 390, height: 844 }, { dsf: 2, isMobile: true, hasTouch: true });
  await L.gotoFresh(page, L.MOBILE);

  const hints = await L.skipHints(page);

  // scroll to the very bottom (repeat until the position stabilises —картинки/layout могут догружаться)
  for (let i = 0; i < 6; i++) {
    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
    await page.waitForTimeout(350);
    const st = await page.evaluate(() => ({ y: Math.round(window.scrollY), max: document.documentElement.scrollHeight - window.innerHeight }));
    if (st.y === st.max) break;
  }

  const data = await page.evaluate(() => {
    const b = document.querySelector('[data-cookies]');
    const f = document.querySelector('footer#contacts');
    const notes = Array.from(f.querySelectorAll('.footer__note'));
    const last = notes[notes.length - 1];
    const cs = getComputedStyle(b);
    const doc = document.documentElement;
    const r = el => { const x = el.getBoundingClientRect(); return { top: +x.top.toFixed(1), bottom: +x.bottom.toFixed(1), left: +x.left.toFixed(1), right: +x.right.toFixed(1), height: +x.height.toFixed(1) }; };
    const br = r(b), fr = r(f), lr = r(last);
    return {
      scrollY: window.scrollY,
      innerHeight: window.innerHeight,
      docScrollHeight: doc.scrollHeight,
      maxScroll: doc.scrollHeight - window.innerHeight,
      bodyClass: document.body.className,
      bodyPaddingBottom: getComputedStyle(document.body).paddingBottom,
      cookiesVar: document.body.style.getPropertyValue('--cookies-h'),
      banner: { ...br, cls: b.className, visibility: cs.visibility, ariaHidden: b.getAttribute('aria-hidden'), zIndex: cs.zIndex },
      footer: fr,
      lastNote: { ...lr, text: last.textContent.trim() },
      lastNoteAboveBanner: +(br.top - lr.bottom).toFixed(1),
      footerAboveBanner: +(br.top - fr.bottom).toFixed(1),
      emptySpaceBelowFooter: +(doc.scrollHeight - (fr.bottom + window.scrollY)).toFixed(1),
      tabbar: r(document.querySelector('.tabbar')),
      // hit test at the last note
      hitAtNote: (() => { const el = document.elementFromPoint(lr.left + 5, lr.top + lr.height / 2); return el ? el.className + '|' + el.tagName : null; })(),
    };
  });

  const p = await L.shot(page, 'm01-390x844-footer-bottom-banner-open.png');
  L.log({ scenario: 'm1', hints, data, screenshot: p, errors: page.errors });
  await ctx.close();
  await browser.close();
})();

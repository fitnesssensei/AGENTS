const L = require('./lib');

(async () => {
  const browser = await L.launch();
  const { ctx, page } = await L.freshPage(browser, { width: 390, height: 844 }, { dsf: 2, isMobile: true, hasTouch: true });
  await L.gotoFresh(page, L.MOBILE);
  const hints = await L.skipHints(page);

  const cover = page.locator('[data-open-book]').first();
  const coverInfo = await cover.evaluate(el => ({ label: el.getAttribute('aria-label'), text: el.textContent.trim().slice(0, 40), cls: el.className }));
  await cover.click();
  await page.waitForTimeout(500);

  const opened = await page.evaluate(() => {
    const m = document.querySelector('[data-modal]');
    const cs = getComputedStyle(m);
    const title = document.getElementById('modal-title');
    const close = m.querySelector('[data-close-modal].modal__close');
    const specs = Array.from(m.querySelectorAll('.specs > div')).map(d => d.querySelector('dt').textContent.trim() + ': ' + d.querySelector('dd').textContent.trim());
    const price = m.querySelector('.book-detail__price');
    return {
      ariaLabelledby: m.getAttribute('aria-labelledby'),
      role: m.getAttribute('role'),
      ariaModal: m.getAttribute('aria-modal'),
      ariaHidden: m.getAttribute('aria-hidden'),
      visibility: cs.visibility, opacity: cs.opacity,
      titleId: title ? title.id : null,
      titleText: title ? title.textContent.trim() : null,
      titleTag: title ? title.tagName : null,
      closeAriaLabel: close ? close.getAttribute('aria-label') : null,
      closeVisible: close ? getComputedStyle(close).visibility : null,
      computedName: (() => { // доступное имя диалога по aria-labelledby
        const t = document.getElementById('modal-title');
        return t ? t.textContent.trim() : null;
      })(),
      price: price ? price.textContent.replace(/\s+/g, ' ').trim() : null,
      specs,
      activeElement: document.activeElement.tagName + '.' + document.activeElement.className,
      bodyClass: document.body.className,
      cookiesBannerCls: document.querySelector('[data-cookies]').className,
    };
  });
  const pOpen = await L.shot(page, 'm04a-390x844-book-modal-open.png');

  // закрыть крестиком
  await page.locator('[data-modal] .modal__close').click();
  await page.waitForTimeout(500);
  const afterCloseBtn = await page.evaluate(() => {
    const m = document.querySelector('[data-modal]');
    return { ariaHidden: m.getAttribute('aria-hidden'), visibility: getComputedStyle(m).visibility, titleExists: !!document.getElementById('modal-title'), contentLen: document.querySelector('[data-modal-content]').innerHTML.length, activeElement: document.activeElement.tagName + '.' + document.activeElement.className };
  });
  const pClosed = await L.shot(page, 'm04b-390x844-book-modal-closed-by-x.png');

  // открыть снова и закрыть Escape
  await cover.click();
  await page.waitForTimeout(500);
  const reopened = await page.evaluate(() => ({ ariaHidden: document.querySelector('[data-modal]').getAttribute('aria-hidden'), title: (document.getElementById('modal-title') || {}).textContent }));
  await page.keyboard.press('Escape');
  await page.waitForTimeout(500);
  const afterEscape = await page.evaluate(() => {
    const m = document.querySelector('[data-modal]');
    return { ariaHidden: m.getAttribute('aria-hidden'), visibility: getComputedStyle(m).visibility, activeElement: document.activeElement.tagName + '.' + document.activeElement.className };
  });
  const pEscape = await L.shot(page, 'm04c-390x844-book-modal-closed-by-escape.png');

  L.log({ scenario: 'm4', hints, coverInfo, opened, afterCloseBtn, reopened, afterEscape, screenshots: [pOpen, pClosed, pEscape], errors: page.errors });
  await ctx.close();
  await browser.close();
})();

const L = require('./lib');

// Дополнение к d1: на 1280x800 тост (по центру) геометрически не достаёт до правых
// кнопок плашки, поэтому «прозрачность» тоста проверяем двумя способами:
// 1) computed pointer-events у .toast (наследуется от .toast-stack) + hit-test в центре тоста;
// 2) искусственно накладываем тост на кнопку «Принять» (правим только style в DOM,
//    исходники не трогаем) и кликаем в зону наложения.
(async () => {
  const browser = await L.launch();
  const { ctx, page } = await L.freshPage(browser, { width: 1280, height: 800 }, { dsf: 1 });
  await L.gotoFresh(page, L.DESKTOP);
  const hints = await L.skipHints(page);

  await page.locator('[data-add]').first().click();
  await page.waitForTimeout(450);

  const base = await page.evaluate(() => {
    const t = document.querySelector('.toast');
    const r = t.getBoundingClientRect();
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    const el = document.elementFromPoint(cx, cy);
    return {
      toastPointerEvents: getComputedStyle(t).pointerEvents,
      stackPointerEvents: getComputedStyle(t.parentElement).pointerEvents,
      toastRect: { top: +r.top.toFixed(1), bottom: +r.bottom.toFixed(1), left: +r.left.toFixed(1), right: +r.right.toFixed(1) },
      hitAtToastCenter: el ? el.tagName + '.' + el.className : null,
      hitIsToast: !!el.closest('.toast'),
    };
  });
  const pBase = await L.shot(page, 'd04-1280x800-toast-hit-test.png');

  // искусственное наложение тоста на «Принять»: сдвигаем тост трансформом,
  // пока его центр не совпадёт с центром кнопки
  const forced = await page.evaluate(() => {
    const t = document.querySelector('.toast');
    const acc = document.querySelector('[data-cookies-accept]');
    const ar = acc.getBoundingClientRect();
    const t0 = t.getBoundingClientRect();
    const dx = (ar.left + ar.width / 2) - (t0.left + t0.width / 2);
    const dy = (ar.top + ar.height / 2) - (t0.top + t0.height / 2);
    t.style.transform = 'translate(' + dx + 'px,' + dy + 'px)';
    const tr = t.getBoundingClientRect();
    const px = ar.left + ar.width / 2, py = ar.top + ar.height / 2;
    const el = document.elementFromPoint(px, py);
    return {
      toastRect: { top: +tr.top.toFixed(1), bottom: +tr.bottom.toFixed(1), left: +tr.left.toFixed(1), right: +tr.right.toFixed(1) },
      acceptRect: { top: +ar.top.toFixed(1), bottom: +ar.bottom.toFixed(1), left: +ar.left.toFixed(1), right: +ar.right.toFixed(1) },
      point: { x: px, y: py },
      hitAtPoint: el ? el.tagName + '.' + el.className : null,
      hitIsAccept: !!el.closest('[data-cookies-accept]'),
      hitIsToast: !!el.closest('.toast'),
    };
  });
  const pForced = await L.shot(page, 'd05-1280x800-toast-forced-over-accept.png');

  await page.mouse.click(forced.point.x, forced.point.y);
  await page.waitForTimeout(600);
  const after = await page.evaluate(() => ({
    bannerCls: document.querySelector('[data-cookies]').className,
    ariaHidden: document.querySelector('[data-cookies]').getAttribute('aria-hidden'),
    cookieFlag: localStorage.getItem('gory-knig:cookies:v1'),
  }));
  const pAfter = await L.shot(page, 'd06-1280x800-after-click-through-forced-toast.png');

  L.log({ scenario: 'd1-toast', hints, base, forced, after, screenshots: [pBase, pForced, pAfter], errors: page.errors });
  await ctx.close();
  await browser.close();
})();

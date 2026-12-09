import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

BOTTOM_JS = r"""() => {
  const r = el => { if (!el) return null; const x = el.getBoundingClientRect();
    return { top:+x.top.toFixed(1), bottom:+x.bottom.toFixed(1), left:+x.left.toFixed(1),
             right:+x.right.toFixed(1), width:+x.width.toFixed(1), height:+x.height.toFixed(1) }; };
  const ban = document.querySelector('[data-cookies]');
  const foot = document.querySelector('footer#contacts');
  const acc = document.querySelector('[data-cookies-accept]');
  const more = document.querySelector('[data-cookies-more]');
  const tab = document.querySelector('.tabbar');
  const br = r(ban), fr = r(foot), ar = r(acc), mr = r(more), tr = r(tab);
  const hitAcc = document.elementFromPoint(ar.left + ar.width/2, ar.top + ar.height/2);
  return {
    scrollY: Math.round(window.scrollY),
    maxScroll: Math.round(document.documentElement.scrollHeight - window.innerHeight),
    footer: fr, banner: br, accept: ar, more: mr, tabbar: tr,
    footerVisibleAboveBanner: +(br.top - fr.bottom).toFixed(1),
    bannerAboveTabbar: +(tr.top - br.bottom).toFixed(1),
    bodyPaddingBottom: getComputedStyle(document.body).paddingBottom,
    cookiesVar: ban.style.getPropertyValue('--cookies-h'),
    acceptCssHeight: getComputedStyle(acc).height,
    moreCssHeight: getComputedStyle(more).height,
    acceptHitInside: hitAcc ? !!hitAcc.closest('[data-cookies-accept]') : null,
    horizontalOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    footerInnerTail: foot ? foot.innerText.trim().split('\n').slice(-2).join(' | ') : null,
  }; }"""

with lib.sync_playwright() as pw:
    b = lib.launch(pw)
    ctx, page = lib.fresh_page(b, 390, 844, dsf=2, is_mobile=True, has_touch=True)
    res = lib.open_and_skip(page)
    page.wait_for_timeout(500)

    top = page.evaluate(lib.BANNER_JS)
    p1 = lib.shot(page, "m6-01-390x844-portrait-first-screen.png")

    sb = lib.scroll_bottom(page)
    p2 = lib.shot(page, "m6-03-390x844-scrolled-bottom.png")
    bottom = page.evaluate(BOTTOM_JS)

    accept = {}
    try:
        page.locator("[data-cookies-accept]").click(timeout=4000)
        page.wait_for_timeout(900)
        accept = page.evaluate(r"""() => {
          const ban = document.querySelector('[data-cookies]');
          return { bannerVis: getComputedStyle(ban).visibility, bannerClass: ban.className,
                   ariaHidden: ban.getAttribute('aria-hidden'),
                   bodyPaddingBottom: getComputedStyle(document.body).paddingBottom,
                   bodyClass: document.body.className, ls: Object.keys(localStorage) }; }""")
        lib.shot(page, "m6-04-390x844-after-accept.png")
    except Exception as e:
        accept = {"error": "FAILED: " + str(e).split("\n")[0]}
    ctx.close()

    # отдельный чистый контекст: кликабельность бара под плашкой
    ctx2, page2 = lib.fresh_page(b, 390, 844, dsf=2, is_mobile=True, has_touch=True)
    lib.open_and_skip(page2)
    page2.wait_for_timeout(500)
    cart = page2.evaluate(r"""() => {
      const r = el => { const x = el.getBoundingClientRect();
        return { top:+x.top.toFixed(1), bottom:+x.bottom.toFixed(1), left:+x.left.toFixed(1),
                 right:+x.right.toFixed(1), width:+x.width.toFixed(1), height:+x.height.toFixed(1) }; };
      const items = Array.from(document.querySelectorAll('.tabbar__item')).map(it => ({
        label: (it.querySelector('.tabbar__label') || {}).textContent || null, rect: r(it) }));
      const cartBtn = document.querySelector('[data-open-panel="cart"]');
      const cr = r(cartBtn);
      const el = document.elementFromPoint(cr.left + cr.width/2, cr.top + cr.height/2);
      return { items, cart: cr,
               cartHit: el ? { tag: el.tagName, cls: String(el.className),
                               insideCart: !!el.closest('[data-open-panel="cart"]'),
                               insideTabbar: !!el.closest('.tabbar') } : null,
               bannerRect: r(document.querySelector('[data-cookies]')),
               tabbarZ: getComputedStyle(document.querySelector('.tabbar')).zIndex,
               bannerZ: getComputedStyle(document.querySelector('[data-cookies]')).zIndex }; }""")
    cartClick = {}
    try:
        page2.locator('[data-open-panel="cart"]').click(timeout=4000)
        page2.wait_for_timeout(800)
        cartClick = page2.evaluate(r"""() => {
          const open = Array.from(document.querySelectorAll('.sheet, .drawer, .panel, [data-panel]'))
            .filter(e => e.getBoundingClientRect().width > 0 && getComputedStyle(e).visibility !== 'hidden')
            .map(e => e.className);
          return { openPanels: open,
                   tabbarVis: getComputedStyle(document.querySelector('.tabbar')).visibility,
                   tabbarRect: (() => { const x = document.querySelector('.tabbar').getBoundingClientRect();
                     return { top:+x.top.toFixed(1), bottom:+x.bottom.toFixed(1) }; })(),
                   bodyClass: document.body.className }; }""")
        lib.shot(page2, "m6-02-390x844-cart-panel-opened.png")
    except Exception as e:
        cartClick = {"error": "FAILED: " + str(e).split("\n")[0]}
    ctx2.close()
    b.close()

    lib.log({"check": "m6-portrait-regression", "hints": res, "atTop": top,
             "scrollBottom": sb, "atBottom": bottom, "afterAccept": accept,
             "cartHitTest": cart, "cartClick": cartClick,
             "screenshots": [p1, p2], "pageErrors": page.errors}, "m6-observations.json")

